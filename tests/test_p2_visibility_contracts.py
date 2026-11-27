from functools import partial

import pytest
from PySide6.QtWidgets import QApplication, QMessageBox
from sqlalchemy import delete, event, select

from database.connection import get_db
from database.models import ManagedDocument, PaymentAccount, Permission, Role, RolePermission, SalesInvoice
from services.customer_receipt_service import create_customer_receipt, get_customer_receipt_by_id
from services.customer_service import create_customer
from services.document_service import (
    DocumentUnavailableError, archive_document, get_document_content, list_documents,
    update_document_metadata, upload_document,
)
from services.payment_common import list_payment_account_labels
from services.payment_report_service import generate_supplier_payment_voucher_pdf
from services.sales_invoice_service import (
    get_sales_invoice_metrics, get_sales_invoice_register_metrics, get_sales_invoice_summary,
)
from services.security_service import AuthorizationError, authenticate, create_user, logout
from services.supplier_payment_service import create_supplier_payment, get_supplier_payment_by_id
from services.supplier_service import create_supplier
from ui.customer_detail_dialog import CustomerDetailDialog
from ui.payments_page import PaymentDetailDialog, PaymentEntryDialog, PaymentsReceiptPage
from ui.purchase_page import PurchasePage
from ui.sales_invoice_page import SalesInvoicePage
from ui.supplier_detail_dialog import SupplierDetailDialog
from ui.supplier_page import SupplierPage


@pytest.fixture(scope="session")
def qapp():
    return QApplication.instance() or QApplication([])


def _login(session, admin, role):
    if role == "System Administrator":
        return admin
    password = "P2-visibility-test-password-2026!"
    user = create_user(
        session, actor_context=admin, username="visibility-role",
        full_name=role, password=password, role_names=[role],
    )
    return authenticate(session, user.username, password)


def _remove_grant(session, role, permission):
    session.execute(delete(RolePermission).where(
        RolePermission.role_id == select(Role.id).where(Role.name == role).scalar_subquery(),
        RolePermission.permission_id == select(Permission.id).where(
            Permission.code == permission,
        ).scalar_subquery(),
    ))


def test_payment_parties_project_display_fields_and_voucher_checks_settings_first(
    authenticated_actor, qapp, tmp_path,
):
    role = "Accounts & Finance"
    with get_db() as session:
        supplier = create_supplier(
            session, {"business_name": "Projected Supplier", "phone": "9876543210"},
            actor_context=authenticated_actor,
        )
        customer = create_customer(
            session, {"customer_name": "Projected Customer", "customer_type": "Retailer"},
            actor_context=authenticated_actor,
        )
        payment = create_supplier_payment(session, {
            "supplier_id": supplier.id, "amount_paid": "100", "payment_method": "Cash",
        }, actor_context=authenticated_actor)
        receipt = create_customer_receipt(session, {
            "customer_id": customer.id, "amount_received": "100", "payment_method": "Cash",
        }, actor_context=authenticated_actor)
        payment_id, receipt_id = payment.id, receipt.id
        actor = _login(session, authenticated_actor, role)
        _remove_grant(session, role, "settings.view")

    statements = []

    def collect(connection, cursor, sql, params, context, executemany):
        statements.append(sql.lower())

    with get_db() as session:
        engine = session.get_bind()
        event.listen(engine, "before_cursor_execute", collect)
        try:
            with pytest.raises(AuthorizationError, match=r"settings\.view"):
                generate_supplier_payment_voucher_pdf(
                    session, payment_id, str(tmp_path / "denied.pdf"), actor_context=actor,
                )
            assert not any("from supplier_payments" in sql for sql in statements)
            payment = get_supplier_payment_by_id(session, payment_id, actor_context=actor)
            assert payment.supplier.business_name == "Projected Supplier"
            receipt = get_customer_receipt_by_id(session, receipt_id, actor_context=actor)
            assert receipt.customer.customer_name == "Projected Customer"
            party_queries = [sql for sql in statements if "from suppliers" in sql or "from customers" in sql]
            assert len(party_queries) == 2
            assert all(".phone" not in sql and ".opening_balance" not in sql for sql in party_queries)
        finally:
            event.remove(engine, "before_cursor_execute", collect)
    assert not (tmp_path / "denied.pdf").exists()
    dialog = PaymentDetailDialog(None, customer_side=False, transaction_id=payment_id)
    try:
        assert not dialog.pdf_button.isEnabled()
    finally:
        dialog.close()
        logout(actor_context=actor)


