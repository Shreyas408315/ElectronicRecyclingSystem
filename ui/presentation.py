from pathlib import Path

from PySide6.QtCore import QDate, QEvent, QObject, Qt
from PySide6.QtGui import QColor, QFont, QPalette, QTextCharFormat
from PySide6.QtWidgets import QApplication, QCalendarWidget


class _CalendarPresentation(QObject):
    def eventFilter(self, widget, event):
        if event.type() == QEvent.Type.Polish and isinstance(widget, QCalendarWidget):
            # The generic table header padding must not squeeze the seven day columns.
            widget.setMinimumSize(308, 232)
            heading = widget.headerTextFormat()
            heading.setFontWeight(QFont.Weight.DemiBold)
            heading.setBackground(QColor("#f1f5f9"))
            heading.setForeground(QColor("#334155"))
            widget.setHeaderTextFormat(heading)
        if event.type() == QEvent.Type.Show and isinstance(widget, QCalendarWidget):
            today = QDate.currentDate()
            previous = widget.property("_erpHighlightedDate")
            if previous != today:
                if isinstance(previous, QDate) and previous.isValid():
                    widget.setDateTextFormat(previous, QTextCharFormat())
                current = widget.dateTextFormat(today)
                current.setFontWeight(QFont.Weight.Bold)
                current.setFontUnderline(True)
                widget.setDateTextFormat(today, current)
                widget.setProperty("_erpHighlightedDate", today)
        return False


def apply_application_style(app: QApplication) -> None:
    """Apply the same Fusion palette to the shell, modal windows and popups."""
    set_color_scheme = getattr(app.styleHints(), "setColorScheme", None)
    if set_color_scheme is not None:
        set_color_scheme(Qt.ColorScheme.Light)
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 9))
    palette = QPalette()
    for role, color in (
        (QPalette.Window, "#f8fafc"),
        (QPalette.WindowText, "#0f172a"),
        (QPalette.Base, "#ffffff"),
        (QPalette.AlternateBase, "#f8fafc"),
        (QPalette.Text, "#0f172a"),
        (QPalette.Button, "#ffffff"),
        (QPalette.ButtonText, "#0f172a"),
        (QPalette.Highlight, "#dbeafe"),
        (QPalette.HighlightedText, "#172554"),
        (QPalette.PlaceholderText, "#64748b"),
        (QPalette.Light, "#ffffff"),
        (QPalette.Midlight, "#e2e8f0"),
        (QPalette.Mid, "#cbd5e1"),
        (QPalette.Dark, "#64748b"),
        (QPalette.Shadow, "#475569"),
        (QPalette.ToolTipBase, "#ffffff"),
        (QPalette.ToolTipText, "#0f172a"),
        (QPalette.Link, "#1d4ed8"),
        (QPalette.LinkVisited, "#5b21b6"),
        (QPalette.BrightText, "#ffffff"),
    ):
        palette.setColor(role, QColor(color))
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText, QPalette.PlaceholderText):
        palette.setColor(QPalette.Disabled, role, QColor("#475569"))
    for role in (QPalette.Base, QPalette.Button):
        palette.setColor(QPalette.Disabled, role, QColor("#f1f5f9"))
    app.setPalette(palette)
    app.setStyleSheet(STYLESHEET)
    if app.findChild(_CalendarPresentation) is None:
        app.installEventFilter(_CalendarPresentation(app))


