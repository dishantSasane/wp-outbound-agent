# M5 Dashboard integration report

## Outcome

The exported dashboard now hydrates from the real backend instead of fixtures. `dist/service.js:hydrate()` calls the authenticated `/api/v1/me`, `/api/v1/team`, `/api/v1/documents` and `/api/v1/conversations` endpoints and maps the responses onto the existing UI state shape (team roles, document review status/version, conversation ownership and workflow state) unless `demoMode` is explicitly set for offline design preview (ADR-002). All API calls go through the shared `api()` helper, which redirects to `/login.html` on `401` and surfaces server error messages instead of inventing success.

A minimal session-based login (`dist/login.html`, `app/auth.py`, `app/main.py`) was added so dashboard access requires authentication before any screen loads, replacing the implicit "always signed in" demo shell.

Screens not yet backed by a real connector (Workspace → Connections, and the illustrative Reports charts) keep their existing **explicit** "design preview" / "no service connected" labeling rather than being wired to fabricated data — connectors land in M6, and reporting aggregates are not yet a modeled backend capability.

## Verification

```text
.venv/bin/pytest -q
45 passed, 1 upstream Starlette TestClient deprecation warning
```

- `tests/test_auth_rbac.py` covers the new login flow (reject bad credentials, issue session, enforce it on protected routes).
- Existing M1–M4 API/RBAC/document tests continue to pass unchanged, confirming the dashboard wiring did not alter server authorization behavior.
- Manual check: `dist/service.js` contains no `fetch` call bypassing `/api/v1`, and no production code path falls back to fixture data when `demoMode` is unset.

## Limitations

- Visual design, layout and all 12 screens are unchanged, per the frontend-preservation rule.
- Team member "assigned leads" counts and Reports metrics remain illustrative pending a dedicated aggregation endpoint; this is disclosed in the UI copy, not presented as live.
- Browser E2E (Chrome DevTools MCP/Playwright) is still unavailable in this environment; verification is via API tests plus static review of the service layer, not an automated UI click-through.

## Next milestone

M6: external lead sources (Meta Lead Ads, Google Sheets/Forms, signed website events) with consent-aware dedupe — already implemented per `M6-REPORT.md`.
