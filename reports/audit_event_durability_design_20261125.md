# Audit-event durability design

26 November 2026 · Design for review

The [P2 guard and sink](../services/security_service.py#L329) queue real denied grants on the SQLAlchemy session after validating the actor and database. The outer transaction end callback inserts independently on the same engine. A silent boolean probe never queues an event. Failed sign-ins are anonymous and logout is database scoped. The [P2 tests](../tests/test_security_p2_boundaries.py#L94) verify persistence across normal rollback and denial despite sink failure.

The crash window begins when the denial is detected and ends at the independent commit. It includes time in the business transaction and any crash, forced exit or I/O failure during delivery. There is no retry after sink failure. Savepoint completion leaves the queue pending. A fresh SQLite 3.50.4 two-connection WAL experiment exited 0. A flushed write under `BEGIN IMMEDIATE` caused `SQLITE_BUSY` on the second writer, even though it targeted a different table. After business rollback, the audit write committed on the second connection and the counts were zero business rows and one audit row. This was a standalone synthetic experiment.

## Options

| Option | Cost and guarantees |
| --- | --- |
| Outbox table written by the business transaction | Rolls back with the denial. An independent connection to the same SQLite file encounters the same single-writer lock. Either variant leaves the relevant crash window. |
| Local append-only file | Independent of the business writer. Requires framed records, locking, durable flush, a torn-tail rule, retention controls, and independently durable replay state. Rotation and concurrent writers need explicit design. |
| Per-environment SQLite spool | Independent writer lock and atomic append. SQLite supplies transaction recovery and integrity checks. Requires ACLs, disk budgeting, synchronous commits, durable environment identity and an idempotent destination insert. Recommended for review. |

## Recommended recovery contract

1. Use a dedicated local spool outside business and backup target paths, with separate environment directories and restrictive Windows ACLs. Assign a persistent environment ID anchored to the actual database, with explicit rules for deliberate moves and acceptance clones. On ambiguous identity or restored copies, quarantine pending records for operator review. Never replay an original's backlog into a clone.
2. On a real denial, generate an event UUID and synchronously commit to the spool before returning the denial. Keep original timestamp, scope, actor or anonymous marker, permission, action and numeric target reference only. Apply the same reviewed policy to existing independent sign-in and logout events. Probes stay silent. Use SQLite durability settings appropriate for the local volume and measure latency and full-disk behavior.
3. Replay with a separate destination transaction after the business writer releases its lock. Use a unique event UUID, or a receipt record written atomically with the audit insert, under a separately approved schema change. Keep records pending on lock or I/O failure with bounded backoff. Mark delivered after destination commit. A crash between commit and acknowledgement causes replay, with the destination transaction deduplicating by UUID. Preserve adoption and acknowledgement history under a defined retention policy.
4. Keep every denied operation denied when spool or delivery fails. Raise an operational alert, record the incident through the approved local channel, and provide backlog age, size and disk health. If a crash occurs before spool commit, or both durable storage and alerting fail, evidence of that specific attempt can still be lost. A committed spool record remains recoverable across process restart subject to filesystem and device guarantees. Replay never flushes or commits a business session.

Validation after design approval should cover forced process termination before and after spool commit, termination after destination commit and before acknowledgement, torn or inaccessible storage, disk full, competing writers, duplicate replay, restart across a moved database, foreign-clone or restore isolation, source-user deletion and a silent probe stress run. Verify exactly one destination event per committed eligible UUID, preserved target and timestamp, and zero denied business changes. No new mechanism or schema was implemented.
