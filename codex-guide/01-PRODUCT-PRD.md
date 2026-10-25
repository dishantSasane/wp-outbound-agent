# Phase 1 product requirements (locked)

## Purpose and persona
Build a reusable real-estate WhatsApp lead qualification and site visit automation product for developer admins, property/data managers, approvers, sales managers and sales advisors, many of whom are not technical. Client employees operate business data and leads; platform owner maintains software and infrastructure.

## Included
1. Official Meta WhatsApp Cloud API inbound/outbound with consent-aware messaging and supported templates.
2. Transport-independent conversation orchestrator, deterministic button/list/script state machine; narrowly scoped AI for free-text understanding and approved-document questions.
3. Property recommendations based on validated structured catalog: developer projects, BHK, location, price/budget, floor plans, possession, amenities, availability.
4. Durable asynchronous message processing and per-conversation ordering; at least 200 active simultaneous conversations tested via simulator.
5. Application-enforced restrictions on pricing, discounts, unsupported promises, prompts injections and irrelevant questions; outgoing message validator; fail-closed escalation.
6. Lead-source connectors: inbound WhatsApp, Google Forms/Sheets, website form webhook, Meta Lead Ads. Normalize, deduplicate, record consent provenance, and initiate outbound WhatsApp only when permitted.
7. Developer dashboard already approved: Home, Leads, WhatsApp Inbox, Site Visits, Properties, Documents, Document Review, Media Library, WhatsApp Assistant, Follow-ups, Reports, Team/Integrations/Settings.
8. AI-assisted uploads of PDFs, DOCX, XLSX, CSV and supported images; human review and publication of extracted records; versioning, conflict checks, rollback; media (images/video) stored in private object storage, served through authorized links or media APIs.
9. RAG restricted to approved developer/project sources, not authoritative pricing or contract claims. Use PostgreSQL + pgvector when embeddings needed.
10. Human takeover in inbox, atomic ownership changes, advisor routing and manual return to assistant.
11. Site visits: appointment requests, manual confirmation fallback; optional Google/Outlook calendar synchronization when connected; conflict checking and reminders using permitted WhatsApp templates.
12. Email alerts for system failures, per-developer usage/token metering, spam/rate limits, team roles, scoped access, monitoring and configurable retention.
13. Multi-client repeatability from one codebase, separate deployed backend/DB/storage per developer.

## Excluded (non-negotiable)
- External CRM integrations, payment gateways, booking payments, financial transactions, calling/voice agent (Phase 2), unapproved commercial negotiations or pricing, autonomous legal/contract commitments, broad general-purpose chatbot Q&A.

## Business process limits
Qualify leads → recommend approved properties → schedule site visits or hand off to sales. Human sales team handles negotiation, property sale, payments and contractual decisions outside this platform.

## Lead sources and consent
A form submission by itself is **not** universal permission to initiate WhatsApp messaging. Capture business-specific and channel-specific opt-in evidence, timestamp, notice text/version, origin and opt-out status. Respect WhatsApp rules on templates, business-initiated messages and service windows. The user must be able to opt out.

## Role expectations
- Platform admin: support/operator maintenance, access logged and client-authorized; avoid unrestricted access to personal data.
- Developer admin: company configuration, team and integrations.
- Data manager: upload and edit *draft* content.
- Authorized approver: approve/publish/rollback data.
- Sales manager: lead routing/oversight.
- Sales advisor: assigned lead communications and site visits.
Roles may be combined by an authorized administrator.

## Experience standard
Retain current Breakpoint palette/design: midnight #04070d, ice blue #a6daff, slate #8595ab adapted to light work surfaces. Clear business-language labels, no exposed embeddings or model jargon, loading/empty/error states and accessible input validation.
