from datetime import datetime, timedelta

import pytest
from PySide6.QtWidgets import QApplication
from sqlalchemy import select

from app import _lock_expired_window
from database.connection import get_db
from database.models import User
from services import security_service
from services.security_service import AuthorizationError, authenticate, logout
from services.supplier_service import list_suppliers
from ui.main_window import MainWindow
from ui.security_page import CreateUserDialog


@pytest.fixture
def controlled_login(authenticated_actor, monkeypatch):
    now = [datetime(2026, 11, 25, 10)]
    monkeypatch.setattr(security_service, "_session_now", lambda: now[0])
    with get_db() as session:
        actor = authenticate(
            session, authenticated_actor.username, "Fixture-admin-password-2026!",
            timeout_minutes=2,
        )
    try:
        yield actor, now
    finally:
        logout(actor_context=actor)


def test_idle_status_polling_does_not_refresh_session(controlled_login):
    actor, now = controlled_login
    started = now[0]
    for seconds in (30, 60, 90):
        now[0] = started + timedelta(seconds=seconds)
        assert not security_service.is_session_locked()
        assert security_service.current_actor_context() == actor
        with get_db() as session:
            assert list_suppliers(session, actor_context=actor) == []
    now[0] = started + timedelta(minutes=2)
    assert security_service.is_session_locked()
    assert not security_service.record_session_activity(actor_context=actor)
    with get_db() as session, pytest.raises(AuthorizationError):
        list_suppliers(session, actor_context=actor)


def test_explicit_user_activity_extends_session_and_logout_revokes_it(controlled_login):
    actor, now = controlled_login
    now[0] += timedelta(seconds=90)
    assert security_service.record_session_activity(actor_context=actor)
    now[0] += timedelta(seconds=90)
    assert not security_service.is_session_locked()
    logout(actor_context=actor)
    assert security_service.is_session_locked()
    assert not security_service.record_session_activity(actor_context=actor)
    with get_db() as session, pytest.raises(AuthorizationError):
        list_suppliers(session, actor_context=actor)


def test_expiry_blocks_stale_dialog_and_clears_protected_pages(controlled_login):
    app = QApplication.instance() or QApplication([])
    actor, now = controlled_login
    window = MainWindow(current_user=actor)
    dialog = CreateUserDialog(actor, window)
    window.show()
    dialog.show()
    assert window.stack.count() > 0
    dialog.username.setText("expired-dialog-create")
    dialog.full_name.setText("Expired Dialog User")
    dialog.password.setText("Test-stale-dialog-2026!")
    dialog.confirm_password.setText("Test-stale-dialog-2026!")
    now[0] += timedelta(minutes=2)

    assert security_service.is_session_locked()
    dialog.create()
    assert "expired" in dialog.error_label.text()
    assert _lock_expired_window(window)
    assert not window.isVisible()
    assert window.stack.count() == 0
    assert window.supplier_page is None
    assert not dialog.isVisible()
    with get_db() as session:
        assert session.scalar(select(User.id).where(User.username == "expired-dialog-create")) is None
    window.close()
    app.processEvents()
