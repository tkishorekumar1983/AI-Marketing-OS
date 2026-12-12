# AI Marketing OS

A multi-tenant AI marketing operations platform built around 44 specialized agents, governed workflows, and human-approved execution.

## Rebuild status
- Working branch: `main`
- Stage: foundation and product architecture
- Agent registry: 44 agents registered, all disabled by default
- Deployment: not configured or authorized

## Read first
- [Rebuild foundation](docs/REBUILD_FOUNDATION.md)
- [44-agent registry](config/agent-registry.json)

## Safety
The platform must enforce tenant isolation, least-privilege integration scopes, audit logging, consent/opt-out checks, budget limits, and human approval before sensitive external actions. Never place secrets in source control.

## Planned stack
Next.js + TypeScript, Python FastAPI + LangGraph, Supabase, and Redis-backed workers. The web application and backend workers will be deployed separately.
