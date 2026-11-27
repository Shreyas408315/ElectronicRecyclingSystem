from PySide6.QtWidgets import QDialogButtonBox, QFormLayout, QLabel, QLineEdit, QMessageBox, QVBoxLayout
from ui.widgets import BoundedDialog

import database.connection as db_connection
from services.security_service import AuthenticationError, authenticate, create_first_administrator


class FirstRunAdministratorDialog(BoundedDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Create first administrator")
        self.setModal(True)
        self.resize(470, 285)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 18, 22, 18)
        heading = QLabel("Create the first administrator")
        heading.setObjectName("heading")
        layout.addWidget(heading)
        note = QLabel("Choose a username and password for this installation.")
        note.setWordWrap(True)
        note.setObjectName("muted")
        layout.addWidget(note)
        form = QFormLayout()
        self.full_name = QLineEdit()
        self.username = QLineEdit()
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm = QLineEdit()
        self.confirm.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("Full name", self.full_name)
        form.addRow("Username", self.username)
        form.addRow("Password", self.password)
        form.addRow("Confirm password", self.confirm)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setObjectName("primaryButton")
        buttons.accepted.connect(self.create)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def create(self):
        if self.password.text() != self.confirm.text():
            QMessageBox.warning(self, "Password", "The passwords do not match.")
            return
        try:
            with db_connection.get_db() as session:
                create_first_administrator(session, username=self.username.text(), password=self.password.text(), full_name=self.full_name.text())
        except AuthenticationError as exc:
            QMessageBox.warning(self, "Administrator setup", str(exc))
            return
        self.accept()


class LoginDialog(BoundedDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Sign in")
        self.setModal(True)
        self.resize(420, 210)
        self.authenticated_session = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 18, 22, 18)
        heading = QLabel("Sign in")
        heading.setObjectName("heading")
        layout.addWidget(heading)
        form = QFormLayout()
        self.username = QLineEdit()
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("Username", self.username)
        form.addRow("Password", self.password)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        submit = buttons.button(QDialogButtonBox.StandardButton.Ok)
        submit.setText("Sign in")
        submit.setObjectName("primaryButton")
        buttons.accepted.connect(self.login)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def login(self):
        try:
            with db_connection.get_db() as session:
                self.authenticated_session = authenticate(session, self.username.text(), self.password.text())
        except AuthenticationError as exc:
            QMessageBox.warning(self, "Sign in", str(exc))
            return
        self.accept()
