# RBAC P1 remediation coverage update

25 November 2026 · Branch `main` · Source baseline `6d54157a141fb419fcf490f281d0eb2a52e1f733`

The six P1 findings in the [preserved application-wide audit](rbac_coverage_audit_20261125.md) are remediated in the working tree. This update and the [current API and caller inventory](rbac_api_inventory_p1_20261125.md) supplement the two original reports. Application-wide RBAC acceptance and release acceptance remain open.

| Workstream | Status | Remediation and verification |
| --- | --- | --- |
| Journal validation | Implemented | Read-only period lookup with an explicit missing/closed-period result. Read-only Auditor validation leaves period rows unchanged after commit. Direct provisioning still requires the existing period-management grant. Authorized journal writes retain their existing automatic period handling. |
| Backup and restore targets | Implemented | Validate the runtime engine, authorized session and resolved database path together. List and verify only approved paths. Restore verifies and records history on an isolated stage before replacing the active database. Preserve explicit confirmation, SHA-256, safety copy and failure behavior. |
| Session inactivity | Implemented | Polling and authorization checks are read-only with respect to inactivity. Spontaneous Qt key, mouse press, wheel and touch input refresh a live session. Expiry clears the main window and closes cached dialogs. Clock-controlled tests verify poll behavior, explicit activity, expiry, logout and a stale save denial. |
| Employee document privacy | Implemented | Apply employee private view permission to managed writes alongside existing category/entity grants. Category-only private records cannot move to a public category. Employee-linked documents remain private even when recategorized. The Factory Manager role stays unchanged. |
| Sales dispatch stock | Implemented | Require a valid fulfilment/order/line/item match, exact quantity, eligible order state and sufficient per-line reservation. Verify before stock mutation. Stage the line and stock posting in the same savepoint. Preserve duplicate and rollback protections. |
| Four direct UI reads | Implemented | Replace supplier, expense category, account and dismantling stock data reads with guarded field projections. Refresh and save paths recheck the relevant grants and clear unauthorized cached state. |

## Files and review boundaries

| Files | Changes |
| --- | --- |
| [accounting_common.py](../services/accounting_common.py), [journal_service.py](../services/journal_service.py) | Separate the non-mutating validation lookup from journal-write provisioning. |
| [backup_management_service.py](../services/backup_management_service.py) | Bind runtime engine, authorized session, database and backup directory. Verify files read-only and finish restore staging before replacement. |
| [security_service.py](../services/security_service.py), [app.py](../app.py), [main_window.py](../ui/main_window.py) | Separate activity recording, timer checks and UI teardown. |
| [document_service.py](../services/document_service.py) | Protect private employee document management, output and classification. |
| [inventory_service.py](../services/inventory_service.py), [sales_order_service.py](../services/sales_order_service.py) | Verify dispatch origin and stage fulfilment lines before posting stock. |
| [purchase_service.py](../services/purchase_service.py), [purchase_form_dialog.py](../ui/purchase_form_dialog.py) | Minimal supplier contact projection and denied-state clearing. |
| [expense_service.py](../services/expense_service.py), [expense_page.py](../ui/expense_page.py) | Scoped category prefill, save recheck and denied-state clearing. |
| [account_service.py](../services/account_service.py), [accounting_page.py](../ui/accounting_page.py) | Scoped account prefill, save recheck and denied-state clearing. |
| [dismantling_service.py](../services/dismantling_service.py), [dismantling_detail_dialog.py](../ui/dismantling_detail_dialog.py) | Scoped stock-movement projection and denied-state clearing. |
| [conftest.py](../tests/conftest.py) | Point runtime identity and document/backup settings at the per-test database and directories. |
| [test_accounting_services.py](../tests/test_accounting_services.py) | Add read-only journal validation and denied period creation assertions. |
| [test_settings_document_backup_services.py](../tests/test_settings_document_backup_services.py) | Configure an isolated active file and approved directory, test all denied grants and target mismatches, and exercise failed replacement with safety copy retained. |
| [test_idle_session_rbac.py](../tests/test_idle_session_rbac.py) | Add three deterministic polling, activity and stale-dialog tests. |
| [test_employee_documents_reports.py](../tests/test_employee_documents_reports.py) | Exercise Factory Manager denial and HR operations for category-only and employee-linked documents. |
| [test_sales_order_service.py](../tests/test_sales_order_service.py) | Exercise validated dispatch and rejected order/item/line/quantity/state/duplicate cases with stock and reservation assertions. |
| [test_rbac_ui_projections.py](../tests/test_rbac_ui_projections.py) | Check projected fields and permission order, then revoke an open purchase form's supplier access. |

The existing [customer backup URI test correction](../tests/test_customer_service.py) and both baseline audit files were preserved.

## Verification

- **Focused remediation** passed 21 tests in 36.26 seconds, exit 0. The run included all ten new tests across the six workstreams. The initial attempt was stopped after a Settings dialog exposed inconsistent test-only engine and path configuration. The isolation fixture corrected that mismatch.
- **Cross-module regression** passed 17 tests with 93 deselected in 28.96 seconds, exit 0. Coverage includes journal lifecycle and review refresh, backup/restore, settings UI, authentication and stale security dialogs, employee reports and edit, inventory posting/rollback, dispatch idempotency, invoice integration, purchase form, expense UI and dismantling approval.
- **Full regression** passed all 330 collected tests in 438.58 seconds (7 minutes 18 seconds), exit 0, in one invocation of `python -m pytest tests -v --tb=short`.
- Python compilation and `git diff --check` passed. AST comparison against the baseline found identical role and permission definitions. A fresh in-memory seed and reseed each matched all eight roles, 52 permissions and 161 grants, with no new user or foreign-key violations.
- Tests used fresh temporary runtime overrides and per-test SQLite databases. Production, the original acceptance database, and prior GUI retest databases, backups and evidence were never opened or modified during this work. The original acceptance database discrepancy remains documented and unresolved.

Denied operations in the new tests check preserved accounting period counts, active backup bytes and directories, user creation state, document rows and file contents, inventory balances and reservation/movement records, and purchase state. Security audit events can still follow existing business-transaction behavior.

## Next milestone

Close the remaining P2 security items and agree on linked-record visibility contracts before broader acceptance. Prioritize durable deny auditing, password and logout database scoping, and legacy role-grant reconciliation. Conduct a separately authorized reconciliation of the acceptance database discrepancy before using it for acceptance. Review accounting mappings and the three open review items in an approved isolated environment before retrying source events.

Backup authorization applies within the application and assumes Windows access controls on the configured directories. The restore workflow still requires exclusive operational access and application restart. Coverage here does not exercise every role and UI combination interactively, nor does it establish release readiness.
