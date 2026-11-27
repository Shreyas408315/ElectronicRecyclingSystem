# Legacy grant reconciliation decision

26 November 2026 · Read-only analysis of the current acceptance snapshot identified in the [database investigation](acceptance_database_discrepancy_investigation_20261125.md).

The [seed](../services/security_service.py#L244) fills missing built-ins and removes five named historical Factory Manager grants. It reports and preserves other surplus grants, unknown codes, metadata drift and role-name collisions. The current acceptance snapshot has no such drift. The source catalogue was compared by code, module, action and description. Effective access was computed as each user's union of role grants and compared with the proposed union, including unchanged custom-role contributions if present.

| Built-in role | Actual / specified | Proposed grant additions | Proposed removals |
| --- | ---: | --- | --- |
| System Administrator | 52 / 52 | None | None |
| Factory Manager | 42 / 42 | None | None |
| Procurement | 6 / 6 | None | None |
| Inventory Operator | 3 / 3 | None | None |
| Sales Operator | 14 / 14 | None | None |
| Accounts & Finance | 27 / 27 | None | None |
| HR/Employee Manager | 6 / 6 | None | None |
| Read-only Auditor | 11 / 11 | None | None |

Users 1, 2 and 3 are active and have System Administrator, Factory Manager and Accounts & Finance respectively. Each would gain and lose zero effective permissions. The clone contains no custom roles, role-name collisions, retired or unknown codes, or metadata drift. No observed customization would be lost. Both retest copies independently match the matrix. The older copy's additional active Accounts & Finance user would also have zero effective change on that copy. These findings apply to the identified snapshots.

## Recommended policy

Make the versioned matrix authoritative for system roles after separate approval. Put deliberate extensions in explicitly owned custom roles. On a drifted deployment an authoritative comparison can remove accidental excess access and expose reliance on unrecorded operational grants. Adding missing grants can also expand access for assigned users. Require individual impact review and workflow owner approval before either change. Classify unknown codes by reference and ownership. Preserve custom-role links and audit history. Quarantine confirmed retired codes from new assignment before considering any deletion, and keep a disposition record. Resolve custom roles that occupy a system role name explicitly. An exact match merits a recorded no-op.

## Proposed execution and rollback

1. Identify the authorized target by file identity and version. Quiesce application writers, take and verify a uniquely named SQLite backup, and export a protected manifest of role IDs, grant edges, user assignments, metadata and effective deltas. Recompute against the current target immediately before approval.
2. Review the exact add/remove set and role-name collision decisions on a fresh clone. Hold deployment if an expected workflow loses access, a code is unclassified, or the fingerprints drift. Rehearse the inverse on that clone.
3. If approved, use a versioned transactional migration for approved built-in grant edges only. Preserve role and user IDs, assignments, custom grants and audit history. Record version, actor, timestamp and before/after diff. Verify per-role and per-user differences, untouched data, administrator access, key denials and new logins. Refresh sessions and restart the relevant UI view before acceptance.
4. Abort on precondition or validation failure. After commit, apply an approved inverse delta from the exact before manifest, checking for intervening edits and retaining later business and audit history. Consider full-file recovery only as a separately approved last resort with exclusive access and explicit review of intervening writes.

No reconciliation, role edit or account operation was performed.
