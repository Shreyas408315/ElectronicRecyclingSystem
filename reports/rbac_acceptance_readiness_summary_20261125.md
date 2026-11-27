# RBAC acceptance readiness summary

26 November 2026 · Application-wide acceptance remains open. HEAD `6d54157a141fb419fcf490f281d0eb2a52e1f733` on `main`, with the existing P1/P2 working-tree implementation and all eight earlier RBAC reports preserved.

| Status | Finding and remaining decision |
| --- | --- |
| Verified | The original acceptance file currently has 43 active system accounts and exactly matches the default chart. The older retest has zero. Source fingerprints and logical comparisons are recorded. |
| Unresolved | The historical baseline fingerprint is missing. The older retest corroborates a zero-chart branch, and the original chart is consistent with default-chart creation. The original change's cause and historical file identity remain unverified. [Database investigation](acceptance_database_discrepancy_investigation_20261125.md) |
| Verified on snapshot | The current acceptance data matches all eight built-in roles, 52 permissions and 161 grants. All three users have zero projected effective-access change. No observed customization would be lost in this snapshot. |
| Pending approval | Decide whether built-in roles should become authoritative for future drift. No reconciliation is needed on the observed clone. [Legacy-grant decision](legacy_grant_reconciliation_decision_20261125.md) |
| Root cause verified, correction pending approval | Three open source events are blocked by absent mappings, with an additional cash mapping needed for settlement and a posting-period prerequisite. No source journal or duplicate event was found. Finance must confirm the mappings, period treatment and rehearsal before any retry. [Accounting review](accounting_review_investigation_20261125.md) |
| Verified limitation, design pending review | A same-file SQLite writer cannot always persist a denial while the business transaction owns the write lock. A separate spool would reduce the crash window after a synchronous commit. [Audit durability design](audit_event_durability_design_20261125.md) |
| Pending execution | Manual acceptance for all eight roles and workflows A–E is planned on disposable synthetic data. [GUI acceptance plan](eight_role_gui_acceptance_plan_20261125.md) |

Phase 14.41 evidence comprises read-only inspection of three isolated snapshots with passing SQLite quick and foreign-key checks, unchanged source DB/WAL/SHM fingerprints, a read-only role and effective-access comparison, a successful standalone SQLite writer experiment, and report and Git whitespace validation. The [preserved P2 run](rbac_p2_coverage_update_20261125.md#verification) reported 25 focused, 98 cross-module and 347 full-suite tests passed, all exit 0, and 426 resolved actor-context calls. Phase 14.41 did not rerun pytest or execute manual GUI acceptance.

No production access, database mutations, migrations, account creation, grant changes, accounting retries or restores occurred in this phase. The original acceptance data remains preserved for review.
