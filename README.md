# AI Marketing OS

A multi-tenant AI marketing operations platform built around 44 specialized agents, governed workflows, and human-approved execution.

## Rebuild status
- Working branch: `main`
- Stage: web application foundation
- Agent registry: 44 agents registered, all disabled by default
- Deployment: not configured or authorized

## Project structure
- `apps/web` — Next.js dashboard foundation
- `config/agent-registry.json` — 44-agent registry
- `docs/REBUILD_FOUNDATION.md` — architecture, governance, and delivery plan

## Safety
The platform must enforce tenant isolation, least-privilege integration scopes, audit logging, consent/opt-out checks, budget limits, and human approval before sensitive external actions. Never place secrets in source control.

## Planned stack
Next.js + TypeScript, Python FastAPI + LangGraph, Supabase, and Redis-backed workers. The web application and backend workers will be deployed separately.
