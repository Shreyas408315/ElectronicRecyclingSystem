# RBAC API and caller inventory after P1 remediation

25 November 2026 · Working tree based on `6d54157a141fb419fcf490f281d0eb2a52e1f733`

Use this update with the preserved [application-wide API and caller inventory](rbac_api_inventory_20261125.md). The earlier line numbers refer to the baseline. This update supersedes its rows and UI notes for the paths below. The other service permissions and production call contracts carry forward from the baseline. See the [coverage update](rbac_p1_coverage_update_20261125.md) for verification and remaining work.

The source inventory now has **289 public functions in 32 service modules**, including **251 with mandatory keyword-only `actor_context`**. The other 38 are supplied-value, bootstrap, and security infrastructure functions identified in the baseline. The current static call scan resolved **424 production invocations** of mandatory-context public functions (279 UI, 144 service, and one application entry point). All forwarded the context explicitly or through the existing verified keyword forwarding. The previously inspected indirect customer, period, and employee-export dispatches are unchanged. Counts cover resolvable direct calls.

## Added public boundaries

| API | Required ActorContext | Effective permission and projection | Production caller |
| --- | --- | --- | --- |
| [get_purchase_supplier_details](../services/purchase_service.py#L44) | Keyword-only | `purchases.post` and `suppliers.view`. An active supplier's contact, phone, GSTIN, address, city, state and PIN only. | [Purchase form supplier preview](../ui/purchase_form_dialog.py#L397) |
| [get_expense_category_edit_fields](../services/expense_service.py#L76) | Keyword-only | `expenses.view` and `expenses.manage`. Name and description only. | [Expense category edit prefill](../ui/expense_page.py#L152) |
| [get_account_edit_fields](../services/account_service.py#L168) | Keyword-only | `accounting.view` and `accounting.configure`. Name and description only. | [Accounting account edit prefill](../ui/accounting_page.py#L690) |
| [list_dismantling_stock_movements](../services/dismantling_service.py#L1024) | Keyword-only | `dismantling.view` and `inventory.view`. Batch movement date, type, inventory display name, quantity and weight. | [Dismantling movement tab](../ui/dismantling_detail_dialog.py#L504) |
| [record_session_activity](../services/security_service.py#L203) | Keyword-only | Trusted, live session validation. Refreshes inactivity on explicit user input. No business database access or catalogue permission. | [Qt input event filter](../app.py#L23) |

## Strengthened existing boundaries

| API or workflow | Required actor and effective boundary | Production route |
| --- | --- | --- |
| [validate_journal](../services/journal_service.py#L177) | Mandatory actor and `accounting.view`. Existing fiscal period lookup only. Missing or closed periods return `period_error`. | Public service, no current direct production UI invocation. Provisioning remains separate from validation. |
| [Backup creation and restore](../services/backup_management_service.py#L107) | Mandatory actor. `backups.create` or `backups.restore` is checked before filesystem access. Business session and any target argument must match the configured active database. A supplied restore engine must be the runtime engine. | Settings Backup tab. Existing confirmation and safety-copy workflow retained. |
| [Backup list and verify](../services/backup_management_service.py#L197) | Mandatory actor and `backups.view`. Directory and resolved backup file are confined to the configured directory. Active database is excluded from selectable backup files. | Settings Backup tab list and verify actions. |
| [Document upload, metadata edit and archive](../services/document_service.py#L120) | Mandatory actor and `documents.manage`, plus existing entity/category management grants. `employees.private.view` also applies to employee-linked and private-category documents. Existing private classification cannot be removed by a category edit. | Settings and Employee document actions, with service checks also applied to direct callers. |
| [record_sales_dispatch_movement](../services/inventory_service.py#L370) | Mandatory actor and `inventory.dispatch`. Requires the expected sales order and fulfilment line IDs in addition to the fulfilment reference and inventory item. Validates exact quantity, active order state and line reservation before writing. | [Sales fulfilment workflow](../services/sales_order_service.py#L784) stages the line and stock posting within the same savepoint. Parent permission remains `sales.dispatch`. |
| [Session status and lock](../app.py#L27) | Local lifecycle checks validate inactivity without updating it. Expiry hides the window, rejects descendant dialogs and removes cached pages. Protected API operations still reject expired actors. | Application's 30-second timer and main window page cleanup. |

### Private helper changes

- [Read-only accounting period lookup](../services/accounting_common.py#L77) is separate from the provisioning helper for already-authorized journal writes. The public explicit provisioning API continues to require `accounting.periods.manage`.
- [Backup path and engine helpers](../services/backup_management_service.py#L107) validate trusted runtime configuration and normalized targets before calling read-only verification and stage preparation. Restore completes staged integrity checks and history before the active file is replaced.
- [Employee-document privacy predicate](../services/document_service.py#L142) keeps the employee relation and the private category rule consistent across list/content and manage paths.
- [Session clock and trusted context validator](../services/security_service.py#L188) no longer record activity on validation. Tests can control the clock without wall-time sleeps.

### UI action verification

The four targeted handlers contain no direct business-table queries. Purchase preview and save denial clear supplier state. Accounting and expense prefill recheck grants before the prompt and require the appropriate permissions again when saving. An unauthorized movement refresh clears the movement rows. Loss of dismantling view also clears and closes the detail dialog. The rest of the [UI binding inventory](rbac_api_inventory_20261125.md#ui-action-and-callback-index) remains the baseline. Related-record disclosures outside these four paths, role-to-control parity in other screens, and historical export-file handling remain separate policy items.
