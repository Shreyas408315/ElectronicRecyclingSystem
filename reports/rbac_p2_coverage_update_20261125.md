# P2 RBAC coverage update

25 November 2026 · Working tree based on `6d54157a141fb419fcf490f281d0eb2a52e1f733`

P2 builds on the [application-wide coverage audit](rbac_coverage_audit_20261125.md), [baseline inventory](rbac_api_inventory_20261125.md), [P1 coverage](rbac_p1_coverage_update_20261125.md) and [P1 inventory](rbac_api_inventory_p1_20261125.md). The source definitions and a fresh database still match **eight built-in roles, 52 permissions, and 161 grants**.

## Workstreams

| Workstream | Implementation and evidence |
| --- | --- |
| Password change and session scoping | Cross-user password change checks `users.manage` before target lookup and verifies the acting user's credentials. Unauthorized existing and missing targets return the same response. Self-service still verifies the user's current password with Argon2id. Invalidation is scoped by database identity and user ID. A foreign logout database is rejected before writing or revoking. Tests inspect SQL ordering and use two databases with the same numeric user ID. Existing authentication and session tests cover authorized changes, expiry, revoked and fabricated actor rejection. |
| Denial audit | A trusted grant denial persists independently at the end of the business transaction. UI access probes are silent, and failed authentication is independently recorded without account or credential details. Tests compare separate business and audit reads, verify that rollback undoes a flushed business change, inspect event attribution and time, and exercise audit-write failure without authorization. |
| Seed reconciliation | The matrix and seed mutation rules are unchanged. Diagnostics log remaining catalogue drift. Tests compare definitions with `6d54157`, seed a fresh schema twice, and check missing entries, surplus/retired entries, metadata and preservation of accounts, assignments and audit events against a synthetic legacy-shaped database. A decision on authoritative reconciliation remains open. |
| Lookup ordering | Invoice summary checks the additional receipt grant before invoice lookup. Invoice register-only metrics require invoice view. Managed document lookups use a minimal scope read, and lists apply classification filters in SQL. The tests capture issued SQL and verify that disallowed document rows stay out of the identity map, that equivalent unavailable responses conceal target details, and that authorized workflows still work. |
| UI parity and linked fields | Supplier actions and Purchase New use effective grants. Supplier and Customer primary details load independently of auxiliary panels. Payment account labels use the side-specific draft grants. Payment transaction labels and invoice register totals use limited projections. Visibility tests cover eight roles, a separate invoice-only combination, denied states and stale Supplier and Payments dialogs. The broader regression covers existing Employee, Settings, backup/restore, and Accounting workflows. |

The [API/caller inventory](rbac_api_inventory_p2_20261125.md) records the protected entry points and production routes. The [security policies](rbac_p2_security_policies_20261125.md) record independent events and legacy-seed behavior. The [linked-record contracts](rbac_p2_linked_record_contracts_20261125.md) record the field and action permissions.

## Files changed in P2

