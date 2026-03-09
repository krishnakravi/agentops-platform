# AgentOps Platform — Claude Code Configuration

## Project Overview
Autonomous Agent Operations Dashboard for e-commerce merchants. Multi-agent system that autonomously manages pricing, inventory, and analytics across Shopify, Amazon, and eBay.

## Architecture
- **Monorepo** with `apps/web` (Next.js 15), `apps/api` (FastAPI), `packages/agents`, `packages/mcp-servers`, `packages/shared`
- **Supervisor + Pipeline hybrid** multi-agent pattern
- **MCP Protocol** for marketplace integrations
- **Risk-tiered graduated autonomy** safety system

## Tech Stack
| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 15 (App Router), TypeScript, Tailwind CSS, shadcn/ui patterns, Recharts |
| Backend | Python 3.11+, FastAPI, SQLAlchemy 2.0 async, Alembic, Pydantic v2 |
| Agents | Python, Claude Agent SDK patterns, async event-driven |
| Database | PostgreSQL 16 + Redis 7 |
| Deployment | Docker Compose, GitHub Actions CI |
| Observability | structlog (agents), request logging middleware (API) — OpenTelemetry planned |

## Code Conventions

### Python (Backend + Agents)
- **Async everywhere** — all DB queries, HTTP calls, agent operations use `async/await`
- **Type hints required** on all function signatures
- **Pydantic v2** for all data validation and serialization
- **SQLAlchemy 2.0** style with `mapped_column()`, not legacy Column()
- **Ruff** for linting (`ruff check .`)
- **Pytest + pytest-asyncio** for testing
- Import order: stdlib → third-party → local (enforced by ruff)
- Shared types live in `packages/shared/types.py` — import from there, don't redefine

### TypeScript (Frontend)
- **App Router** file conventions (`page.tsx`, `layout.tsx`, `loading.tsx`)
- **Server Components by default** — add `"use client"` only when needed
- **Tailwind CSS** for styling — no CSS modules or styled-components
- **shadcn/ui patterns** — components in `components/ui/`
- Use `cn()` helper from `lib/utils.ts` for conditional classes
- API calls go through `lib/api.ts` client

### Git Conventions
- Branch names: `feature/`, `fix/`, `refactor/` prefixes
- Commit messages: imperative mood, <72 chars ("Add pricing pipeline", not "Added pricing pipeline")
- Always run tests before committing

## Key Files
| File | Purpose |
|------|---------|
| `apps/web/app/page.tsx` | Main dashboard |
| `apps/api/main.py` | FastAPI entry point |
| `apps/api/app/models/` | SQLAlchemy models |
| `apps/api/app/routers/` | API endpoint handlers |
| `packages/agents/supervisor.py` | Agent orchestrator |
| `packages/agents/guardrails/` | Safety system |
| `packages/shared/types.py` | Canonical type definitions |
| `packages/mcp-servers/` | Marketplace integrations |
| `docker/docker-compose.yml` | Local dev environment |

## Agent System
| Agent | Model | Purpose |
|-------|-------|---------|
| Supervisor | Opus | Orchestrates all agents, cross-domain reasoning |
| Pricing | Sonnet | Cross-channel price optimization |
| Inventory | Sonnet | Stock sync and allocation |
| Analytics | Haiku | Data aggregation and anomaly detection |
| Safety | Opus | Reviews all proposed actions before execution |

## Safety & Guardrails
- **Risk levels**: LOW (auto-approve), MEDIUM (notify), HIGH (require human approval)
- **Circuit breaker**: Trips after 3 consecutive failures, half-opens after 5min
- **Rate limiter**: 50 actions/hour per agent default
- **Max price change**: 15% without human approval
- **All actions logged** to `agent_actions` table with full audit trail

## Running Locally
```bash
# Start infrastructure
docker compose -f docker/docker-compose.yml up -d postgres redis

# Backend
cd apps/api && pip install -r requirements.txt && uvicorn main:app --reload

# Frontend
cd apps/web && npm install && npm run dev

# Seed database
cd apps/api && python -m scripts.seed
```

## Skills Learned
- **MCP Integration**: Use `packages/mcp-servers/base.py` as template for new marketplace integrations
- **Agent Pipeline Pattern**: Each agent follows Fetch → Analyze → Decide → Execute flow
- **SSE for Real-time**: Backend publishes events via `/api/events/stream`, frontend consumes via `lib/sse.ts`
- **Multi-tenant Queries**: All database queries MUST be scoped by `merchant_id` from JWT token
- **Guardrail Hooks**: Use PreToolUse/PostToolUse hooks for validation and audit logging
