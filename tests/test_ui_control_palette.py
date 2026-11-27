import pytest
from PySide6.QtCore import QDate, QPoint, Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCalendarWidget, QComboBox, QDateEdit,
    QDateTimeEdit, QDialogButtonBox, QDoubleSpinBox, QFormLayout, QLineEdit,
    QSpinBox, QToolButton, QVBoxLayout, QWidget,
)

from ui.presentation import _CalendarPresentation, apply_application_style
from ui.widgets import BoundedDialog, DataGrid, scroll_form_body


@pytest.fixture
def light_controls():
    app = QApplication.instance() or QApplication([])
    previous_sheet, previous_palette, previous_font = app.styleSheet(), app.palette(), app.font()
    previous_scheme = app.styleHints().colorScheme()
    previous_filter = app.findChild(_CalendarPresentation)
    inherited = QPalette(previous_palette)
    for role in (
        QPalette.Window, QPalette.Base, QPalette.Button, QPalette.Midlight,
        QPalette.Mid, QPalette.Dark, QPalette.Shadow, QPalette.ToolTipBase,
    ):
        inherited.setColor(role, QColor("#111827"))
    app.setPalette(inherited)
    apply_application_style(app)
    try:
        yield app
    finally:
        event_filter = app.findChild(_CalendarPresentation)
        if event_filter is not None and previous_filter is None:
            app.removeEventFilter(event_filter)
            event_filter.setParent(None)
            event_filter.deleteLater()
        app.setStyleSheet(previous_sheet)
        set_color_scheme = getattr(app.styleHints(), "setColorScheme", None)
        if set_color_scheme is not None:
            set_color_scheme(previous_scheme)
        app.setPalette(previous_palette)
        app.setFont(previous_font)


