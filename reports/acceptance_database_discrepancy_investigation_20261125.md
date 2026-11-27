# Acceptance database discrepancy investigation

26 November 2026 · Branch `main` · HEAD `6d54157a141fb419fcf490f281d0eb2a52e1f733`

**Finding.** The original acceptance database has 43 active system accounts. The older GUI retest database has zero. Both are valid observations from distinct files. The original's chart exactly matches the default chart specification. The evidence does not establish the identity of the file behind the earlier zero-account inspection or who added the chart.

## File identities

Paths below are relative to `D:\ERS-Acceptance`. All listed files are on Windows device ID `12430027650499878240`. Timestamps are UTC. IDs are Windows file IDs reported by Python stat.

| File | File ID | Bytes | Created UTC | Modified UTC | SHA-256 |
| --- | --- | --- | --- | --- | --- |
| `acceptance.db` | 2367204554136617035 | 1118208 | 2026-11-13T15:53:08.601Z | 2026-11-14T20:42:38.247Z | `ae6a4d1d9ab2e3b52bdd1433e0fc167b24d1bffd770dbd6d72c0bb508a9e4531` |
| `acceptance.db-wal` | 3659174697238604 | 0 | 2026-11-14T20:53:47.689Z | 2026-11-14T20:53:47.689Z | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `acceptance.db-shm` | 2814749767106637 | 32768 | 2026-11-14T20:53:47.689Z | 2026-11-25T10:02:26.703Z | `fd4c9fda9cd3f9ae7c962b0ddf37232294d55580e1aa165aa06129b8549389eb` |
| `gui-retest.db` | 281474976710770 | 1126400 | 2026-11-14T20:34:51.809Z | 2026-11-21T09:42:26.227Z | `8d43fb72287b673d04d2b8cf26b08f39a5cc465425769dbe36a66f048d51c88d` |
| `gui-retest.db-wal` | 3940649673949299 | 0 | 2026-11-25T09:57:03.576Z | 2026-11-25T09:57:03.576Z | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `gui-retest.db-shm` | 2533274790396020 | 32768 | 2026-11-25T09:57:03.576Z | 2026-11-25T09:57:03.576Z | `fd4c9fda9cd3f9ae7c962b0ddf37232294d55580e1aa165aa06129b8549389eb` |
| `gui-retest-20261125-1526\gui-retest.db` | 281474976710776 | 1118208 | 2026-11-25T09:58:33.075Z | 2026-11-25T09:58:33.094Z | `c6d68a222cccb3a3ebed9a69f6dfb3232f711a036c58798eb961028d789869e7` |
| `gui-retest-20261125-1526\gui-retest.db-wal` | 562949953421434 | 37112 | 2026-11-25T09:59:00.614Z | 2026-11-25T10:00:43.161Z | `4a1c633153d3b749659ef43091a2e65c8da913fb40c0f8dc246ed5c91cdbf786` |
| `gui-retest-20261125-1526\gui-retest.db-shm` | 281474976710779 | 32768 | 2026-11-25T09:59:00.614Z | 2026-11-25T10:00:14.434Z | `f5ab8bcad7e7cf7093e6e5d647942a06efe4de1b47113a3ae993619f0f00f9e7` |

The investigation created fresh byte copies of the three database files and the nonempty dated-retest WAL in an isolated temporary directory. Hashes matched the inputs. SQLite opened only the isolated copies with `mode=ro` and `query_only=ON`. The original SHM files were fingerprinted and excluded from the copies so SQLite could construct its own local WAL index. Pre- and post-inspection hashes, identities, sizes and write times matched for all nine source files. The dated retest was also checked with a separate main-only copy. Its WAL adds one login to the audit count and leaves the chart count unchanged. No production file was accessed.

## Logical comparison

| Snapshot | SQLite schema cookie / user version / tables | Accounts / mappings / periods | Open review / journals | Users / assignments / audit rows | Roles / permissions / grants |
| --- | --- | --- | --- | --- | --- |
| Original acceptance | 236 / 0 / 54 | 43 / 0 / 0 | 3 / 0 | 3 / 3 / 136 | 8 / 52 / 161 |
| Older GUI retest | 1 / 0 / 54 | 0 / 0 / 0 | 4 / 0 | 4 / 4 / 174 | 8 / 52 / 161 |
| Dated GUI retest, with WAL | 1 / 0 / 54 | 43 / 0 / 0 | 3 / 0 | 3 / 3 / 137 | 8 / 52 / 161 |

All three passed `quick_check` and had zero `foreign_key_check` rows. Their ordered application schema definitions share SHA-256 `7e4ff79a18edb30de74ee7dded7e5347e94ca0444e173d9cfe0e5d95bec31b5e`. The schema cookie is SQLite internal state. Its value alone cannot identify a migration or invocation. Both populated charts have the exact same 43 code/name/system-key tuples and all rows carry the system chart description. Counts and audit action groupings were compared without reading password hashes.

## Timeline and confidence

- **13 November** · Acceptance file creation at 15:53:08 UTC. The original audit records first Administrator creation on the 13th, two subsequent user creations by that date, and no later account creation. The four early screenshots and 27 visual-regression screenshots record UI state. They carry no database identity manifest. The acceptance launcher targets the original and calls initialization. Its source establishes capability, with no durable invocation record for this change.
- **14 November** · The older retest file was created at 20:34:51 UTC. It shares the first 109 original audit rows and then diverges at audit row 110. The original's 43 chart rows all report created and updated time `2026-11-14 20:38:20` in SQLite. Its file last-write time is 20:42:38 UTC. The column timestamps are timezone-naive. The chart, flags and uniform description strongly support default-chart creation. The [chart seeder](../services/account_service.py#L215) and [explicit Accounting UI action](../ui/accounting_page.py#L651) can produce those records. [Startup initialization](../database/connection.py#L215) seeds Security and current chart creation is a separate action. There is no observed chart action in the Security audit and no evidence identifying the actor, exact invocation, older runtime version, or import path.
- **18–21 November** · The older retest has an additional Purchase review item, a fourth user, and newer logins. It is consistent with a zero-chart branch of the acceptance history. Its continued use and distinct identity prevent it from proving the earlier reading of the original.
- **25 November** · The dated retest launcher names the original as source and the nested file as its isolated target. The retest main file contains the 43-account chart and the original's 136 audit rows in the same order. The WAL carries one further login. Its main-file hash differs from the original, so this is corroborating logical evidence, with different bytes.
- **Prior inspections** · The user-supplied Project Progress and Remaining Work attachment, sections 6–7, describes a pre-cloning baseline with zero accounts, three open items in the then-isolated GUI retest, and a final read-only check with 43 accounts and a changed hash in the original. The [baseline audit](rbac_coverage_audit_20261125.md#verification) records the same discrepancy. The older retest has four items today. Its later Purchase event dates to 18 November. The prior summary and current brief identify the original by path. The available reports and inventoried evidence do not include either historical raw fingerprint, command output or Windows file ID. Present-day path and identity are confirmed above. Historical file identity is unverified.

The acceptance backups directory, the older retest backup directory and the dated retest backup directory contained no backup files. All three database snapshots have zero backup history records. The older retest is the only located zero-chart database and has independent later activity. No located backup proves the original's earlier state.

**Disposition.** Keep the discrepancy unresolved. The source data supports 43 legitimate default accounts and three genuine mapping exceptions. The missing baseline artifact, original checksum or read-only output is required to conclusively tie the historical observations to the same file. Preserve all three sources and sidecars.
