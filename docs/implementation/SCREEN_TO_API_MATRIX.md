# Screen-to-API matrix

All routes use `/api/v1`, authenticated server-side tenant scope, structured errors (`code`, `message`, `request_id`, `details`) and UTC ISO timestamps. This matrix is the concise implementation index; behavioral detail is in `FRONTEND_AUDIT.md` and `codex-guide/05-API-CONTRACTS.md`.

| Screen | Reads | Writes/actions | Primary roles |
|---|---|---|---|
| Home | `/summary`, `/health`, `/notifications` | notification read state | all authenticated; health details admin-only |
| Leads | `/leads`, `/leads/{id}`, `/leads/{id}/activity` | `POST /leads`, `PATCH /leads/{id}`, `/leads/{id}/assign` | advisor, sales manager, admin |
| WhatsApp Inbox | `/conversations`, `/{id}/messages` | `/{id}/messages`, `/{id}/claim`, `/{id}/release`, `/{id}/close` | assigned advisor, manager |
| Site Visits | `/visits`, `/visits/availability` | `POST /visits`, `/{id}/confirm|reschedule|cancel|complete` | advisor, manager |
| Properties | `/projects`, `/projects/{id}`, catalog versions, `/{id}/media` | `POST /projects`, `PATCH /projects/{id}` (draft fields only) | data manager, approver, admin |
| Documents | `/documents`, `/{id}`, `/{id}/versions`, `/{id}/extraction` | `/upload-init`, upload completion | data manager, approver |
| Document Review | document/version/extraction reads | `/{id}/review`, `/{id}/publish`, `/{id}/rollback` | data manager review; approver publish/rollback |
| Media Library | media metadata and signed preview | signed upload completion, metadata update, archive | data manager; approver for publication |
| WhatsApp Assistant | `/assistant/config` | config draft, preview, publish; `/assistant/simulator/*` dev-only | admin/publisher; simulator explicitly gated |
| Follow-ups | `/followups/rules`, history/blocked reasons | create/update/enable/disable | manager/admin |
| Reports | `/reports/leads`, `/reports/conversions`, `/reports/usage` | authorized export | manager/admin |
| Team & Settings | `/me`, `/team`, `/integrations`, developer config | invites, team patch/role grants, integration lifecycle, settings | developer admin; own `/me` for all |

Cross-cutting webhook and connector routes are not dashboard screens: `/webhooks/whatsapp`, `/webhooks/website-lead`, and provider-specific Google/Meta routes. They require provider signatures or dedicated ingest authentication, not dashboard cookies.

