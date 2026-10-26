# Client onboarding

Each real-estate developer is a separate tenant with its own deployment (`DEPLOYMENT.md`). This is the checklist for bringing one online.

1. Complete `DEPLOYMENT.md` provisioning for this developer: database, storage, secrets, `APP_TENANT_SLUG`.
2. Create the developer's first `DEVELOPER_ADMIN` user; hand them their bearer token out-of-band (not email/chat in plaintext).
3. Admin logs in (`/login.html`), reviews `ROLE_ACCESS_MATRIX.md`, and invites their team via the dashboard Workspace → Your team screen, assigning `SALES_MANAGER`/`SALES_ADVISOR`/`AUTHORIZED_APPROVER`/`DATA_MANAGER` as appropriate.
4. A `DATA_MANAGER` or admin uploads property documents (brochure/price list) via Documents; an `AUTHORIZED_APPROVER` reviews staged fields and publishes (`DOCUMENT_APPROVAL.md`).
5. Confirm the demo acceptance script step 3 (simulator query returns the newly published catalog) before connecting any real customer-facing channel.
6. Connect lead sources only once credentials exist (`PROVIDER_SETUP.md`); until then, Workspace → Connections correctly shows them as not connected — this is not a defect.
7. Set business settings (hours, notification email, retention) on Workspace → Business settings.
8. Confirm the developer understands the owner/client responsibility split (`11-OPERATIONS-AND-SECURITY.md`): the owner runs infrastructure and fixes bugs; the client owns catalog accuracy, lead handling and operating policy.

## Offboarding

- Revoke all user tokens for the tenant (set `status` to inactive; `app/auth.py:current_user` rejects non-`ACTIVE` users).
- Export or delete data per the client contract and `11-OPERATIONS-AND-SECURITY.md` data-minimization defaults before decommissioning the dedicated database/storage.
