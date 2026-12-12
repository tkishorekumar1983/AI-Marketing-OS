# AI Marketing OS — Rebuild Foundation

## Status
Fresh rebuild. The repository's `main` branch is the sole working branch. No deployment is configured or authorized by this foundation commit.

## Product
A multi-tenant marketing operations platform that coordinates 44 specialized AI agents across strategy, research, creative, advertising, social operations, CRM, voice/sales, and analytics. The platform supports multiple organizations with isolated users, integrations, campaigns, customer data, agent runs, and reporting.

## Core operating model
Every agent follows:
1. Request — accept a tenant-scoped user request or approved workflow trigger.
2. Plan — produce a structured plan and proposed actions.
3. Task — create auditable, tenant-scoped tasks.
4. Validate — check permissions, schemas, consent, budgets, limits, and policy.
5. Approve — obtain human approval for sensitive or external actions.
6. Execute — run only the approved payload through scoped integrations.
7. Verify — inspect the provider result and reconcile status.
8. Record — persist outputs, costs, evidence, and audit events.

## Technology baseline
- Web: Next.js App Router, React, TypeScript, Tailwind CSS.
- API/orchestration: Python FastAPI and LangGraph.
- Data/auth: Supabase PostgreSQL, Auth, Storage, RLS, and pgvector where justified.
- Background work: Redis-backed queue, workers, and scheduler.
- Hosting: Vercel for the web application; API and workers deployed separately.
- Source control: GitHub `main` branch.

Use npm initially to avoid repeating the previous pnpm lockfile/metadata failure. Pin dependency versions and commit the lockfile. Confirm current compatible versions at implementation time.

## Multi-tenant security
- Every tenant-owned record carries an organization/tenant identifier.
- Enforce tenant isolation in PostgreSQL RLS and in backend authorization.
- Derive tenant membership from verified identity and server-side membership records; never trust a client-supplied tenant ID as authorization.
- Keep service-role keys, provider secrets, and signing keys server-side only.
- Store integration credentials encrypted; never expose secrets to the browser.
- Apply least-privilege roles and integration scopes.

## Human approval and execution safety
Human approval is mandatory before:
- publishing or scheduling external content;
- activating, pausing, or materially changing ad campaigns or budgets;
- sending bulk or outbound email, WhatsApp, SMS, or voice communications;
- making customer commitments or changing CRM records in bulk;
- changing integrations, permissions, or tenant settings;
- deleting customer or business records.

An approval is bound to the exact action payload, tenant, connected account, channel/campaign, spend limit, and expiry. Any material payload change invalidates the approval. Execution must re-check approval, permission, consent/opt-out, budget, and emergency-stop status immediately before calling a provider. Log the request, approval, execution, result, and failure.

## Agent registry
All 44 agents are registered as planned capabilities. They start disabled; registration does not grant execution permissions. Each implementation must define versioned instructions, input/output schemas, model and fallback policy, tool scopes, tenant context, validation, rate/time limits, approval policy, evaluation metrics, retry policy, and escalation path.

## Delivery phases
1. Repository foundation and local build verification.
2. Supabase development project schema, tenant isolation, authentication, and RBAC.
3. Agent registry, task/run lifecycle, and orchestration framework.
4. Approval center, audit trail, policy enforcement, and emergency stop.
5. Integrations and controlled execution adapters.
6. Analytics, reporting, billing, operational hardening, and staged rollout.

## Environment boundaries
- Use the dedicated Supabase development project only during development.
- Do not connect this application to the production Supabase project.
- Do not configure production domains or deploy to production without explicit approval.
- Keep secrets in environment settings; commit only `.env.example` placeholders.
- Verify lint, typecheck, tests, and production build before calling any milestone complete.

## Initial acceptance criteria
- A clean checkout installs reproducibly with the committed lockfile.
- The web app builds without requiring production credentials.
- No secrets are present in source control.
- Agent registry contains exactly 44 unique IDs.
- All agents default to disabled.
- External execution is blocked unless a valid approval and scoped integration are present.
