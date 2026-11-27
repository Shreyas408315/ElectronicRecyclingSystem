from PySide6.QtCore import QEvent, QTimer, Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QDialog, QFrame, QHeaderView, QLabel, QScrollArea, QSizePolicy, QTableWidget,
    QVBoxLayout, QWidget,
)


class DataGrid(QTableWidget):
    """Keep compact fields readable and give spare space to descriptive columns."""

    _WIDE_HEADERS = (
        "name", "description", "reason", "address", "remarks", "path", "notes", "contact person",
    )
    _COMPACT_HEADERS = {"#", "id", "code", "date", "status", "unit"}

    def __init__(self, *args, adaptive_columns=True, **kwargs):
        super().__init__(*args, **kwargs)
        self.setAlternatingRowColors(True)
        self.setWordWrap(False)
        self.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.verticalHeader().setDefaultSectionSize(32)
        self.verticalHeader().setMinimumSectionSize(28)
        self._wide_columns = None
        self._column_minimums = {}
        self._compact_columns = None
        self._configured_stretch = ()
        self._fit_timer = QTimer(self)
        self._fit_timer.setSingleShot(True)
        self._adaptive_columns = adaptive_columns
        if adaptive_columns:
            self.horizontalHeader().setResizeContentsPrecision(64)
            self._fit_timer.timeout.connect(self._fit_columns)
            self.model().rowsInserted.connect(self._queue_fit)
            self.model().rowsRemoved.connect(self._queue_fit)
            self.model().dataChanged.connect(self._queue_fit)

    def set_column_layout(self, *, minimums, compact=(), stretch=()):
        """Set minimums by column index and identify columns that need content sizing."""
        self._column_minimums = dict(minimums)
        self._compact_columns = set(compact)
        self._configured_stretch = tuple(stretch)
        self._wide_columns = None
        self._queue_fit()

    def setHorizontalHeaderLabels(self, labels):
        super().setHorizontalHeaderLabels(labels)
        for column, label in enumerate(labels):
            self.horizontalHeaderItem(column).setToolTip(label)

    def setItem(self, row, column, item):
        if item.text() and not item.toolTip():
            item.setToolTip(item.text())
        super().setItem(row, column, item)

    def setCellWidget(self, row, column, widget):
        super().setCellWidget(row, column, widget)
        if widget is not None:
            label = widget if isinstance(widget, QLabel) else widget.findChild(QLabel)
            if label is not None and label.text().strip():
                value = label.text().strip()
                if not widget.toolTip():
                    widget.setToolTip(value)
                if not label.toolTip():
                    label.setToolTip(value)
        self._queue_fit()

    def sizeHintForColumn(self, column):
        return max(self._column_minimums.get(column, 0), super().sizeHintForColumn(column))

    def showEvent(self, event):
        super().showEvent(event)
        self._queue_fit()

    def viewportEvent(self, event):
        handled = super().viewportEvent(event)
        if event.type() == QEvent.Type.Resize and event.size().width() != event.oldSize().width():
            self._queue_fit()
        return handled

    def _queue_fit(self, *_args):
        if self._adaptive_columns and self.isVisible() and not self._fit_timer.isActive():
            self._fit_timer.start(0)

    def _fit_columns(self):
        header = self.horizontalHeader()
        columns = [i for i in range(self.columnCount()) if not self.isColumnHidden(i)]
        if not columns:
            return
        labels = {
            i: self.horizontalHeaderItem(i).text() if self.horizontalHeaderItem(i) else ""
            for i in columns
        }
        if self._wide_columns is None:
            stretch = self._configured_stretch or [
                i for i in columns
                if header.sectionResizeMode(i) == QHeaderView.ResizeMode.Stretch
            ]
            self._wide_columns = (
                stretch if 0 < len(stretch) < len(columns) else [
                    i for i, label in labels.items()
                    if any(part in label.casefold() for part in self._WIDE_HEADERS)
                ]
            ) or [columns[0]]
            if self._compact_columns is None:
                self._compact_columns = {
                    i for i, label in labels.items()
                    if i not in stretch and (
                        label.casefold() in self._COMPACT_HEADERS
                        or label.casefold().endswith((" id", " code", " date", " status", " no."))
                    )
                }
            header.setStretchLastSection(False)
            header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
            for column in self._compact_columns.intersection(columns):
                header.setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)

        metrics = self.fontMetrics()
        header_metrics = header.fontMetrics()
        minimum = {}
        preferred = {}
        for column, label in labels.items():
            heading = max(header.sectionSizeHint(column), header_metrics.horizontalAdvance(label) + 16)
            lower = max(heading, self._column_minimums.get(column, 0))
            if column in self._compact_columns:
                minimum[column] = preferred[column] = max(lower, self.sizeHintForColumn(column))
                continue
            if column not in self._column_minimums:
                lower = max(lower, 110 if column in self._wide_columns else 64)
            content = max(
                (metrics.horizontalAdvance(cell.text()) + 26
                 for row in range(min(self.rowCount(), 32))
                 if (cell := self.item(row, column)) is not None),
                default=0,
            )
            minimum[column] = lower
            preferred[column] = max(lower, min(content, 260 if column in self._wide_columns else 165))

        available = self.viewport().width()
        widths = minimum.copy()
        room = max(0, available - sum(widths.values()))
        for column in columns:
            growth = min(room, preferred[column] - widths[column])
            widths[column] += growth
            room -= growth
        expandable = [
            column for column in self._wide_columns
            if column in widths and column not in self._compact_columns
        ]
        for index, column in enumerate(expandable):
            widths[column] += room // len(expandable) + (index < room % len(expandable))
        for column, width in widths.items():
            if column not in self._compact_columns:
                header.resizeSection(column, width)


def scroll_form_body(layout: QVBoxLayout, *, footer_items: int = 1) -> QScrollArea:
    """Wrap the form body while leaving its existing actions in the outer layout."""
    body = QWidget()
    content = QVBoxLayout(body)
    content.setContentsMargins(0, 0, 6, 0)
    content.setSpacing(layout.spacing())
    for _ in range(layout.count() - footer_items):
        stretch = layout.stretch(0)
        item = layout.takeAt(0)
        if item.widget() is not None:
            content.addWidget(item.widget(), stretch, item.alignment())
        elif item.layout() is not None:
            child_layout = item.layout()
            child_layout.setParent(None)
            content.addLayout(child_layout, stretch)
        else:
            content.addItem(item)
    scroll = QScrollArea()
    scroll.setFrameShape(QFrame.Shape.NoFrame)
    scroll.setWidgetResizable(True)
    scroll.setWidget(body)
    scroll.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    layout.insertWidget(0, scroll, 1)
    return scroll


class BoundedDialog(QDialog):
    """Cap dialog dimensions at the available desktop work area."""

    def showEvent(self, event):
        available = self.screen().availableGeometry()
        width = max(1, available.width() - 32)
        height = max(1, available.height() - 64)
        minimum = self.minimumSize()
        self.setMinimumSize(min(minimum.width(), width), min(minimum.height(), height))
        self.setMaximumSize(width, height)
        self.resize(min(self.width(), width), min(self.height(), height))
        super().showEvent(event)