def test_invoice_only_summary_checks_receipt_access_before_loading_invoice(authenticated_actor, qapp):
    with get_db() as session:
        actor = _login(session, authenticated_actor, "Sales Operator")
        _remove_grant(session, "Sales Operator", "receipts.view")
    statements = []

    def collect(connection, cursor, sql, params, context, executemany):
        statements.append(sql.lower())

    with get_db() as session:
        engine = session.get_bind()
        event.listen(engine, "before_cursor_execute", collect)
        try:
            for operation in (
                partial(get_sales_invoice_summary, SalesInvoice(id=999), session),
                partial(get_sales_invoice_metrics, session),
            ):
                with pytest.raises(AuthorizationError, match="receipts.view"):
                    operation(actor_context=actor)
        finally:
            event.remove(engine, "before_cursor_execute", collect)
        assert not any("sales_invoices" in sql or "customer_receipts" in sql for sql in statements)
        counts = get_sales_invoice_register_metrics(session, actor_context=actor)
        assert counts["total_invoices"] == 0
        assert "outstanding_receivables" not in counts
    page = SalesInvoicePage()
    assert page.metric_labels["total_invoices"].text() == "0"
    assert page.metric_labels["outstanding_receivables"].text() == "Unavailable"
    page.close()
    logout(actor_context=actor)


def test_document_denial_projects_only_scope_and_matches_missing_response(authenticated_actor):
    content = b"%PDF-1.7\nPrivate record"
    with get_db() as session:
        private_id = upload_document(
            session, filename="private.pdf", category="Employment Record",
            content=content, actor_context=authenticated_actor,
        ).id
        public_id = upload_document(
            session, filename="general.txt", content=b"Open operations note",
            actor_context=authenticated_actor,
        ).id
        manager = _login(session, authenticated_actor, "Factory Manager")
    statements = []

    def collect(connection, cursor, sql, params, context, executemany):
        if "from managed_documents" in sql.lower():
            statements.append(sql.lower())

    with get_db() as session:
        engine = session.get_bind()
        event.listen(engine, "before_cursor_execute", collect)
        try:
            for operation in (get_document_content, update_document_metadata, partial(archive_document, reason="Test")):
                messages = []
                for document_id in (private_id, 999999):
                    with pytest.raises(DocumentUnavailableError) as denied:
                        operation(session, document_id, actor_context=manager)
                    messages.append(str(denied.value))
                assert messages == ["Document not found or unavailable."] * 2
        finally:
            event.remove(engine, "before_cursor_execute", collect)
        assert len(statements) == 6
        assert all(
            "related_entity_type" in sql and "managed_documents.category" in sql
            and "original_filename" not in sql and "storage_path" not in sql
            for sql in statements
        )
        assert [document.id for document in list_documents(session, actor_context=manager)] == [public_id]
        assert not any(
            isinstance(row, ManagedDocument) and row.id == private_id
            for row in session.identity_map.values()
        )
        assert get_document_content(session, private_id, actor_context=authenticated_actor)[1] == content
    logout(actor_context=manager)


