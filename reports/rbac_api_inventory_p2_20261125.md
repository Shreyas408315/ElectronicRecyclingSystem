# RBAC API and caller inventory after P2 remediation

25 November 2026 · Working tree based on `6d54157a141fb419fcf490f281d0eb2a52e1f733`

This is the delta to the preserved [application-wide API inventory](rbac_api_inventory_20261125.md) and [P1 inventory](rbac_api_inventory_p1_20261125.md). Those files contain the full module and UI index. The source inventory now contains **294 public functions across 32 service modules**. **257** require keyword-only `actor_context`, including the five additions below and the strengthened logout signature. Lower-level permission checks take a required actor argument and reject `None` at runtime for protected operations.

## New public service boundaries

| API | Effective grant and response | Production route |
| --- | --- | --- |
| [`list_supplier_purchase_history`](../services/purchase_service.py#L59) | `purchases.view`. Purchase ID, code, date, quantity/category summary, total, historical paid/balance/status fields. | [Supplier detail purchase tab](../ui/supplier_detail_dialog.py#L78) |
| [`list_payment_party_choices`](../services/payment_common.py#L36) | `receipts.view` or `supplier_payments.view` on the selected side. Party ID, code and display name. | [Draft dialog](../ui/payments_page.py#L186) and [register filter](../ui/payments_page.py#L855) |
| [`list_payment_account_labels`](../services/payment_common.py#L49) | The selected side's transaction view and manage grants. Active account display names. | [Payment and receipt draft dialog](../ui/payments_page.py#L189) |
| [`get_payment_allocation_labels`](../services/payment_common.py#L62) | `receipts.view` or `supplier_payments.view` on the selected side. Allocation IDs with invoice or purchase display codes for the supplied transaction. | [Payment and receipt detail](../ui/payments_page.py#L448) and [individual receipt/voucher PDFs](../services/payment_report_service.py#L63) |
| [`get_sales_invoice_register_metrics`](../services/sales_invoice_service.py#L862) | `invoices.view`. Counts by status and the aggregate invoiced amount. | [Invoice register](../ui/sales_invoice_page.py#L640) and [receipt-inclusive metrics](../services/sales_invoice_service.py#L889) |

Each new callable has a mandatory keyword-only actor and checks its boundary before accessing the protected tables. The linked selection contract and companion UI gates are in the [field-contract report](rbac_p2_linked_record_contracts_20261125.md).

## Changed existing boundaries

| API or family | Effective boundary and callers |
| --- | --- |
| [`change_password`](../services/security_service.py#L529) | Mandatory trusted actor. Self-service verifies that user's current password. Cross-user changes require `users.manage` before target lookup and verify the acting user's current password. Revocation matches database identity and target user ID. Security password dialogs continue to forward the actor. |
| [`logout`](../services/security_service.py#L418) | Mandatory keyword-only actor. Audit through a supplied session requires matching database identity. The [main window](../ui/main_window.py#L290) forwards its current actor. |
| [`require_permission` and `actor_has_permission`](../services/security_service.py#L474) | Both validate the trusted context, database and active account before grant lookup. The former records a real grant denial and takes optional non-secret target metadata. The latter returns a silent boolean. UI probes in navigation, Dashboard, Supplier, Customer, Purchase, Dismantling, Inventory, Expense, Payments, Invoice and Settings use the silent path where they determine visibility. |
| [`get_sales_invoice_summary`](../services/sales_invoice_service.py#L810) | Requires `invoices.view`. The explicit-session path checks `receipts.view` before reading an invoice identifier or hydrating the protected invoice. The attached-session path returns invoice-only detail without receipt data. Invoice and customer detail keep the payment section optional. |
| [`get_sales_invoice_metrics`](../services/sales_invoice_service.py#L884) | Requires `invoices.view` and `receipts.view`. Returns register totals plus receipt-derived information. Invoice register uses the view-only metrics API and loads payment fields separately. |
| [Receipt/payment lookup and list](../services/customer_receipt_service.py#L482), [supplier side](../services/supplier_payment_service.py#L330) | Corresponding transaction view before querying. Eager-loaded party fields are limited to ID, name and code. Business-calculation APIs still load their ledger inputs under the relevant transaction grant. |
| [Individual receipt PDF and supplier voucher](../services/payment_report_service.py#L180) | Corresponding transaction view plus `settings.view` for factory branding. Both checks precede transaction lookup. Drafts cannot be exported. Party and linked allocation information is read for display codes and names. |
| [Document get, content, edit, archive and list](../services/document_service.py) | View/content require `documents.view`. Edit/archive require `documents.manage`. Entity and category grants apply, together with `employees.private.view` for employee-linked or private-category content. Lookups share an unavailable response and check scope before hydration. Lists, search and filtered employee document lookups apply classification predicates to the SQL query. Settings and Employee workflows keep mandatory actor forwarding. |

### Helper and caller checks

- The document scope helper first selects only entity type and category. It repeats those predicates during full-row hydration. Destination-category grants are checked before hydration when editing. The list helper reads grants after the base `documents.view` authorization and never hands disallowed rows to the UI.
- The security event sink gets the bind from the queued event's business session. It writes only `UserAuditEvent` rows in a separate transaction. Runtime user and grant validation remain separate from event storage.
- The AST caller audit resolved **426 direct production calls** to mandatory-context public APIs, with 278 in `ui`, 147 in `services`, and one in `app.py`. No missing forwarding was found in this scope. Six invocations expanded keyword arguments. Five also passed an explicit actor, and the Accounting draft journal payload receives the actor immediately before the call. Conditional Supplier, Customer, and accounting-period actions and employee report/export dispatch were reviewed separately. Static totals exclude indirect or dynamically selected calls.
- Report, PDF, Excel, backup and restore, inventory and stock dispatch, accounting, and employee API boundaries outside these changes carry forward from the [baseline coverage audit](rbac_coverage_audit_20261125.md) and [P1 inventory](rbac_api_inventory_p1_20261125.md). The invoice UI now gates PDF and register export by their existing grants and workflow requirements. Prior exported files remain an operational file-access concern.
