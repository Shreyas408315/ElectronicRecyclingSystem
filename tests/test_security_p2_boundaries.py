import json
from datetime import datetime, timedelta

import pytest
from sqlalchemy import create_engine, delete, event, select
from sqlalchemy.orm import sessionmaker

from database.connection import Base, get_db
from database.models import Permission, Role, RolePermission, Supplier, User, UserAuditEvent, UserRole
from services import security_service as security
from services.supplier_service import create_supplier


_PASSWORD = "Boundary-test-password-2026!"


def _role(session, admin, username, role="Sales Operator"):
    user = security.create_user(
        session, actor_context=admin, username=username, full_name=username,
        password=_PASSWORD, role_names=[role],
    )
    return security.authenticate(session, user.username, _PASSWORD)


def test_password_denial_has_identical_response_before_target_lookup(authenticated_actor):
    with get_db() as session:
        actor = _role(session, authenticated_actor, "limited-password-user")
    messages = []
    selected_users = []

    def collect(connection, cursor, sql, parameters, context, executemany):
        if sql.lstrip().lower().startswith("select users."):
            selected_users.append(parameters)

    with get_db() as session:
        engine = session.get_bind()
        event.listen(engine, "before_cursor_execute", collect)
        try:
            for target in (authenticated_actor.user_id, 1000000):
                with pytest.raises(security.AuthorizationError) as denied:
                    security.change_password(
                        session, actor_context=actor, user_id=target,
                        current_password=_PASSWORD, new_password="New-boundary-password-2026!",
                    )
                messages.append(str(denied.value))
        finally:
            event.remove(engine, "before_cursor_execute", collect)
        session.rollback()
    assert messages == ["Permission required: users.manage."] * 2
    assert selected_users and all(params == (actor.user_id,) for params in selected_users)
    with get_db() as session:
        events = session.scalars(select(UserAuditEvent).where(
            UserAuditEvent.action == "authorization_denied", UserAuditEvent.user_id == actor.user_id,
        )).all()
        assert {entry.source_id for entry in events} == {authenticated_actor.user_id, 1000000}
        assert all(entry.source_type == "User" for entry in events)
    security.logout(actor_context=actor)


def test_password_and_logout_scope_do_not_cross_databases(authenticated_actor, tmp_path):
    engine = create_engine(f"sqlite:///{(tmp_path / 'security-other.db').as_posix()}")
    Base.metadata.create_all(engine)
    other_sessions = sessionmaker(bind=engine)
    try:
        with other_sessions.begin() as other:
            security.create_first_administrator(
                other, username="other-admin", password=_PASSWORD, full_name="Other Administrator",
            )
            other_actor = security.authenticate(other, "other-admin", _PASSWORD)
            assert other_actor.user_id == authenticated_actor.user_id
        with get_db() as session:
            active = security.authenticate(session, authenticated_actor.username, "Fixture-admin-password-2026!")
            security.change_password(
                session, actor_context=active, user_id=active.user_id,
                current_password="Fixture-admin-password-2026!", new_password="Updated-boundary-password-2026!",
            )
            assert not security.actor_has_permission(authenticated_actor, "users.manage", db_session=session)
        with other_sessions() as other:
            assert security.actor_has_permission(other_actor, "users.manage", db_session=other)
            with pytest.raises(security.AuthorizationError, match="different database"):
                security.logout(other, actor_context=active)
            assert other.scalar(select(UserAuditEvent.id).where(UserAuditEvent.action == "logout")) is None
        with get_db() as session:
            assert security.actor_has_permission(active, "users.manage", db_session=session)
            security.logout(session, actor_context=active)
        with get_db() as session:
            assert not security.actor_has_permission(active, "users.manage", db_session=session)
            assert session.scalar(select(UserAuditEvent.id).where(UserAuditEvent.action == "logout")) is not None
        security.logout(actor_context=other_actor)
    finally:
        engine.dispose()


