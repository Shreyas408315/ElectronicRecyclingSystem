from decimal import Decimal

import pytest
from PySide6.QtWidgets import QApplication
from sqlalchemy import delete, event, select

from database.connection import get_db
from database.models import Permission, Purchase, Role, RolePermission, StockMovement
from services.account_service import get_account_edit_fields, seed_default_accounts
from services.dismantling_service import list_dismantling_stock_movements
from services.expense_service import create_expense_category, get_expense_category_edit_fields
from services.inventory_service import create_inventory_item
from services.purchase_service import get_purchase_supplier_details
from services.security_service import AuthorizationError, authenticate, create_user, logout
from services.supplier_service import create_supplier
from ui.purchase_form_dialog import PurchaseFormDialog


def _authenticate_role(session, admin, role, username):
    password = "Test-scope-projections-2026!"
    create_user(
        session, actor_context=admin, username=username,
        password=password, full_name=role, role_names=[role],
    )
    return authenticate(session, username, password)


def test_projections_are_field_limited_and_check_permissions_before_business_reads(authenticated_actor):
    admin = authenticated_actor
    with get_db() as session:
        supplier = create_supplier(
            session, {"business_name": "Projection Supplier", "contact_person": "Fixture Contact"},
            actor_context=admin,
        )
        category = create_expense_category(
            session, "Projection Category", "Category description", actor_context=admin,
        )
        account = seed_default_accounts(session, actor_context=admin)[0]
        item = create_inventory_item(
            session, {"part_name": "Projection Item", "category": "Recovered", "unit": "pieces"},
            actor_context=admin,
        )
        session.add(StockMovement(
            inventory_item_id=item.id, movement_type="INWARD_DISMANTLING",
            quantity=Decimal("1"), reference_type="DISMANTLING_ENTRY", reference_id=101,
        ))
        viewer = _authenticate_role(session, admin, "Read-only Auditor", "projection-viewer")
        procurement = _authenticate_role(session, admin, "Procurement", "projection-procurement")
        session.commit()

        assert get_purchase_supplier_details(session, supplier.id, actor_context=procurement) == {
            "contact_person": "Fixture Contact", "phone": None, "gstin": None,
            "address": None, "city": None, "state": None, "pin_code": None,
        }
        assert get_expense_category_edit_fields(session, category.id, actor_context=admin) == (
            "Projection Category", "Category description",
        )
        assert get_account_edit_fields(session, account.id, actor_context=admin) == (
            account.name, account.description,
        )
        [movement] = list_dismantling_stock_movements(session, 101, actor_context=viewer)
        assert movement[1:] == ("INWARD_DISMANTLING", "Projection Item", Decimal("1"), Decimal("0"))

        statements = []

        def collect(connection, cursor, statement, parameters, context, executemany):
            statements.append(statement.lower())

        engine = session.get_bind()
        event.listen(engine, "before_cursor_execute", collect)
        try:
            for lookup, record_id, actor, permission in (
                (get_purchase_supplier_details, supplier.id, viewer, "purchases.post"),
                (get_expense_category_edit_fields, category.id, viewer, "expenses.manage"),
                (get_account_edit_fields, account.id, viewer, "accounting.configure"),
                (list_dismantling_stock_movements, 101, procurement, "dismantling.view"),
            ):
                with pytest.raises(AuthorizationError, match=permission):
                    lookup(session, record_id, actor_context=actor)
        finally:
            event.remove(engine, "before_cursor_execute", collect)
        assert not any(
            f"from {table}" in sql or f"join {table}" in sql
            for sql in statements
            for table in ("suppliers", "expense_categories", "accounts", "stock_movements", "inventory_items")
        )
        logout(actor_context=viewer)
        logout(actor_context=procurement)


def test_purchase_open_form_clears_supplier_preview_after_permission_revocation(authenticated_actor):
    app = QApplication.instance() or QApplication([])
    with get_db() as session:
        supplier = create_supplier(
            session, {"business_name": "Revocation Supplier", "contact_person": "Private Contact"},
            actor_context=authenticated_actor,
        )
        actor = _authenticate_role(session, authenticated_actor, "Procurement", "revocation-procurement")
        supplier_id = supplier.id
    form = PurchaseFormDialog()
    try:
        form.combo_supplier.setCurrentIndex(form.combo_supplier.findData(supplier_id))
        assert "Private Contact" in form.lbl_supplier_details.text()
        assert form.btn_save.isEnabled()
        with get_db() as session:
            session.execute(delete(RolePermission).where(
                RolePermission.role_id == select(Role.id).where(Role.name == "Procurement").scalar_subquery(),
                RolePermission.permission_id == select(Permission.id).where(
                    Permission.code == "suppliers.view"
                ).scalar_subquery(),
            ))
        form._on_supplier_selected()
        assert not form.lbl_supplier_details.text()
        assert not form.active_suppliers
        assert form.combo_supplier.count() == 0
        assert not form.btn_save.isEnabled()
        form._save_purchase()
        with get_db() as session:
            assert session.scalar(select(Purchase.id)) is None
    finally:
        logout(actor_context=actor)
        form.close()
        app.processEvents()
