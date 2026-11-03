# Architecture docs — start here

The `docs/runbooks/` folder tells you how to **operate** this system (deploy, onboard a client, back it up, respond to incidents). This folder tells you how the code **actually works**, for anyone maintaining or extending it. For a status summary — what's verified, what's been fixed, what's still an open decision — see [`../PRODUCTION_READINESS.md`](../PRODUCTION_READINESS.md).

## Read in this order

1. **`OVERVIEW.md`** — what the system does in two paragraphs, which files/tables matter most, and the security decisions that would matter most if you were reviewing this for risk.
2. **`MESSAGE_PIPELINE.md`** — the single most important flow in the codebase: how one WhatsApp message becomes a reply. Everything else (documents, sales, alerts) feeds into or reads from this.
3. **`DATA_MODEL.md`** — every table, grouped by what it's for, in plain English.
4. **`MODULE_GUIDE.md`** — a tour of `app/*.py`, one section per file, in the order you'd actually want to read them.
5. **`docs/implementation/DECISIONS.md`** — the existing ADR log (why it was built this way); not duplicated here.
6. **`OPEN_QUESTIONS.md`** — known rough edges worth a second look before you build on top of them.

## If you only have 10 minutes

Read `OVERVIEW.md` in full, then skim `MODULE_GUIDE.md`'s section headers so you know which file to open when a task comes up. Don't try to read all of `app/*.py` up front.

## If you're about to change code

1. `app/auth.py` + `app/config.py` — smallest files, and almost everything else depends on them.
2. `app/models.py` — read it top to bottom once; it's the vocabulary for everything else.
3. `app/conversation.py` — the core business logic, and the file most likely to need changes if "what the bot says" ever changes.
4. Then whichever router matches your task — `documents.py` for catalog/upload work, `sales.py` for advisor-facing features, `connectors.py` for new lead sources, `inbox.py` for ownership/handoff behavior, `oauth.py` for login.
5. Treat `tests/` as documentation — test names are full sentences (e.g. `test_stale_price_in_user_text_never_overrides_catalog`) that describe exactly the invariant each validator enforces. Reading test names alone gives you most of the spec.
6. Use the interactive dependency graph (`graphify-out/graph.html`, outside this repo, generated from an earlier snapshot of the code) when you're not sure what else touches a function you're about to change — click the node, look at its neighbors, but verify against current source since it predates the OAuth login work.