STYLESHEET = """
/* Global typography and background */
QMainWindow, #centralWidget {
    background-color: #f8fafc;
    color: #0f172a;
    font-size: 13px;
}

/* Sidebar container */
#sidebar {
    background-color: #0f172a;
    border-right: 1px solid #1e293b;
}
#sidebar QLabel, #sidebar QWidget {
    background-color: transparent;
}

/* Brand section: explicit background transparent and crisp white text */
#brandContainer {
    background-color: #0b1120;
    border-bottom: 1px solid #1e293b;
}
#brand {
    background-color: transparent;
    color: #ffffff;
    font-size: 16px;
    font-weight: 800;
    letter-spacing: 1px;
    line-height: 1.3;
}
#brandSub {
    background-color: transparent;
    color: #94a3b8;
    font-size: 11px;
    font-weight: 500;
    margin-top: 4px;
}

/* Navigation List */
#navigation {
    background-color: transparent;
    border: none;
    color: #c3cee0;
    font-size: 13px;
    font-weight: 500;
    padding: 7px 8px;
    outline: none;
}
#navigation::item {
    height: 33px;
    border-radius: 6px;
    margin-bottom: 2px;
    padding-left: 6px;
}
#navigation::item:hover {
    background-color: #1e293b;
    color: #f1f5f9;
}
#navigation::item:selected {
    background-color: #2563eb;
    color: #ffffff;
    font-weight: 600;
}

/* Content Area */
#contentContainer {
    background-color: #f8fafc;
}
#placeholderPage {
    background-color: #f8fafc;
}
#heading {
    font-size: 24px;
    font-weight: 700;
    color: #0f172a;
    margin-bottom: 8px;
}
#muted {
    color: #64748b;
    font-size: 14px;
}

/* Supplier Page Specific Headers */
#supplierPageTitle {
    font-size: 22px;
    font-weight: 700;
    color: #0f172a;
}
#supplierPageSubtitle {
    font-size: 13px;
    color: #64748b;
    margin-top: 2px;
}

/* Metric Cards */
#metricsContainer {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
}
#metricCard {
    background-color: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 6px;
}
#metricTitle {
    font-size: 12px;
    font-weight: 600;
    color: #64748b;
}
#metricBigValue {
    font-size: 22px;
    font-weight: 700;
    color: #0f172a;
}
#tableCountLabel {
    font-size: 13px;
    font-weight: 600;
    color: #475569;
}

/* Filter bar */
#filterBar {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
}
#filterLabel {
    font-size: 12px;
    font-weight: 600;
    color: #475569;
}

/* Buttons */
QPushButton {
    border-radius: 6px;
    font-size: 13px;
    font-weight: 500;
    padding: 4px 11px;
    min-height: 21px;
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    color: #0f172a;
}
QPushButton:disabled {
    background-color: #e2e8f0;
    color: #64748b;
    border: 1px solid #cbd5e1;
}
#primaryButton {
    background-color: #2563eb;
    color: #ffffff;
    border: 1px solid #1d4ed8;
    font-weight: 600;
    padding: 4px 13px;
}
#primaryButton:hover {
    background-color: #1d4ed8;
}
#primaryButton:pressed {
    background-color: #1e40af;
}
#primaryButton:disabled {
    background-color: #e2e8f0;
    color: #64748b;
    border: 1px solid #cbd5e1;
}
#secondaryButton {
    background-color: #ffffff;
    color: #334155;
    border: 1px solid #cbd5e1;
}
#secondaryButton:hover {
    background-color: #f1f5f9;
    color: #0f172a;
    border-color: #94a3b8;
}
#secondaryButton:pressed {
    background-color: #e2e8f0;
}
#secondaryButton:disabled {
    background-color: #f8fafc;
    color: #475569;
    border-color: #e2e8f0;
}
#dangerButton {
    background-color: #dc2626;
    color: #ffffff;
    border: 1px solid #b91c1c;
    font-weight: 600;
}
#dangerButton:hover {
    background-color: #b91c1c;
}
#successButton {
    background-color: #16a34a;
    color: #ffffff;
    border: 1px solid #15803d;
    font-weight: 600;
}
#successButton:hover {
    background-color: #15803d;
}
#dangerButton:disabled, #successButton:disabled {
    background-color: #e2e8f0;
    color: #64748b;
    border: 1px solid #cbd5e1;
}

/* Form Inputs & Controls */
QLineEdit, QComboBox, QAbstractSpinBox, QTextEdit, QPlainTextEdit {
    background-color: #ffffff;
    color: #0f172a;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 4px 8px;
    min-height: 20px;
    selection-background-color: #bfdbfe;
    selection-color: #1e3a8a;
}
QLineEdit { placeholder-text-color: #64748b; }
QLineEdit:hover:enabled, QComboBox:hover:enabled, QAbstractSpinBox:hover:enabled,
QTextEdit:hover:enabled, QPlainTextEdit:hover:enabled {
    border-color: #94a3b8;
}
QLineEdit:focus, QComboBox:focus, QAbstractSpinBox:focus, QTextEdit:focus, QPlainTextEdit:focus {
    border: 1px solid #2563eb;
    background-color: #ffffff;
}
#readOnlyField {
    background-color: #f1f5f9;
    color: #475569;
    border: 1px dashed #cbd5e1;
    font-weight: 600;
}
QComboBox::drop-down, QDateTimeEdit::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    background: #f8fafc;
    border-left: 1px solid #e2e8f0;
    width: 24px;
}
QComboBox::drop-down:hover:enabled, QDateTimeEdit::drop-down:hover:enabled {
    background: #dbeafe;
}
QComboBox::drop-down:disabled, QDateTimeEdit::drop-down:disabled {
    background: #e2e8f0;
}
QComboBox::down-arrow, QDateEdit::down-arrow, QDateTimeEdit::down-arrow {
    image: url("@icons/chevron-down.png");
    width: 13px;
    height: 13px;
}
QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {
    subcontrol-origin: border;
    background: #f8fafc;
    border-left: 1px solid #e2e8f0;
    width: 21px;
}
QAbstractSpinBox::up-button { subcontrol-position: top right; border-bottom: 1px solid #e2e8f0; }
QAbstractSpinBox::down-button { subcontrol-position: bottom right; }
QAbstractSpinBox::up-button:hover:enabled, QAbstractSpinBox::down-button:hover:enabled {
    background: #dbeafe;
}
QAbstractSpinBox::up-button:disabled, QAbstractSpinBox::down-button:disabled {
    background: #e2e8f0;
}
QAbstractSpinBox::up-arrow {
    image: url("@icons/chevron-up.png");
    width: 12px;
    height: 12px;
}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {
    image: url("@icons/chevron-down.png");
    width: 12px;
    height: 12px;
}
QComboBox QAbstractItemView {
    background-color: #ffffff;
    color: #0f172a;
    border: 1px solid #cbd5e1;
    selection-background-color: #dbeafe;
    selection-color: #172554;
}
QComboBox QAbstractItemView::item:hover, QMenu::item:selected {
    background-color: #eff6ff;
    color: #172554;
}
QComboBox QAbstractItemView::item:selected {
    background-color: #dbeafe;
    color: #172554;
}
QComboBox QAbstractItemView::item:disabled, QMenu::item:disabled {
    color: #475569;
}
QMenu {
    background: #ffffff;
    color: #0f172a;
    border: 1px solid #cbd5e1;
}
QMenu::item {
    padding: 5px 22px;
}

/* Data Tables */
QTableView {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    gridline-color: #f1f5f9;
    outline: none;
}
QTableView::item {
    padding: 3px 6px;
    border-bottom: 1px solid #f1f5f9;
    color: #1e293b;
}
QTableView::item:alternate {
    background-color: #f8fafc;
}
QTableView::item:selected {
    background-color: #eff6ff;
    color: #1e40af;
    font-weight: 600;
}
QHeaderView {
    min-height: 32px;
}
QHeaderView::section {
    background-color: #f1f5f9;
    color: #475569;
    font-size: 12px;
    font-weight: 700;
    min-height: 32px;
    padding: 5px 7px;
    border: none;
    border-bottom: 2px solid #cbd5e1;
    border-right: 1px solid #e2e8f0;
}
QHeaderView::section:checked {
    background-color: #e2e8f0;
}

/* Dialogs and Details */
QDialog {
    background-color: #f8fafc;
    color: #0f172a;
}
QDialogButtonBox { background: #f8fafc; }
#dialogHeader {
    background-color: #0f172a;
    border-bottom: 1px solid #1e293b;
}
#dialogTitle {
    color: #ffffff;
    font-size: 18px;
    font-weight: 700;
}
#dialogDesc {
    color: #94a3b8;
    font-size: 12px;
    margin-top: 4px;
}
#dialogFooter {
    background-color: #ffffff;
    border-top: 1px solid #e2e8f0;
}
#formScrollArea, #formContainer {
    background-color: #f8fafc;
}
QGroupBox {
    font-weight: 700;
    font-size: 13px;
    color: #1e293b;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    margin-top: 12px;
    padding-top: 18px;
    background-color: #ffffff;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 14px;
    padding: 0 6px;
    background-color: #ffffff;
    color: #2563eb;
}
#errorBanner {
    background-color: #fef2f2;
    color: #991b1b;
    border: 1px solid #fecaca;
    border-radius: 6px;
    padding: 10px 14px;
    margin: 6px 24px;
    font-weight: 600;
}

/* Detail Dialog Elements */
#detailHeaderCard {
    background-color: #0f172a;
    border-bottom: 1px solid #1e293b;
}
#detailSupplierName {
    color: #ffffff;
    font-size: 20px;
    font-weight: 700;
}
#codeBadge {
    background-color: #1e293b;
    color: #38bdf8;
    border: 1px solid #334155;
    border-radius: 4px;
    font-size: 12px;
    font-weight: 700;
    padding: 3px 8px;
    margin-left: 10px;
}
#detailRegDate {
    color: #94a3b8;
    font-size: 12px;
    margin-top: 6px;
}
#detailMetricBar {
    background-color: #f8fafc;
}
#balanceCard {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
}
#metricValue {
    font-size: 20px;
    font-weight: 700;
    color: #0f172a;
}
#metricValuePrimary {
    font-size: 20px;
    font-weight: 700;
    color: #2563eb;
}
#metricSubtext {
    font-size: 11px;
    color: #64748b;
    margin-top: 2px;
}
#fieldVal {
    font-weight: 600;
    color: #0f172a;
    font-size: 13px;
}
#noticeBox {
    background-color: #eff6ff;
    border: 1px solid #bfdbfe;
    border-radius: 8px;
}
#noticeText {
    color: #1e40af;
    font-size: 12px;
    line-height: 1.4;
}
QTabWidget::pane {
    border: 1px solid #e2e8f0;
    background-color: #ffffff;
    border-radius: 0 0 8px 8px;
}
QTabBar::tab {
    background-color: #f1f5f9;
    color: #475569;
    font-weight: 600;
    padding: 7px 13px;
    border: 1px solid #e2e8f0;
    border-bottom: none;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    margin-right: 4px;
}
QTabBar::tab:selected {
    background-color: #ffffff;
    color: #2563eb;
    border: 1px solid #e2e8f0;
    border-bottom: 1px solid #ffffff;
}
QTabBar::tab:disabled {
    color: #94a3b8;
}
QWidget {
    selection-background-color: #dbeafe;
    selection-color: #172554;
}
QPushButton:hover, QToolButton:hover {
    background-color: #eff6ff;
    border-color: #94a3b8;
}
QPushButton:focus, QToolButton:focus {
    border: 1px solid #2563eb;
}
QPushButton:pressed {
    background-color: #e2e8f0;
}
#sidebar QPushButton#secondaryButton {
    background-color: #1e293b;
    border-color: #475569;
    color: #f8fafc;
}
#sidebar QPushButton#secondaryButton:hover {
    background-color: #334155;
}
QLineEdit:disabled, QComboBox:disabled, QAbstractSpinBox:disabled, QTextEdit:disabled,
QPlainTextEdit:disabled, QLineEdit:read-only {
    background-color: #f1f5f9;
    color: #475569;
}
QAbstractSpinBox QLineEdit, QComboBox QLineEdit {
    background-color: #ffffff;
    color: #0f172a;
    border: none;
    padding: 0;
    min-height: 0;
}
QAbstractSpinBox QLineEdit:disabled, QComboBox QLineEdit:disabled {
    color: #475569;
    background-color: #f1f5f9;
}
QLineEdit:disabled { placeholder-text-color: #475569; }
QCheckBox, QRadioButton { color: #0f172a; }
QCheckBox:disabled, QRadioButton:disabled { color: #475569; }
QCalendarWidget {
    color: #0f172a;
    background-color: #ffffff;
}
QCalendarWidget QWidget#qt_calendar_navigationbar {
    background-color: #f1f5f9;
}
QCalendarWidget QToolButton {
    background-color: #f1f5f9;
    color: #0f172a;
    border: 1px solid transparent;
    border-radius: 4px;
    padding: 2px 5px;
}
QCalendarWidget QToolButton:hover:enabled, QCalendarWidget QToolButton:pressed:enabled {
    background-color: #dbeafe;
    border-color: #bfdbfe;
}
QCalendarWidget QToolButton:focus { border-color: #2563eb; }
QCalendarWidget QToolButton:disabled { color: #475569; background-color: #e2e8f0; }
QCalendarWidget QToolButton#qt_calendar_prevmonth { qproperty-icon: url("@icons/chevron-left.png"); }
QCalendarWidget QToolButton#qt_calendar_nextmonth { qproperty-icon: url("@icons/chevron-right.png"); }
QCalendarWidget QAbstractItemView#qt_calendar_calendarview {
    background: #ffffff;
    alternate-background-color: #f1f5f9;
    border: none;
    gridline-color: #e2e8f0;
    selection-background-color: #1d4ed8;
    selection-color: #ffffff;
}
QCalendarWidget QAbstractItemView#qt_calendar_calendarview::item {
    padding: 0;
    border: none;
}
QCalendarWidget QAbstractItemView#qt_calendar_calendarview::item:hover:enabled {
    background-color: #eff6ff;
    color: #172554;
}
QCalendarWidget QAbstractItemView#qt_calendar_calendarview::item:selected {
    background-color: #1d4ed8;
    color: #ffffff;
}
QCalendarWidget QAbstractItemView#qt_calendar_calendarview::item:disabled {
    background-color: #f1f5f9;
    color: #475569;
}
QTableView::item:hover {
    background-color: #f1f5f9;
}
QTableView::item:selected:hover {
    background-color: #dbeafe;
    color: #172554;
}
QTableCornerButton::section, QHeaderView {
    background-color: #f1f5f9;
}
QHeaderView::section:vertical {
    background-color: #f1f5f9;
    padding: 0 4px;
}
QScrollBar {
    background: #f1f5f9;
    border: none;
    margin: 0;
}
QScrollBar:vertical { width: 13px; }
QScrollBar:horizontal { height: 13px; }
QScrollBar::handle {
    background: #94a3b8;
    border: 2px solid #f1f5f9;
    border-radius: 5px;
}
QScrollBar::handle:hover { background: #64748b; }
QScrollBar::handle:vertical { min-height: 24px; }
QScrollBar::handle:horizontal { min-width: 24px; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QToolTip {
    color: #0f172a;
    background-color: #ffffff;
    border: 1px solid #94a3b8;
    padding: 4px;
}
QTabBar::tab:selected { color: #1d4ed8; }
QTabBar::tab:disabled { color: #64748b; }

""".replace("@icons", Path(__file__).with_name("icons").as_posix())