def test_actual_denial_survives_rollback_and_permission_probes_are_silent(authenticated_actor):
    with get_db() as session:
        supplier = create_supplier(session, {"business_name": "Original business"}, actor_context=authenticated_actor)
        supplier_id = supplier.id
        actor = _role(session, authenticated_actor, "audit-user")
    with get_db() as session:
        assert not security.actor_has_permission(actor, "users.manage", db_session=session)
    before = datetime.now()
    with pytest.raises(security.AuthorizationError):
        with get_db() as session:
            session.get(Supplier, supplier_id).business_name = "Uncommitted change"
            session.flush()
            security.require_permission(
                actor, "users.manage", db_session=session,
                source_type="User", source_id=authenticated_actor.user_id,
            )
    with get_db() as session:
        assert session.get(Supplier, supplier_id).business_name == "Original business"
        [denial] = session.scalars(select(UserAuditEvent).where(
            UserAuditEvent.action == "authorization_denied",
        )).all()
        assert (denial.user_id, denial.source_type, denial.source_id) == (
            actor.user_id, "User", authenticated_actor.user_id,
        )
        assert json.loads(denial.after_values) == {"permission": "users.manage"}
        assert before <= denial.created_at <= datetime.now()
    with pytest.raises(security.AuthenticationError):
        with get_db() as session:
            security.authenticate(session, "unknown", "Incorrect-password-2026!")
    with get_db() as session:
        failure = session.scalar(select(UserAuditEvent).where(UserAuditEvent.action == "authentication_failed"))
        assert failure is not None
        assert failure.user_id is None and failure.after_values is None
    security.logout(actor_context=actor)


def test_security_audit_sink_failure_still_denies_and_rolls_back(authenticated_actor, caplog):
    with get_db() as session:
        actor = _role(session, authenticated_actor, "audit-error-user")
        engine = session.get_bind()

    def deny_audit_write(connection, cursor, sql, parameters, context, executemany):
        if sql.lstrip().lower().startswith("insert into user_audit_events"):
            raise OSError("Audit storage test failure")

    event.listen(engine, "before_cursor_execute", deny_audit_write)
    try:
        with pytest.raises(security.AuthorizationError):
            with get_db() as session:
                session.add(Supplier(supplier_code="AUDIT-000001", business_name="Never committed"))
                security.require_permission(actor, "users.manage", db_session=session)
    finally:
        event.remove(engine, "before_cursor_execute", deny_audit_write)
    assert "Could not persist 1 independent security audit events" in caplog.text
    with get_db() as session:
        assert session.scalar(select(Supplier.id)) is None
    security.logout(actor_context=actor)


def test_seed_preserves_ambiguous_legacy_customizations_and_reports_drift(authenticated_actor):
    with get_db() as session:
        assert not any(security._builtin_seed_drift(session).values())
        factory = session.scalar(select(Role).where(Role.name == "Factory Manager"))
        missing = session.scalar(select(Permission).where(Permission.code == "purchases.view"))
        existing = session.scalar(select(Permission).where(Permission.code == "sales.view"))
        existing.description = "Legacy metadata"
        retired = Permission(code="legacy.retired", module="Legacy", action="Read", description="Legacy grant")
        custom = Role(name="Custom Legacy Role", is_system=False)
        session.add_all([retired, custom])
        session.flush()
        session.add_all([
            RolePermission(role_id=factory.id, permission_id=retired.id),
            RolePermission(role_id=custom.id, permission_id=retired.id),
            UserRole(user_id=authenticated_actor.user_id, role_id=custom.id),
        ])
        session.execute(delete(RolePermission).where(
            RolePermission.role_id == factory.id, RolePermission.permission_id == missing.id,
        ))
        session.flush()
        expected_users = session.scalars(select(User.id)).all()
        expected_assignments = session.execute(select(UserRole.user_id, UserRole.role_id)).all()
        for _ in range(2):
            security._seed_security_catalogue(session)
            drift = security._builtin_seed_drift(session)
            assert drift["missing_grants"] == []
            assert drift["retired_or_custom_permissions"] == ["legacy.retired"]
            assert drift["permission_metadata_drift"] == ["sales.view"]
            assert drift["surplus_builtin_grants"] == [("Factory Manager", "legacy.retired")]
            assert session.scalars(select(User.id)).all() == expected_users
            assert session.execute(select(UserRole.user_id, UserRole.role_id)).all() == expected_assignments
            assert session.scalar(select(RolePermission.id).where(
                RolePermission.role_id == custom.id, RolePermission.permission_id == retired.id,
            )) is not None