@pytest.mark.parametrize(
    "role,sup_view,sup_manage,purchase_view,purchase_post,payment_view,receipt_view,customer_view",
    [
        ("System Administrator", True, True, True, True, True, True, True),
        ("Factory Manager", True, True, True, True, True, True, True),
        ("Procurement", True, True, True, True, False, False, False),
        ("Inventory Operator", False, False, False, False, False, False, False),
        ("Sales Operator", False, False, False, False, False, True, True),
        ("Accounts & Finance", False, False, True, False, True, True, True),
        ("HR/Employee Manager", False, False, False, False, False, False, False),
        ("Read-only Auditor", True, False, True, False, True, True, True),
    ],
)
def test_least_privilege_controls_and_profile_panels(
    qapp, authenticated_actor, role, sup_view, sup_manage, purchase_view,
    purchase_post, payment_view, receipt_view, customer_view,
):
    with get_db() as session:
        supplier = create_supplier(
            session, {"business_name": "Role Matrix Supplier"}, actor_context=authenticated_actor,
        )
        customer = create_customer(
            session, {"customer_name": "Role Matrix Customer", "customer_type": "Retailer"},
            actor_context=authenticated_actor,
        )
        supplier_id, customer_id = supplier.id, customer.id
        actor = _login(session, authenticated_actor, role)

    supplier_page = SupplierPage()
    purchase_page = PurchasePage()
    detail = SupplierDetailDialog(supplier_id=supplier_id)
    customer_detail = CustomerDetailDialog(customer_id=customer_id)
    payments = PaymentsReceiptPage()
    try:
        assert bool(supplier_page.table.rowCount()) is sup_view
        if sup_view:
            supplier_page.table.selectRow(0)
        assert supplier_page.btn_add_supplier.isEnabled() is sup_manage
        assert supplier_page.btn_edit_selected.isEnabled() is sup_manage
        assert supplier_page.btn_toggle_selected.isEnabled() is sup_manage
        assert purchase_page.btn_new_purchase.isEnabled() is purchase_post
        assert bool(detail.supplier_data) is sup_view
        assert detail.btn_edit.isEnabled() is sup_manage
        assert detail.tabs.isTabEnabled(1) is (sup_view and purchase_view)
        assert detail.tabs.isTabEnabled(2) is (sup_view and payment_view)
        assert bool(customer_detail.customer_data) is customer_view
        if customer_view:
            assert customer_detail.tabs.isTabEnabled(3) is receipt_view
        assert (payments.customer_tab.access_error is None) is receipt_view
        assert (payments.supplier_tab.access_error is None) is payment_view
    finally:
        for widget in (supplier_page, purchase_page, detail, customer_detail, payments):
            widget.close()
        logout(actor_context=actor)


def test_revoked_supplier_status_and_payment_draft_clear_data_without_saving(
    qapp, authenticated_actor, monkeypatch,
):
    role = "Factory Manager"
    with get_db() as session:
        supplier = create_supplier(
            session, {"business_name": "Revocation Supplier"}, actor_context=authenticated_actor,
        )
        supplier_id = supplier.id
        session.add(PaymentAccount(display_name="Draft Clearing Account", account_type="Other"))
        actor = _login(session, authenticated_actor, role)
        _remove_grant(session, role, "settings.view")
    with get_db() as session:
        assert list_payment_account_labels(session, customer_side=False, actor_context=actor) == [
            "Draft Clearing Account",
        ]
    detail = SupplierDetailDialog(supplier_id=supplier_id)
    payment = PaymentEntryDialog(customer_side=False)
    assert payment.bank.findText("Draft Clearing Account") >= 0
    with get_db() as session:
        for grant in ("suppliers.manage", "supplier_payments.view"):
            _remove_grant(session, role, grant)
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: warnings.append(args[1:]))
    try:
        detail._toggle_active_status()
        payment._validate_and_accept()
        assert warnings and warnings[0][0] == "Permission denied"
        assert not detail.btn_toggle_active.isEnabled()
        assert detail.supplier_data and detail.supplier_data["is_active"]
        assert not detail.tabs.isTabEnabled(2)
        assert payment.party.count() == payment.bank.count() == 0
        assert not payment.save_button.isEnabled()
        assert "Permission denied" in payment.access_warning.text()
    finally:
        payment.close()
        detail.close()
        logout(actor_context=actor)
