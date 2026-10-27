# M5 Dashboard integration report

## Outcome

The exported dashboard now hydrates from the real backend instead of fixtures. `dist/service.js:hydrate()` calls authenticated identity, team, project/catalog, document, conversation/message, appointment, media and follow-up endpoints and maps those records onto the existing UI shape unless `?demo=1` is explicitly selected for offline design preview (ADR-002). Connected mode clears every fixture collection before hydration. All API calls go through the shared `api()` helper, which redirects to `/login.html` on `401` and surfaces server errors instead of inventing success.

A minimal session-based login (`dist/login.html`, `app/auth.py`, `app/main.py`) was added so dashboard access requires authentication before any screen loads, replacing the implicit "always signed in" demo shell.

Conversation claim/release/reply controls use optimistic versions and the server outbox. Document/media uploads, new appointments, appointment status changes, and follow-up scheduling call their persisted APIs. Connected-mode controls that still lack a server workflow are explicitly rejected with “no data was changed”; they never mutate localStorage or report success. Reports use counts computed from hydrated backend collections, while provider connection cards remain explicitly labelled as setup guidance until credentials exist.

## Verification

```text
.venv/bin/pytest -q
55 passed, 1 upstream Starlette TestClient deprecation warning
```

- `tests/test_auth_rbac.py` covers the new login flow (reject bad credentials, issue session, enforce it on protected routes).
- Existing M1–M4 API/RBAC/document tests continue to pass unchanged, confirming the dashboard wiring did not alter server authorization behavior.
- `tests/test_dashboard_browser.py` launches isolated headless Chrome, verifies unauthenticated redirect/login, connected rendering and a clean browser console.
- `tests/test_dashboard_api.py` proves the dashboard collection contracts are authenticated and expose persisted IDs.
- Static/runtime checks confirm connected mode does not fall back to fixture collections or browser persistence.

## Limitations

- Visual design, layout and all 12 screens are unchanged, per the frontend-preservation rule.
- Team member assigned-lead counts remain zero until assignment aggregation is modeled; the value is not fabricated.
- Chrome DevTools MCP was unavailable; the checked-in Selenium/headless-Chrome test supplies the browser E2E gate instead.

## Next milestone

M6: external lead sources (Meta Lead Ads, Google Sheets/Forms, signed website events) with consent-aware dedupe — already implemented per `M6-REPORT.md`.