def _assert_light_editor(widget):
    image = widget.grab().toImage()
    for x, y in ((image.width() - 30, image.height() // 2), (5, image.height() - 5)):
        assert image.pixelColor(x, y).lightness() >= 210


@pytest.mark.parametrize("editor_type", [QDateEdit, QDateTimeEdit])
def test_date_keyboard_mouse_calendar_and_disabled_surface(light_controls, editor_type):
    editor = editor_type()
    editor.setCalendarPopup(True)
    editor.setDisplayFormat("yyyy-MM-dd")
    editor.setMinimumDate(QDate(2026, 11, 5))
    editor.setMaximumDate(QDate(2026, 12, 31))
    editor.setDate(QDate(2026, 11, 15))
    editor.resize(250, 35)
    editor.show()
    try:
        editor.setFocus()
        light_controls.processEvents()
        _assert_light_editor(editor)
        assert editor.displayFormat() == "yyyy-MM-dd"
        editor.setCurrentSection(QDateTimeEdit.DaySection)
        QTest.keyClick(editor, Qt.Key_Up)
        assert editor.date() == QDate(2026, 11, 16)

        QTest.mouseMove(editor, QPoint(editor.width() - 10, editor.height() // 2))
        QTest.mouseClick(editor, Qt.LeftButton, pos=QPoint(editor.width() - 10, editor.height() // 2))
        light_controls.processEvents()
        calendar = editor.calendarWidget()
        assert calendar.isVisible()
        assert calendar.width() >= 308
        assert calendar.headerTextFormat().foreground().color() == QColor("#334155")
        assert calendar.dateTextFormat(QDate.currentDate()).fontUnderline()
        view = calendar.findChild(QAbstractItemView, "qt_calendar_calendarview")
        assert view.palette().color(QPalette.Base) == QColor("#ffffff")
        assert view.palette().color(QPalette.HighlightedText) == QColor("#ffffff")
        assert view.palette().color(QPalette.Disabled, QPalette.Text) == QColor("#475569")
        # Check painted cells as well as the palette. Qt can draw a native
        # popup background even when the calendar has the expected palette.
        calendar_image = view.viewport().grab().toImage()
        model = view.model()
        day_cells = [
            view.visualRect(model.index(row, column)).topLeft() + QPoint(3, 3)
            for row in range(1, model.rowCount())
            for column in range(1, model.columnCount())
        ]
        assert sum(calendar_image.pixelColor(point).lightness() >= 210 for point in day_cells) >= 30

        previous = calendar.findChild(QToolButton, "qt_calendar_prevmonth")
        following = calendar.findChild(QToolButton, "qt_calendar_nextmonth")
        assert not previous.isEnabled()
        assert not following.icon().isNull()
        following.click()
        assert calendar.monthShown() == 12
        previous.click()
        assert calendar.monthShown() == 11
        option = next(
            model.index(row, column)
            for row in range(model.rowCount())
            for column in range(1, model.columnCount())
            if str(model.index(row, column).data()) == "20"
        )
        point = view.visualRect(option).center()
        QTest.mouseMove(view.viewport(), point)
        QTest.mouseClick(view.viewport(), Qt.LeftButton, pos=point)
        light_controls.processEvents()
        assert editor.date() == QDate(2026, 11, 20)
        assert not calendar.isVisible()

        QTest.mouseClick(editor, Qt.LeftButton, pos=QPoint(editor.width() - 10, editor.height() // 2))
        light_controls.processEvents()
        assert calendar.isVisible()
        QTest.keyClick(view, Qt.Key_Right)
        QTest.keyClick(view, Qt.Key_Return)
        assert editor.date() == QDate(2026, 11, 21)
        assert not calendar.isVisible()

        editor.setEnabled(False)
        light_controls.processEvents()
        _assert_light_editor(editor)
        QTest.mouseClick(editor, Qt.LeftButton, pos=QPoint(editor.width() - 10, editor.height() // 2))
        assert not calendar.isVisible()
        assert editor.date() == QDate(2026, 11, 21)
    finally:
        editor.close()


@pytest.mark.parametrize("editable", [False, True])
def test_combobox_popup_keyboard_selection_hover_and_disabled_state(light_controls, editable):
    combo = QComboBox()
    combo.setEditable(editable)
    combo.addItems(["First", "Second", "Unavailable"])
    combo.model().item(2).setEnabled(False)
    combo.resize(230, 34)
    combo.show()
    try:
        if light_controls.platformName() == "windows":
            assert QTest.qWaitForWindowExposed(combo, 1500)
            combo.activateWindow()
            assert QTest.qWaitForWindowActive(combo, 1500)
        else:
            light_controls.processEvents()
            assert combo.isVisible()
        combo.setFocus()
        light_controls.processEvents()
        _assert_light_editor(combo)
        QTest.mouseClick(combo, Qt.LeftButton, pos=QPoint(combo.width() - 10, combo.height() // 2))
        # Qt's popup ignores the opening click's release for a short interval.
        QTest.qWait(450)
        view = combo.view()
        assert view.isVisible()
        assert view.palette().color(QPalette.Base) == QColor("#ffffff")
        assert view.palette().color(QPalette.Text) == QColor("#0f172a")
        assert view.palette().color(QPalette.Highlight) == QColor("#dbeafe")
        point = view.visualRect(combo.model().index(1, 0)).center()
        QTest.mouseMove(view.viewport(), point)
        QTest.qWait(70)
        QTest.mousePress(view.viewport(), Qt.LeftButton, pos=point)
        QTest.qWait(100)
        QTest.mouseRelease(view.viewport(), Qt.LeftButton, pos=point)
        QTest.qWait(60)
        assert combo.currentIndex() == 1
        QTest.keyClick(combo, Qt.Key_Up)
        assert combo.currentIndex() == 0
        combo.setEnabled(False)
        light_controls.processEvents()
        _assert_light_editor(combo)
        QTest.mouseClick(combo, Qt.LeftButton, pos=QPoint(combo.width() - 10, combo.height() // 2))
        assert not view.isVisible()
    finally:
        combo.close()


def test_scrolled_dialog_keeps_light_numeric_editors_grid_and_footer(light_controls):
    dialog = BoundedDialog()
    layout = QVBoxLayout(dialog)
    form = QFormLayout()
    integer, decimal = QSpinBox(), QDoubleSpinBox()
    integer.setValue(4)
    decimal.setValue(12.5)
    form.addRow("Integer", integer)
    form.addRow("Decimal", decimal)
    for row in range(14):
        form.addRow(f"Additional field {row}", QLineEdit())
    layout.addLayout(form)
    grid = DataGrid(0, 2)
    grid.setHorizontalHeaderLabels(["Description", "Total"])
    layout.addWidget(grid)
    footer = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
    layout.addWidget(footer)
    scroll = scroll_form_body(layout)
    dialog.resize(460, 310)
    dialog.show()
    try:
        light_controls.processEvents()
        assert scroll.verticalScrollBar().maximum() > 0
        assert not scroll.isAncestorOf(footer)
        _assert_light_editor(integer)
        _assert_light_editor(decimal)
        QTest.mouseClick(integer, Qt.LeftButton, pos=QPoint(integer.width() - 8, 6))
        assert integer.value() == 5
        decimal.setEnabled(False)
        _assert_light_editor(decimal)
        scroll.ensureWidgetVisible(grid)
        light_controls.processEvents()
        viewport = grid.viewport().grab().toImage()
        assert viewport.pixelColor(viewport.width() // 2, viewport.height() // 2) == QColor("#ffffff")
        assert footer.isVisibleTo(dialog)
        assert footer.geometry().bottom() < dialog.height()
    finally:
        dialog.close()