| Files | Changes |
| --- | --- |
| `services/security_service.py` | Password authorization order, database-scoped invalidation and logout, independent audit, silent access probes, seed drift diagnostics. |
| `services/document_service.py`, `services/sales_invoice_service.py` | Scope document reads and mutations before row materialization, filter document lists in SQL, move receipt checks ahead of invoice reads, and add invoice-only register metrics. |
| `services/purchase_service.py`, `services/payment_common.py`, `services/customer_receipt_service.py`, `services/supplier_payment_service.py`, `services/payment_report_service.py` | Project purchase-history and payment-linked display fields, limit the party fields hydrated by payment/receipt reads, and check voucher branding permission before looking up the transaction. |
| `ui/supplier_page.py`, `ui/supplier_detail_dialog.py`, `ui/supplier_form_dialog.py`, `ui/purchase_page.py` | Supplier action gates, independent profile and finance panels, stale state handling, and Purchase New gating. |
| `ui/payments_page.py`, `ui/sales_invoice_page.py`, `ui/customer_page.py`, `ui/customer_detail_dialog.py` | Separate optional related sections, apply service and workflow gates, and clear data on denied refresh or action. |
| `ui/main_window.py`, `ui/dashboard_page.py`, `ui/settings_page.py`, `ui/dismantling_detail_dialog.py`, `ui/dismantling_form_dialog.py`, `ui/dismantling_page.py`, `ui/expense_page.py`, `ui/inventory_dialogs.py`, `ui/inventory_page.py` | Check visibility silently, reevaluate protected sections, avoid constructing denied authenticated pages, and pass an explicit actor to logout. |
| `tests/test_security_p2_boundaries.py`, `tests/test_p2_visibility_contracts.py` | Add focused authentication, isolation, audit, seed, SQL-ordering and role/UI tests. |
| `tests/test_authentication_flow.py`, `tests/test_customer_ui.py`, `tests/test_employee_documents_reports.py`, `tests/test_sales_rbac.py`, `tests/test_supplier_ui.py` | Update expectations for trusted logout, inaccessible navigation/records, and the new mandatory-context invoice API. |
| `tests/test_create_purchase_rbac.py`, `tests/test_create_supplier_rbac.py`, `tests/test_customer_rbac.py`, `tests/test_deactivate_supplier_rbac.py`, `tests/test_dismantling_read_rbac.py`, `tests/test_dismantling_service.py`, `tests/test_dismantling_write_rbac.py`, `tests/test_generate_supplier_code_rbac.py`, `tests/test_inventory_rbac.py` | Check durable denial records after the outer business transaction ends. |
| `tests/test_purchase_by_code_rbac.py`, `tests/test_purchase_list_rbac.py`, `tests/test_purchase_metrics_rbac.py`, `tests/test_purchase_read_rbac.py`, `tests/test_purchase_recent_rbac.py`, `tests/test_purchase_supplier_ledger_rbac.py`, `tests/test_reactivate_supplier_rbac.py`, `tests/test_security_service.py`, `tests/test_supplier_get_by_id_rbac.py`, `tests/test_update_supplier_rbac.py` | Check durable denial records after the outer business transaction ends. Supplier cross-session coverage uses isolated file-backed SQLite. |
| `reports/rbac_p2_coverage_update_20261125.md`, `reports/rbac_api_inventory_p2_20261125.md`, `reports/rbac_p2_security_policies_20261125.md`, `reports/rbac_p2_linked_record_contracts_20261125.md` | P2 findings, control contracts and verification. |

The working tree already contained the P1 changes and the [Windows SQLite backup URI test correction](../tests/test_customer_service.py). They were carried forward. The four earlier audit files were left intact.

## Verification

| Check | Result |
| --- | --- |
| Focused workstream regression | **25 passed in 89.45 seconds, exit 0.** Includes Security boundaries, the affected UI, query ordering, field minimization and the Sales mandatory-context API assertion. |
| Cross-module regression | **98 passed in 297.11 seconds, exit 0.** Includes Security, Authentication, Supplier, Purchase, Payments and Receipts, Sales Invoices, Accounting, Employees, Documents, Settings, Backups and Restore, Customer and Expense UI. |
| Full regression | **347 passed in 661.60 seconds, exit 0.** One invocation of `.\.venv\Scripts\python.exe -m pytest --tb=short tests -v` executed all collected tests. |
| Static and catalogue checks | Python compilation, `git diff --check`, report-link and whitespace validation, and the mandatory-context caller audit each exited 0. The scan found 426 direct calls, all forwarding the actor. The role and permission definitions matched the baseline. Two fresh-schema seeds produced exactly eight roles, 52 permissions and 161 grants with zero users or foreign-key violations. An independent synthetic legacy check exited 0 after two seed runs and verified account, assignment, audit, drift, and foreign-key invariants. |

The earlier full run exited 1 with 345 passed and one failed in 576.17 seconds. It found a Sales API-count assertion that still expected 40 entries after the new invoice-only metrics API raised the count to 41. The corrected assertion passed in the final focused run.

Each pytest invocation used a fresh temporary root and an isolated runtime override. Tests used the repository's per-test database fixtures, synthetic legacy data and local offscreen Qt. Production, the original acceptance database and prior retest databases, backups and evidence were left untouched. The three open accounting review events were left untouched.

## Remaining limitations and acceptance blockers

1. **Acceptance database discrepancy.** The earlier record reported zero accounts. A later read reported 43 and a different hash. Leave this unresolved until an independently authorized investigation establishes which file and history belong to acceptance.
2. **Legacy seed policy.** Decide whether built-in roles are authoritative and how any retired/custom permission codes, extra grants and role-name collisions should migrate. Review the effects on an approved isolated copy before any deployed database work.
3. **Accounting review.** Review mapping and source-event handling for the three open accounting items under separate authorization before any retry.
4. **Audit operational limits.** A process crash before the outer transaction ends can lose queued events. Sink errors are logged and preserve the denial. The desktop app does not have a durable retry queue.
5. **Acceptance UI coverage.** Automated tests cover the documented role combinations and selected stale UI paths. Interactive acceptance should exercise complete operator workflows, including refresh when a grant changes, treatment of legacy attachments and already-exported files, and privacy-preserving backup handling under Windows file permissions.
