# Autonomous AI Repository Repair Platform

Backend-first system that accepts **public** GitHub repository URLs, clones them into isolated Docker sandboxes, runs builds/tests, uses specialized AI agents to generate validated patches, and optionally opens pull requests from an organization fork.

## Quick start (Docker Compose)

### Prerequisites

- Docker Desktop running
- `OPENROUTER_API_KEY` for AI repair (copy `backend/.env.example` → `backend/.env` and fill in)

### Start the stack

```powershell
cd c:\Users\parth\deploy
copy backend\.env.example backend\.env
# Edit backend\.env and set OPENROUTER_API_KEY

docker compose up -d --build
```

- **Dashboard**: http://localhost:3000 (Deployr landing + live repair UI)
- API docs: http://localhost:8000/docs
- Health: http://localhost:8000/health

### Frontend (local dev without Docker)

```powershell
cd frontend
copy .env.local.example .env.local
npm install
npm run dev
```

Set `NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1` in `.env.local`.

### Submit a repair session

```powershell
curl -X POST http://localhost:8000/api/v1/sessions `
  -H "Content-Type: application/json" `
  -d '{"url": "https://github.com/<owner>/<public-repo>"}'
```

### Stream live events

Connect a WebSocket client to:

`ws://localhost:8000/api/v1/sessions/{session_id}/stream`

## Architecture

| Layer | Location | Responsibility |
|-------|----------|----------------|
| API | `app/api/` | REST + WebSocket endpoints |
| Orchestration | `app/orchestration/` | Deterministic repair workflow |
| Agents | `app/agents/` | Structured JSON LLM agents |
| Sandbox | `app/sandbox/` | Ephemeral Docker execution |
| Builders | `app/builders/` | Node.js stack detection |
| Patches | `app/patches/` | Diff validation & application |
| GitHub | `app/github/` | Fork, push, PR |
| Tasks | `app/tasks/` | Celery async workers |
| Storage | `app/storage/` | PostgreSQL models |

## MVP constraints

- Public GitHub repos only
- Node.js / npm / TypeScript projects
- No monorepos, Python, Rust, or Docker-in-Docker
- All builds run inside `sandbox-node` containers (2 CPU, 2GB RAM, 10 min timeout)
- Patches are unified diffs — never direct blind file writes

## Optional GitHub integration

Set in `backend/.env`:

- `GITHUB_TOKEN` — PAT with `repo` scope
- `GITHUB_ORG` — organization to fork into

Without these, the platform still clones public repos and runs the repair loop; push/PR steps are skipped.

## Development

```powershell
docker compose logs -f api worker
docker compose down      # stop
docker compose down -v   # stop + wipe DB
```
