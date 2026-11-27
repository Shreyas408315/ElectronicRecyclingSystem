# P2 security policies

25 November 2026 · Working tree based on `6d54157a141fb419fcf490f281d0eb2a52e1f733`

## Denial auditing

| Event | Persistence and contents |
| --- | --- |
| A trusted, active actor lacks a grant during a protected operation | Write `authorization_denied` independently to the actor's owning database. Keep the actor ID and time of the attempt. Record only the permission code and the supplied target type and numeric ID when available. The permission code is the default target. Password administration and managed-document lookups pass a target ID. |
| Navigation, visibility, enabled-state, and optional-section probes | Use `actor_has_permission`. A negative result is silent. A subsequent request through `require_permission` remains enforceable and independently audited on a grant denial. |
| Failed authentication | Write one anonymous `authentication_failed` row to the database receiving the sign-in attempt. Record the timestamp. Unknown, ambiguous, inactive, malformed and wrong-credential requests share the same public error. Credentials, usernames and session identifiers stay out of the event. |
| Explicit logout | With the owning database session, write an independently persisted `logout` with the user target and revoke the trusted session. A supplied foreign session is rejected before an audit row or revocation. Repeated logout is idempotent. An explicit process-only logout revokes the trusted session without a database event. |
| Expired, revoked, missing, fabricated, inactive or foreign actor | Fail closed. Access probes and repeated requests using invalid principals create no per-operation grant-denial rows. Session expiry still locks and clears the UI. Existing account and credential activity keeps its transactional audit behavior. |
| Missing document or rows filtered out of a document list | Missing IDs and query-level omissions produce no grant-denial event on their own. A real document lookup rejected by a grant check still records the missing grant and caller-supplied target ID. |

A small queue lives on each SQLAlchemy business session. The outer transaction's end triggers a separate connection and transaction against the same engine, including after rollback. Inner savepoints leave the queue pending. Attempts that end before accessing the database can write immediately. No authorization checks run in the audit sink, and the sink never commits the business session. The schema is unchanged. If an attributed user no longer exists at persistence time, the event keeps its target and action with a null actor foreign key.

An event queued behind an open transaction becomes visible after that transaction ends. An abrupt process exit before that point can lose the queue. A storage failure is logged with a traceback and leaves the operation denied. This implementation has no retry queue. Across a normal rollback, a separate-session test verifies audit persistence even when the denied transaction had already flushed an unrelated write. [Security service](../services/security_service.py), [boundary tests](../tests/test_security_p2_boundaries.py)

## Built-in role seed reconciliation

The code defines fixed names and a permission matrix. The Security UI assigns existing roles to users and has no built-in grant or permission editor. Startup has historically filled missing catalogue entries and grants, with an explicit removal list for five sensitive Factory Manager grants. The application does not establish who owns miscellaneous legacy grants, retired permission codes, role-name collisions, or metadata drift. That leaves their reconciliation policy unresolved.

| State | P2 seed behavior |
| --- | --- |
| Missing built-in permission or grant | Insert the missing catalogue entry or grant using the existing seed behavior. Fresh initialization creates no users. |
| The five explicitly retired Factory Manager grants | Keep the existing named removal for `backups.view`, `backups.create`, `backups.restore`, `employees.private.view`, and `employees.export_private`. |
| Other surplus grants on built-in roles, retired or custom permission codes, existing metadata | Preserve them. Log sorted drift by code and built-in role name after the seed flush. Unrecognized codes are reported as retired or custom because the catalogue alone cannot distinguish the two. |
| Custom roles, existing role assignments, users, audit history | Preserve the rows and relationships. Flag a role sharing a built-in name while marked non-system. Stay with the existing treatment of the coincident name pending policy. |

The built-in definitions remain at eight roles, 52 permissions and 161 grants. Fresh initialization and reseeding matched the catalogue exactly. Pytest and an independent synthetic legacy check covered a missing built-in permission and grant, named legacy removal, preserved surplus and retired/custom grants, metadata and role-name drift, custom role membership, user accounts and audit history. The synthetic legacy check logged the remaining drift after each of two runs, with equivalent database results and zero foreign-key errors. These results apply to the isolated fixtures. [Security service](../services/security_service.py), [boundary tests](../tests/test_security_p2_boundaries.py), [baseline role matrix](rbac_api_inventory_20261125.md)

The recommended policy for a separately approved migration is to version the matrix and make it authoritative for built-in roles. If administrators need extensions, establish an explicit custom-role mechanism first. Inventory an approved isolated copy and review effective-grant changes by role and user. Identify custom role and permission references and any role-name collisions. Agree how retired codes and metadata should be retained for history, then require an approved backup, a scoped migration, and pre- and post-migration authorization checks. No such reconciliation ran in P2.
