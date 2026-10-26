# Role access matrix

Roles are per-developer (tenant-scoped) rows in the `roles` table, enforced server-side by `app/auth.py:require_roles`. The browser never decides authorization (ADR-006).

| Capability | DEVELOPER_ADMIN | AUTHORIZED_APPROVER | DATA_MANAGER | SALES_MANAGER | SALES_ADVISOR |
|---|---|---|---|---|---|
| View own profile (`/me`) | ✓ | ✓ | ✓ | ✓ | ✓ |
| Readiness/health check | ✓ | – | – | – | – |
| List/manage team (`/team`) | ✓ | – | – | – | – |
| Upload/stage documents | ✓ | ✓ | ✓ | – | – |
| Correct staged fields | ✓ | ✓ | ✓ | – | – |
| Approve/publish a document version | ✓ | ✓ | – | – | – |
| Roll back a publication | ✓ | ✓ | – | – | – |
| Retrieve approved media/chunks | ✓ | ✓ | ✓ | ✓ | ✓ |
| View conversations/inbox | ✓ | – | – | ✓ | ✓ |
| Take ownership of a conversation | ✓ | – | – | ✓ | ✓ |
| Send advisor reply | ✓ | – | – | ✓ | ✓ |
| Create/confirm site visit | ✓ | – | – | ✓ | ✓ |
| Schedule follow-up | ✓ | – | – | ✓ | ✓ |

Source of truth: `app/documents.py:MANAGERS`/`APPROVERS` and `app/sales.py:SALES_ROLES`. Update this table in the same change that edits those tuples — it is documentation, not an enforcement mechanism.

## Seeded fixture users (local/test only)

| User | Role | Notes |
|---|---|---|
| `admin@aster-living.test` | `DEVELOPER_ADMIN` | Bearer = `APP_DEVELOPMENT_AUTH_TOKEN` |
| `advisor@aster-living.test` | `SALES_ADVISOR` | Bearer = `APP_DEVELOPMENT_ADVISOR_TOKEN` |

Production has no fixture users; `app/config.py` refuses to start with development tokens set when `APP_ENVIRONMENT=production`.
