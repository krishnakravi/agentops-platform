# 🚀 AgentOps Platform

**Autonomous Agent Operations Dashboard for E-Commerce**

An AI-powered platform that deploys autonomous agents to manage your e-commerce operations across multiple marketplaces. Stop manually adjusting prices, tracking inventory, and monitoring analytics — let intelligent agents handle it with graduated autonomy controls.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.11+-green.svg)
![Next.js](https://img.shields.io/badge/next.js-15-black.svg)
![TypeScript](https://img.shields.io/badge/typescript-5.0+-blue.svg)

---

## The Problem

Multi-marketplace e-commerce sellers ($1M-$50M revenue) juggle:
- **Price optimization** across Shopify, Amazon, and eBay — manually reacting to competitors
- **Inventory allocation** — deciding which channel gets limited stock
- **Analytics fragmentation** — no unified P&L across channels
- **24/7 monitoring** — anomalies go undetected during off-hours

Existing tools do **synchronization** (keeping data in sync). Nobody does **autonomous optimization** (making intelligent decisions).

## The Solution

AgentOps deploys specialized AI agents that work together:

| Agent | What It Does |
|-------|-------------|
| **🧠 Supervisor** | Orchestrates all agents, handles cross-domain reasoning |
| **💰 Pricing Agent** | Analyzes competitors, demand, and margins to optimize prices |
| **📦 Inventory Agent** | Syncs stock, analyzes velocity, allocates across channels |
| **📊 Analytics Agent** | Aggregates data, detects anomalies, generates insights |
| **🛡️ Safety Reviewer** | Reviews every proposed action before execution |

### Graduated Autonomy

You control how much freedom agents have:

- **Low**: Every action requires your approval
- **Medium**: Routine actions auto-execute, significant changes need approval
- **High**: Most actions auto-execute, only high-risk changes need approval

Every action is logged with full reasoning for complete auditability.

## Architecture

```
┌─────────────────────────────────────────────┐
│        Web Dashboard (Next.js + SSE)         │
│   Real-time agent monitoring & controls      │
├─────────────────────────────────────────────┤
│         FastAPI Backend + Auth               │
│   REST API, JWT, multi-tenant               │
├─────────────────────────────────────────────┤
│       Agent Orchestration Layer              │
│   Supervisor → Pricing, Inventory,           │
│   Analytics, Safety pipelines               │
├─────────────────────────────────────────────┤
│          MCP Server Layer                    │
│   Shopify │ Amazon │ Stripe │ eBay          │
├─────────────────────────────────────────────┤
│       Safety & Guardrails                    │
│   Risk tiers │ Circuit breakers │ Audit     │
├─────────────────────────────────────────────┤
│   PostgreSQL (persistent) │ Redis (cache)    │
└─────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites
- Node.js 20+
- Python 3.11+
- Docker & Docker Compose
- PostgreSQL 16 + Redis 7 (or use Docker)

### 1. Clone & Install

```bash
git clone https://github.com/krishnakravi/agentops-platform.git
cd agentops-platform

# Install frontend
cd apps/web && npm install && cd ../..

# Install backend
cd apps/api && pip install -r requirements.txt && cd ../..

# Install agent system
cd packages/agents && pip install -r requirements.txt && cd ../..
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your API keys
```

### 3. Start Infrastructure

```bash
# Start PostgreSQL + Redis
docker compose -f docker/docker-compose.yml up -d postgres redis

# Run database migrations
cd apps/api && alembic upgrade head

# Seed with demo data
cd apps/api && python -m scripts.seed
```

### 4. Run

```bash
# Terminal 1: Backend
cd apps/api && uvicorn main:app --reload --port 8000

# Terminal 2: Frontend
cd apps/web && npm run dev

# Terminal 3 (optional): Agent Worker
cd packages/agents && python -m supervisor --worker
```

Open [http://localhost:3000](http://localhost:3000)

**Demo credentials**: admin@techgear.com / password123

### Docker (All-in-One)

```bash
docker compose -f docker/docker-compose.yml up -d
```

## Marketplace Integrations

| Platform | Status | Capabilities |
|----------|--------|-------------|
| **Shopify** | ✅ Ready | Products, inventory, orders, pricing, analytics |
| **Amazon** | ✅ Ready | SP-API products, FBA inventory, orders, competitive pricing |
| **Stripe** | ✅ Ready | Payments, revenue analytics, refunds |
| **eBay** | 🔜 Planned | Trading API integration |
| **Walmart** | 🔜 Planned | Marketplace API integration |

All integrations use the **MCP (Model Context Protocol)** standard for consistent tool interfaces.

## Safety & Guardrails

Built-in protection against autonomous agent risks:

- **Risk-tiered controls**: Actions classified LOW/MEDIUM/HIGH with appropriate approval flows
- **Circuit breakers**: Agent auto-pauses after 3 consecutive failures
- **Rate limiting**: 50 actions/hour default per agent
- **Price guardrails**: Max 15% price change without human approval
- **Full audit trail**: Every decision logged with reasoning
- **Kill switch**: Instantly pause any or all agents

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Frontend | Next.js 15, TypeScript, Tailwind CSS, Recharts |
| Backend | FastAPI, SQLAlchemy 2.0, Pydantic v2 |
| Agents | Python async, Claude Agent SDK patterns |
| Database | PostgreSQL 16 + Redis 7 |
| Integrations | MCP Protocol (Shopify, Amazon, Stripe) |
| CI/CD | GitHub Actions |
| Deployment | Docker Compose |

## Project Structure

```
agentops-platform/
├── apps/
│   ├── web/          # Next.js 15 dashboard
│   └── api/          # FastAPI backend
├── packages/
│   ├── agents/       # Agent orchestration system
│   ├── mcp-servers/  # Marketplace integrations
│   └── shared/       # Shared types & utilities
├── docker/           # Docker configs
├── docs/             # Documentation
└── .github/          # CI/CD workflows
```

## Roadmap

- [x] Core dashboard with real-time monitoring
- [x] Multi-agent system (Pricing, Inventory, Analytics, Safety)
- [x] Shopify, Amazon, Stripe integrations
- [x] Graduated autonomy controls
- [x] Safety guardrails & audit trail
- [ ] eBay & Walmart integrations
- [ ] Marketing campaign automation
- [ ] Customer support agent
- [ ] Agent marketplace for community agents
- [ ] Mobile app (React Native)

## Contributing

We welcome contributions! See [CONTRIBUTING.md](docs/CONTRIBUTING.md) for guidelines.

## License

MIT License — see [LICENSE](LICENSE) for details.

---

**Built with ❤️ using Claude Agent SDK patterns and MCP Protocol**
