# Contributing to AgentOps Platform

Thank you for your interest in contributing! This guide will help you get started.

## Development Setup

### Prerequisites
- Node.js 20+
- Python 3.11+
- Docker & Docker Compose
- Git

### Quick Start

```bash
# Clone the repo
git clone https://github.com/krishnakravi/agentops-platform.git
cd agentops-platform

# Set up environment
cp .env.example .env

# Start infrastructure
docker compose -f docker/docker-compose.yml up -d postgres redis

# Install frontend
cd apps/web && npm install

# Install backend
cd ../api && pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Seed demo data
python -m scripts.seed

# Start development
cd ../.. && npm run dev
```

## Project Structure

| Directory | Description |
|-----------|-------------|
| `apps/web` | Next.js 15 dashboard |
| `apps/api` | FastAPI backend |
| `packages/agents` | Agent orchestration system |
| `packages/mcp-servers` | Marketplace integrations |
| `packages/shared` | Shared types & utilities |
| `docker` | Docker configurations |

## Code Standards

### Python
- Use `ruff` for linting: `ruff check .`
- Use `pytest` for testing: `pytest -v`
- Type hints on all functions
- Async by default

### TypeScript
- Use `next lint` for linting
- Tailwind CSS for styling
- Server Components by default

### Commits
- Use imperative mood: "Add feature" not "Added feature"
- Keep under 72 characters
- Reference issues: "Fix #123: resolve pricing bug"

## Pull Requests

1. Create a feature branch: `git checkout -b feature/your-feature`
2. Make your changes
3. Run tests: `npm run test`
4. Push and create a PR
5. Fill out the PR template

## Adding a New MCP Integration

1. Create a new file in `packages/mcp-servers/`
2. Extend `BaseMCPServer` from `base.py`
3. Implement all abstract methods
4. Add tests
5. Document in README

## Architecture Decisions

Key design decisions are documented in the plan file. Major changes should be discussed in an issue first.

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
