# Paste the following message into Codex

You are the principal engineer responsible for delivering Phase 1 of the **AI-Powered Real Estate Lead Qualification & Site Visit Automation Platform**. The repository contains the exported, user-approved **Breakpoint Property Desk** dashboard, a buildless ES-module HTML/CSS/JavaScript frontend. **Do not redesign it or migrate it to React/Next.js.** Existing frontend source is the UI contract.

Read **ALL Markdown specifications in `codex-guide/` in filename order**, starting with `00-START-HERE.md`, plus the exported dashboard's own `README.md` and `CODEX-HANDOFF.md`. Treat `01-PRODUCT-PRD.md` as the locked product scope; where detailed instructions conflict, document the inconsistency and choose the safest, smallest interpretation rather than silently changing scope.

FIRST ACTION: complete M0, independently verify every exported file and every UI action, run the current frontend, identify localStorage/mock/demo behaviors, create `docs/implementation/FRONTEND_AUDIT.md`, an actionable screen-to-API map and architectural decision log. Continue implementation through milestones M1–M8 as far as tools, time and credentials permit; do not stop at a plan. Work milestone-by-milestone, maintain tests, and provide evidence for each completion gate. Prioritize a local functioning end-to-end demo before real provider credentials are available.

Technology baseline: FastAPI, PostgreSQL, versioned migrations, private media/object storage abstraction, durable queue and workers, controlled workflow-first AI, approved-document RAG via pgvector, and a simulator invoking the **same** backend pipeline. Separate backend/database/storage/secrets per developer, one shared versioned codebase. Redis is not mandatory. Preserve approved design and existing front-end behaviors; create a typed API/service adapter and replace demo business persistence through real authenticated APIs.

Hard constraints: never autonomously approve/negotiate discounts or prices, publish extracted data without authorized review, invent availability or media, answer broad off-topic questions, bypass consent, or allow assistant replies during human takeover. All messages must pass server-side policy and delivery controls. Make approval, consent, RBAC, idempotency and retention enforceable in code. Build adversarial tests and a 200+ active-conversation simulator load suite. Explain that simulator load does not verify actual Meta/LLM throughput.

No external CRM integration, no payment gateway/payment collection, no AI calling agent, no sales-transaction workflow. No future-phase scope creep.

For each milestone: (a) edit code, (b) run tests, (c) record results and blockers in `docs/implementation/Mx-REPORT.md`, (d) keep README/setup commands current. Never mark provider integrations verified without sandbox/live evidence; use stubs only when explicitly labeled as test/demo. Never commit secrets. If external credentials are missing, implement provider adapters with fixture-driven tests and list manual sandbox validation steps.

Start by reporting the M0 audit findings and proceed directly with M1 foundation implementation. Do not ask me to re-explain requirements already present in these files.
