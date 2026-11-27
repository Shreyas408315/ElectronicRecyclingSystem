import logging

from PySide6.QtWidgets import (
    QApplication, QDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QMainWindow, QMessageBox, QPushButton, QStackedWidget, QVBoxLayout, QWidget
)
from ui.supplier_page import SupplierPage
from ui.purchase_page import PurchasePage
from ui.dismantling_page import DismantlingPage
from ui.inventory_page import InventoryPage
from ui.customer_page import CustomerPage
from ui.sales_order_page import SalesOrderPage
from ui.sales_invoice_page import SalesInvoicePage
from ui.payments_page import PaymentsReceiptPage
from ui.expense_page import ExpensePage
from ui.accounting_page import AccountingPage
from ui.dashboard_page import DashboardPage
from ui.settings_page import SettingsPage
from ui.employee_page import EmployeePage
from ui.security_page import SecurityPage
from ui.presentation import STYLESHEET
from ui.widgets import scroll_form_body
from database.connection import get_db
from services.security_service import actor_has_permission, current_actor_context


logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    def __init__(self, current_user=None):
        super().__init__()
        self.current_user = current_user or current_actor_context()
        self.setWindowTitle("Electronic Recycling Factory Management System")
        available = QApplication.primaryScreen().availableGeometry()
        self.resize(min(1340, available.width()), min(850, available.height()))

        central = QWidget()
        central.setObjectName("centralWidget")
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Sidebar navigation
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(218)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(0, 0, 0, 16)
        side.setSpacing(0)

        brand_container = QWidget()
        brand_container.setObjectName("brandContainer")
        brand_layout = QVBoxLayout(brand_container)
        brand_layout.setContentsMargins(20, 24, 20, 20)
        
        brand = QLabel("RECYCLING\nMANAGEMENT")
        brand.setObjectName("brand")
        brand_sub = QLabel("Factory ERP v1.0")
        brand_sub.setObjectName("brandSub")
        brand_layout.addWidget(brand)
        brand_layout.addWidget(brand_sub)
        if current_user is not None:
            user_label = QLabel(f"Signed in: {current_user.username}")
            user_label.setObjectName("brandSub")
            brand_layout.addWidget(user_label)
            logout_button = QPushButton("Log out")
            logout_button.setObjectName("secondaryButton")
            logout_button.clicked.connect(self.logout)
            brand_layout.addWidget(logout_button)
        side.addWidget(brand_container)

        pages = [
            "Dashboard", "Purchases", "Suppliers", "Dismantling & Recovery",
            "Inventory", "Customers", "Sales Orders", "Sales & Invoices",
            "Payments & Receipts", "Expenses", "Accounting", "Employees",
            "Reports", "Settings", "Security"
        ]
        self.nav = QListWidget()
        self.nav.setObjectName("navigation")
        for name in pages:
            item = QListWidgetItem(f"  {name}")
            self.nav.addItem(item)
        side.addWidget(self.nav)

        content = QWidget()
        content.setObjectName("contentContainer")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        self.stack = QStackedWidget()
        self.purchase_page = None
        self.supplier_page = None
        self.dismantling_page = None
        self.inventory_page = None
        self._inventory_scroll = None
        self.customer_page = None
        self.sales_order_page = None
        self.sales_invoice_page = None
        self.payments_receipts_page = None
        self.expense_page = None
        self.accounting_page = None
        self.dashboard_page = None
        self.settings_page = None
        self.employee_page = None
        self.security_page = None

        self._apply_navigation_permissions(pages)
        for index, name in enumerate(pages):
            if self.current_user is not None and self.nav.isRowHidden(index):
                self.stack.addWidget(QWidget())
                continue
            if name == "Dashboard":
                self.dashboard_page = DashboardPage()
                self.stack.addWidget(self.dashboard_page)
            elif name == "Purchases":
                self.purchase_page = PurchasePage()
                self.stack.addWidget(self.purchase_page)
            elif name == "Suppliers":
                self.supplier_page = SupplierPage()
                self.stack.addWidget(self.supplier_page)
            elif name == "Dismantling & Recovery":
                self.dismantling_page = DismantlingPage()
                self.stack.addWidget(self.dismantling_page)
            elif name == "Inventory":
                self.inventory_page = InventoryPage()
                self.stack.addWidget(self.inventory_page)
            elif name == "Customers":
                self.customer_page = CustomerPage()
                self.stack.addWidget(self.customer_page)
            elif name == "Sales Orders":
                self.sales_order_page = SalesOrderPage()
                self.stack.addWidget(self.sales_order_page)
            elif name == "Sales & Invoices":
                self.sales_invoice_page = SalesInvoicePage()
                self.stack.addWidget(self.sales_invoice_page)
            elif name == "Payments & Receipts":
                self.payments_receipts_page = PaymentsReceiptPage()
                self.stack.addWidget(self.payments_receipts_page)
            elif name == "Expenses":
                self.expense_page = ExpensePage()
                self.stack.addWidget(self.expense_page)
            elif name == "Accounting":
                self.accounting_page = AccountingPage()
                self.stack.addWidget(self.accounting_page)
            elif name == "Employees":
                self.employee_page = EmployeePage()
                self.stack.addWidget(self.employee_page)
            elif name == "Reports":
                # Reports are generated in their respective operational modules.
                # Keep this navigation entry useful without duplicating report logic.
                page = QWidget()
                page.setObjectName("reportsDirectoryPage")
                page_layout = QVBoxLayout(page)
                page_layout.setContentsMargins(32, 28, 32, 28)

                heading = QLabel("Reporting Centre")
                heading.setObjectName("heading")
                note = QLabel(
                    "Open a module to preview reports or export PDF and Excel files."
                )
                note.setObjectName("muted")
                note.setWordWrap(True)
                page_layout.addWidget(heading)
                page_layout.addWidget(note)
                destinations = QGridLayout()
                for position, destination in enumerate(
                    row for row in (3, 4, 6, 7, 8, 9, 10, 11) if not self.nav.isRowHidden(row)
                ):
                    action = QPushButton(f"Open {pages[destination].replace('&', '&&')}")
                    action.clicked.connect(
                        lambda _checked=False, row=destination: self.nav.setCurrentRow(row)
                    )
                    destinations.addWidget(action, position // 2, position % 2)
                page_layout.addLayout(destinations)
                page_layout.addStretch()
                self.stack.addWidget(page)
            elif name == "Settings":
                self.settings_page = SettingsPage()
                self.stack.addWidget(self.settings_page)
            elif name == "Security":
                self.security_page = SecurityPage(self.current_user)
                self.stack.addWidget(self.security_page)
            else:
                page = QWidget()
                page.setObjectName("placeholderPage")
                page_layout = QVBoxLayout(page)
                page_layout.setContentsMargins(32, 28, 32, 28)
                
                heading = QLabel(name)
                heading.setObjectName("heading")
                note = QLabel("This module will be implemented in upcoming development milestones.")
                note.setObjectName("muted")
                note.setWordWrap(True)
                
                page_layout.addWidget(heading)
                page_layout.addWidget(note)
                page_layout.addStretch()
                self.stack.addWidget(page)

        content_layout.addWidget(self.stack)
        # Wide toolbars can scroll at high display scaling without forcing every
        # destination, including Dashboard, beyond the active work area.
        for index in range(self.stack.count()):
            page = self.stack.widget(index)
            if page is self.settings_page:
                continue  # Settings already scrolls its form above a persistent footer.
            page_layout = page.layout()
            if isinstance(page_layout, QVBoxLayout):
                scroll = scroll_form_body(page_layout, footer_items=0)
                if page is self.inventory_page:
                    self._inventory_scroll = scroll

        layout.addWidget(sidebar)
        layout.addWidget(content)
        self.setCentralWidget(central)
        self.nav.currentRowChanged.connect(self.change_page)
        first_visible = next(
            (row for row in range(self.nav.count()) if not self.nav.isRowHidden(row)),
            -1,
        )
        self.nav.setCurrentRow(first_visible)
        if QApplication.instance().styleSheet() != STYLESHEET:
            self.setStyleSheet(STYLESHEET)

    def _apply_navigation_permissions(self, pages):
        permissions = {
            "Dashboard": ("expenses.view", "employees.view"),
            "Purchases": ("purchases.view",),
            "Suppliers": ("suppliers.view",),
            "Dismantling & Recovery": ("dismantling.view", "dismantling.manage"),
            "Inventory": ("inventory.view",),
            "Customers": ("customers.view",),
            "Sales Orders": ("sales.view", "sales.manage"),
            "Sales & Invoices": ("invoices.view",),
            "Payments & Receipts": (
                "receipts.view", "supplier_payments.view",
            ),
            "Expenses": ("expenses.view", "expenses.manage", "expenses.post"),
            "Accounting": ("accounting.view",),
            "Employees": ("employees.view", "employees.manage"),
            "Reports": (
                "accounting.view", "employees.view", "inventory.view",
                "dismantling.view", "sales.view", "receipts.view",
                "supplier_payments.view", "expenses.view",
            ),
            "Settings": (
                "settings.view", "settings.manage", "documents.view",
                "backups.view", "backups.create", "backups.restore",
            ),
            "Security": ("users.manage",),
        }
        try:
            with get_db() as session:
                for index, name in enumerate(pages):
                    allowed = any(
                        actor_has_permission(
                            self.current_user, permission, db_session=session
                        )
                        for permission in permissions.get(name, ())
                    )
                    self.nav.setRowHidden(index, not allowed)
        except Exception as exc:
            for index in range(self.nav.count()):
                self.nav.setRowHidden(index, True)
            logger.exception("Could not determine navigation permissions")
            QMessageBox.warning(
                self,
                "Navigation unavailable",
                f"Permissions could not be verified. Navigation is hidden until access can be checked.\n\n{exc}",
            )

    def change_page(self, index):
        if index < 0 or (self.current_user is not None and self.nav.isRowHidden(index)):
            return
        self.stack.setCurrentIndex(index)
        if index == 0 and self.dashboard_page:
            self.dashboard_page.load_data()
        # If navigating to Purchases, refresh purchase listing
        if index == 1 and self.purchase_page:
            self.purchase_page.load_purchases()
        # If navigating to Suppliers, refresh supplier listing
        elif index == 2 and self.supplier_page:
            self.supplier_page.load_suppliers()
        # If navigating to Dismantling & Recovery, refresh dismantling listing
        elif index == 3 and self.dismantling_page:
            self.dismantling_page.load_dismantling_entries()
        # If navigating to Inventory, refresh stock and movement summaries
        elif index == 4 and self.inventory_page:
            self.inventory_page.load_inventory()
            self._inventory_scroll.verticalScrollBar().setValue(0)
        # If navigating to Customers, refresh the customer catalogue
        elif index == 5 and self.customer_page:
            self.customer_page.load_customers()
        elif index == 6 and self.sales_order_page:
            self.sales_order_page.load_orders()
        elif index == 7 and self.sales_invoice_page:
            self.sales_invoice_page.load_invoices()
        elif index == 8 and self.payments_receipts_page:
            self.payments_receipts_page.load_data()
        elif index == 9 and self.expense_page:
            self.expense_page.load_expenses()
        elif index == 10 and self.accounting_page:
            self.accounting_page.load_data()
        elif index == 11 and self.employee_page:
            self.employee_page.load_data()
        elif index == 13 and self.settings_page:
            self.settings_page.load_data()
        elif index == 14 and self.security_page:
            self.security_page.load_data()

    def logout(self):
        """End the in-memory session; app.py presents the lock/login dialog."""
        from services.security_service import logout

        if self.current_user is not None:
            with get_db() as session:
                logout(session, actor_context=self.current_user)
        self.current_user = None
        self.clear_protected_page_state()
        self.centralWidget().hide()

    def clear_protected_page_state(self):
        self.current_user = None
        for dialog in self.findChildren(QDialog):
            dialog.reject()
            dialog.deleteLater()
        while self.stack.count():
            page = self.stack.widget(0)
            self.stack.removeWidget(page)
            page.deleteLater()
        for attribute in (
            "purchase_page", "supplier_page", "dismantling_page",
            "inventory_page", "customer_page", "sales_order_page",
            "sales_invoice_page", "payments_receipts_page", "expense_page",
            "accounting_page", "dashboard_page", "settings_page",
            "employee_page", "security_page",
        ):
            setattr(self, attribute, None)
