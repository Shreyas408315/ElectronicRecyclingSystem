from pathlib import Path
from types import SimpleNamespace

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QHeaderView, QLabel, QScrollArea, QTableWidgetItem

from ui.accounting_page import AccountingPage
from ui.dismantling_page import DismantlingPage
from ui.inventory_dialogs import InventoryItemDialog
from ui.inventory_page import InventoryPage
from ui.main_window import MainWindow
from ui.presentation import apply_application_style
from ui.settings_page import PaymentAccountsTab, SettingsPage
from ui.supplier_page import SupplierPage
from ui.widgets import DataGrid


@pytest.fixture(scope="session")
def qapp():
    return QApplication.instance() or QApplication([])


def test_grid_fits_short_columns_and_keeps_last_column_accessible(qapp):
    table = DataGrid(1, 3)
    table.setHorizontalHeaderLabels(["Part ID", "Component name", "Available quantity"])
    name = "Recovered aluminium enclosure with a long catalogue description"
    table.setItem(0, 0, QTableWidgetItem("PRT-000001"))
    table.setItem(0, 1, QTableWidgetItem(name))
    table.setItem(0, 2, QTableWidgetItem("14"))
    try:
        table.resize(700, 200)
        table.show()
        qapp.processEvents()
        assert table.columnWidth(1) > table.columnWidth(0)
        assert table.columnWidth(2) >= table.fontMetrics().horizontalAdvance("Available quantity")
        assert not table.horizontalScrollBar().maximum()
        assert table.item(0, 1).toolTip() == name
        assert table.horizontalHeaderItem(2).toolTip() == "Available quantity"

        table.resize(265, 200)
        qapp.processEvents()
        bar = table.horizontalScrollBar()
        assert bar.maximum() > 0
        bar.setValue(bar.maximum())
        assert table.visualRect(table.model().index(0, 2)).right() < table.viewport().width()
    finally:
        table.close()


def test_supplier_contact_keeps_minimum_and_full_value_tooltip(qapp, authenticated_actor):
    page = SupplierPage()
    try:
        table = page.table
        table.setRowCount(1)
        contact = "Acceptance Test Contact with a long registered name"
        table.setItem(0, 2, QTableWidgetItem(contact))
        badge = QLabel(" Inactive ")
        table.setCellWidget(0, 8, badge)
        page.resize(1110, 690)
        page.show()
        qapp.processEvents()
        qapp.processEvents()
        assert table.columnWidth(2) >= 170
        assert table.item(0, 2).toolTip() == contact
        assert badge.toolTip() == "Inactive"
        assert table.columnWidth(7) >= table.horizontalHeader().sectionSizeHint(7)
    finally:
        page.close()


def test_dismantling_id_date_and_status_fit_in_both_tables(qapp, authenticated_actor):
    page = DismantlingPage()
    try:
        page.resize(1110, 720)
        for table, status_column in ((page.table, 10), (page.table_recent, 5)):
            table.setRowCount(1)
            for column, value in enumerate(("DIS-000001", "26-Nov-2026", "PUR-000001")):
                table.setItem(0, column, QTableWidgetItem(value))
            table.setItem(0, status_column, QTableWidgetItem("Approved"))
        page.show()
        qapp.processEvents()
        qapp.processEvents()
        for table, status_column in ((page.table, 10), (page.table_recent, 5)):
            header = table.horizontalHeader()
            for column in (0, 1, 2, status_column):
                value = table.item(0, column).text()
                assert header.sectionResizeMode(column) == QHeaderView.ResizeMode.ResizeToContents
                assert table.columnWidth(column) >= table.sizeHintForColumn(column)
                assert table.columnWidth(column) > table.fontMetrics().horizontalAdvance(value)
            long_id = "DIS-20261126-MANUAL-000000001"
            table.setItem(0, 0, QTableWidgetItem(long_id))
            table.setItem(0, status_column, QTableWidgetItem("Pending Approval"))
            qapp.processEvents()
            qapp.processEvents()
            assert table.item(0, 0).toolTip() == long_id
            assert table.columnWidth(0) > table.fontMetrics().horizontalAdvance(long_id)
            assert table.item(0, status_column).toolTip() == "Pending Approval"
    finally:
        page.close()


def test_inventory_refresh_preserves_page_scroll_and_navigation_resets_it(qapp, authenticated_actor):
    window = MainWindow(current_user=authenticated_actor)
    try:
        window.resize(1060, 490)
        window.show()
        window.nav.setCurrentRow(4)
        qapp.processEvents()
        page = window.inventory_page
        outer = next(area for area in page.findChildren(QScrollArea) if area.widget().isAncestorOf(page.table))
        bar = outer.verticalScrollBar()
        assert bar.maximum() > 0
        assert bar.value() == 0
        assert all(
            label.mapTo(outer.viewport(), label.rect().bottomLeft()).y() < outer.viewport().height()
            for label in page.metric_labels.values()
        )
        bar.setValue(bar.maximum())
        scrolled = bar.value()
        page.btn_refresh.click()
        qapp.processEvents()
        assert bar.value() == scrolled
        window.nav.setCurrentRow(0)
        window.nav.setCurrentRow(4)
        qapp.processEvents()
        assert bar.value() == 0
    finally:
        window.close()


