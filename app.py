from PySide6.QtCore import QEvent, QObject, QTimer
from PySide6.QtWidgets import QApplication
from database.connection import initialize_database
from ui.main_window import MainWindow
from ui.auth_dialogs import FirstRunAdministratorDialog, LoginDialog
from ui.presentation import apply_application_style
from database.connection import get_db
from services.security_service import (
    current_actor_context, is_session_locked, needs_first_run_setup,
    record_session_activity,
)


class _SessionInputFilter(QObject):
    _ACTIVITY_EVENTS = {
        QEvent.Type.KeyPress, QEvent.Type.MouseButtonPress,
        QEvent.Type.Wheel, QEvent.Type.TouchBegin,
    }

    def eventFilter(self, watched, event):
        if event.spontaneous() and event.type() in self._ACTIVITY_EVENTS:
            actor = current_actor_context()
            if actor is not None:
                record_session_activity(actor_context=actor)
        return super().eventFilter(watched, event)


def _lock_expired_window(window):
    if not window.isVisible() or not is_session_locked():
        return False
    window.hide()
    window.clear_protected_page_state()
    return True


def main():
    initialize_database()
    app = QApplication([])
    app.setApplicationName("Electronic Recycling Factory")
    apply_application_style(app)
    activity_filter = _SessionInputFilter(app)
    app.installEventFilter(activity_filter)
    with get_db() as session:
        first_run = needs_first_run_setup(session)
    if first_run:
        setup = FirstRunAdministratorDialog()
        if setup.exec() != setup.DialogCode.Accepted:
            return
    login = LoginDialog()
    if login.exec() != login.DialogCode.Accepted:
        return
    window = MainWindow(current_user=login.authenticated_session)
    window.show()

    # The session state is memory-only.  Locking returns to the login screen
    # rather than retaining a recoverable credential or token on disk.
    def check_session_lock():
        nonlocal window
        if not _lock_expired_window(window):
            return
        relogin = LoginDialog()
        if relogin.exec() == relogin.DialogCode.Accepted:
            window.close()
            window = MainWindow(current_user=relogin.authenticated_session)
            window.show()
        else:
            window.close()

    lock_timer = QTimer(app)
    lock_timer.timeout.connect(check_session_lock)
    lock_timer.start(30_000)
    app.exec()

if __name__ == "__main__":
    main()
