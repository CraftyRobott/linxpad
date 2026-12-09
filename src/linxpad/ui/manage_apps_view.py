"""Manage installed application visibility."""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)


_STYLE = """
QWidget#manage_apps_panel {
    background-color: rgba(20, 20, 20, 0.98);
    border: 1px solid #444;
    border-radius: 16px;
}
QLabel {
    color: #cccccc;
    background: transparent;
    font-size: 13px;
}
QLabel#title {
    color: #ffffff;
    font-size: 20px;
    font-weight: bold;
}
QLabel#muted {
    color: #888888;
}
QLineEdit {
    color: #eeeeee;
    background: #2a2a2a;
    border: 1px solid #444;
    border-radius: 7px;
    padding: 9px 11px;
    font-size: 13px;
}
QScrollArea {
    border: 1px solid #383838;
    border-radius: 8px;
    background: #222222;
}
QCheckBox {
    color: #dddddd;
    background: transparent;
    spacing: 10px;
    padding: 7px 5px;
    font-size: 13px;
}
QCheckBox::indicator {
    width: 17px;
    height: 17px;
    border: 1px solid #666666;
    border-radius: 4px;
    background: #2d2d2d;
}
QCheckBox::indicator:checked {
    background: #eeeeee;
    border-color: #eeeeee;
}
QPushButton {
    color: #eeeeee;
    background: #333333;
    border: 1px solid #555555;
    border-radius: 7px;
    padding: 8px 18px;
}
QPushButton:hover {
    background: #444444;
}
"""


class ManageAppsView(QWidget):
    """Fullscreen overlay for showing or hiding individual installed apps."""

    closed = pyqtSignal()

    def __init__(self, state, on_visibility_changed, parent=None):
        super().__init__(parent)
        self._state = state
        self._on_visibility_changed = on_visibility_changed
        self._rows = []
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet(_STYLE)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        self._background = QWidget(self)
        self._background.setStyleSheet("background: rgba(0, 0, 0, 0.68);")

        self._panel = QWidget(self)
        self._panel.setObjectName("manage_apps_panel")
        self._panel.setFixedWidth(540)
        layout = QVBoxLayout(self._panel)
        layout.setContentsMargins(26, 24, 26, 22)
        layout.setSpacing(12)

        title = QLabel("Manage Applications")
        title.setObjectName("title")
        layout.addWidget(title)

        description = QLabel("Choose which installed applications appear in LinxPad.")
        description.setObjectName("muted")
        description.setWordWrap(True)
        layout.addWidget(description)

        self._search = QLineEdit()
        self._search.setPlaceholderText("Filter applications…")
        self._search.textChanged.connect(self._filter_rows)
        layout.addWidget(self._search)

        self._count = QLabel()
        self._count.setObjectName("muted")
        layout.addWidget(self._count)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._list = QWidget()
        self._list_layout = QVBoxLayout(self._list)
        self._list_layout.setContentsMargins(10, 8, 10, 8)
        self._list_layout.setSpacing(2)
        self._scroll.setWidget(self._list)
        self._scroll.setMinimumHeight(260)
        self._scroll.setMaximumHeight(440)
        layout.addWidget(self._scroll)

        footer = QHBoxLayout()
        footer.addStretch()
        close = QPushButton("Done")
        close.clicked.connect(self._close)
        footer.addWidget(close)
        layout.addLayout(footer)

        self._populate()

    def _populate(self):
        while self._list_layout.count():
            item = self._list_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        self._rows.clear()

        apps = sorted(self._state.apps.values(), key=lambda app: app.name.casefold())
        for app in apps:
            checkbox = QCheckBox(app.name)
            checkbox.setChecked(not self._state.is_app_hidden(app.id))
            checkbox.setToolTip(app.comment or app.exec)
            checkbox.toggled.connect(
                lambda visible, app_id=app.id: self._set_visible(app_id, visible)
            )
            self._list_layout.addWidget(checkbox)
            self._rows.append((app.name.casefold(), checkbox))

        self._list_layout.addStretch()
        self._update_count()

    def _set_visible(self, app_id: str, visible: bool):
        self._state.set_app_hidden(app_id, not visible)
        self._update_count()
        self._on_visibility_changed()

    def _update_count(self):
        total = len(self._state.apps)
        visible = sum(not self._state.is_app_hidden(app_id) for app_id in self._state.apps)
        self._count.setText(f"{visible} of {total} applications visible")

    def _filter_rows(self, query: str):
        query = query.casefold().strip()
        for name, checkbox in self._rows:
            checkbox.setVisible(not query or query in name)

    def showEvent(self, event):
        super().showEvent(event)
        self._populate()
        self._search.clear()
        self._search.setFocus()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._background.setGeometry(self.rect())
        width = min(540, max(320, self.width() - 40))
        self._panel.setFixedWidth(width)
        height = self._panel.sizeHint().height()
        self._panel.setGeometry(
            (self.width() - width) // 2,
            (self.height() - height) // 2,
            width,
            height,
        )

    def _close(self):
        self.hide()
        self.closed.emit()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self._close()
        else:
            super().keyPressEvent(event)

    def mousePressEvent(self, event):
        if not self._panel.geometry().contains(event.pos()):
            self._close()
        else:
            super().mousePressEvent(event)