def test_inventory_catalogue_priority_headers_and_all_movement_rows_are_reachable(
    qapp, authenticated_actor,
):
    page = InventoryPage()
    try:
        catalogue = page.table
        movements = page.table_recent
        component = "Scrap - Crushed Plastic Shell with an extended description"
        catalogue.setRowCount(1)
        catalogue.setItem(0, 0, QTableWidgetItem("PART-000001"))
        catalogue.setItem(0, 1, QTableWidgetItem(component))
        assert catalogue.item(0, 1).toolTip() == component
        rows = [
            (str(row), "26-Nov-2026 23:43", f"PART-{row:06d} — {component}",
             "INWARD_DISMANTLING", "3", "6 kg", f"DISMANTLING_ENTRY #{row}", "Authorized Factory Manager")
            for row in range(1, 9)
        ]
        movements.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            for column, value in enumerate(row):
                movements.setItem(row_index, column, QTableWidgetItem(value))
        page.resize(1720, 650)
        page.show()
        qapp.processEvents()
        qapp.processEvents()
        for column in range(11):
            assert catalogue.columnWidth(column) >= catalogue.horizontalHeader().sectionSizeHint(column)
        assert catalogue.horizontalHeader().sectionViewportPosition(10) + catalogue.columnWidth(10) <= (
            catalogue.viewport().width()
        )
        assert catalogue.horizontalScrollBar().maximum() > 0
        catalogue.horizontalScrollBar().setValue(catalogue.horizontalScrollBar().maximum())
        assert 0 <= catalogue.horizontalHeader().sectionViewportPosition(16) < catalogue.viewport().width()
        assert movements.verticalScrollBar().maximum() > 0
        last = len(rows) - 1
        for column in range(8):
            assert movements.item(last, column).data(Qt.ToolTipRole) == rows[-1][column]
        movements.verticalScrollBar().setValue(movements.verticalScrollBar().maximum())
        rect = movements.visualItemRect(movements.item(last, 0))
        assert 0 <= rect.top() <= rect.bottom() < movements.viewport().height()
    finally:
        page.close()


def test_inventory_form_scrolls_with_save_outside_scroll_body(qapp, authenticated_actor):
    original_style = qapp.styleSheet()
    original_palette = qapp.palette()
    original_font = qapp.font()
    apply_application_style(qapp)
    dialog = InventoryItemDialog()
    try:
        dialog.resize(620, 425)
        dialog.show()
        qapp.processEvents()
        scroll = dialog.findChild(QScrollArea)
        assert scroll.verticalScrollBar().maximum() > 0
        assert not scroll.isAncestorOf(dialog.btn_save)
        assert dialog.btn_save.isVisibleTo(dialog)
        assert dialog.btn_save.geometry().bottom() < dialog.height()
        assert qapp.palette().color(QPalette.Base) == QColor("#ffffff")
        assert qapp.palette().color(QPalette.Text) == QColor("#0f172a")
    finally:
        dialog.close()
        qapp.setStyleSheet(original_style)
        qapp.setPalette(original_palette)
        qapp.setFont(original_font)


def test_journal_control_gates_follow_current_selection_and_status(qapp, authenticated_actor):
    page = AccountingPage()
    try:
        _new, edit = page.journal_manage_buttons
        post = page.journal_post_button
        reverse = page.journal_reverse_button
        assert not any(button.isEnabled() for button in (edit, post, reverse))
        page.journal_table.setRowCount(3)
        for row, status in enumerate(("Draft", "Posted", "Reversed")):
            page.journal_table.setItem(row, 7, QTableWidgetItem(status))
        for row, states in enumerate(((True, True, False), (False, False, True), (False, False, False))):
            page.journal_table.selectRow(row)
            assert tuple(button.isEnabled() for button in (edit, post, reverse)) == states
        page.journal_table.selectRow(0)
        page.journal_table.clearSelection()
        assert not any(button.isEnabled() for button in (edit, post, reverse))
    finally:
        page.close()


def test_saving_backup_directory_refreshes_cached_rows_without_switching_tabs(
    qapp, authenticated_actor, monkeypatch, tmp_path,
):
    seen = []

    def list_for_directory(_session, directory, *, actor_context):
        assert actor_context is authenticated_actor
        seen.append(directory)
        return [{
            "filename": f"{directory.name}.db",
            "size": 1024,
            "sha256": "test-checksum",
            "integrity": "ok",
            "path": str(directory / f"{directory.name}.db"),
            "schema_compatible": True,
        }]

    monkeypatch.setattr("ui.settings_page.list_backups", list_for_directory)
    monkeypatch.setattr("ui.settings_page.QMessageBox.information", lambda *_: None)
    page = SettingsPage()
    try:
        page.load_data()
        destination = tmp_path / "alternate-backups"
        destination.mkdir()
        page.configuration_tab.fields["backup_directory"].setText(str(destination))
        page.configuration_tab.save()
        assert seen == [tmp_path / "backups", destination]
        assert page.tabs.currentIndex() == 0
        backup = page.backups_tab
        assert backup.table.item(0, 0).text() == "alternate-backups.db"
        assert not backup.verify_button.isEnabled()
        assert not backup.restore_button.isEnabled()
        backup.table.selectRow(0)
        assert backup.verify_button.isEnabled()
        assert backup.restore_button.isEnabled()
        assert backup._selected_path() == Path(destination / "alternate-backups.db")
    finally:
        page.close()


def test_inactive_payment_account_tooltip_includes_displayed_status(
    qapp, authenticated_actor, monkeypatch,
):
    account = SimpleNamespace(
        id=1, display_name="Long registered payment account name", account_type="Bank",
        bank_name="", account_holder="", account_identifier="", ifsc="",
        account_mapping_id=None, is_active=False,
    )

    def get_accounts(_session, *, actor_context):
        assert actor_context is authenticated_actor
        return [account]

    monkeypatch.setattr("ui.settings_page.get_payment_accounts", get_accounts)
    page = PaymentAccountsTab()
    try:
        page.load_data()
        item = page.table.item(0, 0)
        assert item.text() == "Long registered payment account name (inactive)"
        assert item.toolTip() == item.text()
    finally:
        page.close()
