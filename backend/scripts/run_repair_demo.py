#!/usr/bin/env python3
"""
Seed a broken TypeScript project and run the full multi-agent repair loop.

Usage (inside worker container):
  python scripts/run_repair_demo.py --mock
  python scripts/run_repair_demo.py --live   # requires valid OPENROUTER_API_KEY

From host:
  docker compose exec worker python scripts/run_repair_demo.py --mock
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
import uuid
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.config.settings import settings  # noqa: E402
from app.orchestration.agent_bundle import AgentBundle, default_agents  # noqa: E402
from app.orchestration.workflow import RepairWorkflow  # noqa: E402
from app.storage.database import SessionLocal  # noqa: E402
from app.storage.models.session import Repository, Session as SessionModel  # noqa: E402
from tests.mocks.mock_agents import (  # noqa: E402
    MockBuildAnalyzerAgent,
    MockPlannerAgent,
    MockRefactorAgent,
    MockReviewerAgent,
)

FIXTURE = BACKEND_ROOT / "tests" / "fixtures" / "broken-node-app"


def _normalize_lf(path: Path) -> None:
    for file in path.rglob("*"):
        if file.is_file() and file.suffix in {".ts", ".json", ".md"}:
            text = file.read_text(encoding="utf-8")
            file.write_text(text.replace("\r\n", "\n"), encoding="utf-8", newline="\n")


def seed_workspace(session_id: str) -> Path:
    root = Path(os.environ.get("WORKSPACE_ROOT", settings.WORKSPACE_ROOT))
    workspace = root / session_id
    if workspace.exists():
        shutil.rmtree(workspace)
    shutil.copytree(FIXTURE, workspace)
    _normalize_lf(workspace)
    print(f"[seed] workspace={workspace}")
    return workspace


def create_session(db, session_id: uuid.UUID) -> None:
    repo = Repository(
        id=uuid.uuid4(),
        owner="demo",
        name="broken-node-app",
        clone_url="fixture://broken-node-app",
        default_branch="main",
        source_url="fixture://broken-node-app",
    )
    session = SessionModel(
        id=session_id,
        repository_id=repo.id,
        status="PENDING",
        branch_name=f"ai/fix-build-{session_id}",
    )
    db.add(repo)
    db.add(session)
    db.commit()


def main() -> int:
    parser = argparse.ArgumentParser(description="Run multi-agent repair demo")
    parser.add_argument("--mock", action="store_true", help="Use deterministic mock agents")
    parser.add_argument("--live", action="store_true", help="Use live OpenRouter agents")
    args = parser.parse_args()

    if not args.mock and not args.live:
        args.mock = True
        print("[info] Defaulting to --mock agents")

    if args.live and not RepairWorkflow.ai_is_configured():
        print("[error] Set a valid OPENROUTER_API_KEY in .env for --live mode")
        return 1

    agents: AgentBundle
    if args.mock:
        agents = AgentBundle(
            build_analyzer=MockBuildAnalyzerAgent(),
            planner=MockPlannerAgent(),
            refactor=MockRefactorAgent(),
            reviewer=MockReviewerAgent(),
        )
        print("[agents] mock: BuildAnalyzer → Planner → Refactor → Reviewer")
    else:
        agents = default_agents()
        print("[agents] live: OpenRouter LLM chain")

    session_id = uuid.uuid4()
    db = SessionLocal()
    try:
        create_session(db, session_id)
        workspace = seed_workspace(str(session_id))
        print(f"[session] {session_id}")
        print("[workflow] install → build (fail) → agents → patch → rebuild …")

        workflow = RepairWorkflow(db=db, session_id=session_id, agents=agents)
        result = workflow.run(workspace=str(workspace))

        session = db.get(SessionModel, session_id)
        print(f"[result] {result}")
        print(f"[status] {session.status}")
        if session.error_message:
            print(f"[error] {session.error_message}")

        from app.storage.models.agent_output import AgentOutput
        from app.storage.models.iteration import Iteration

        for it in db.query(Iteration).filter(Iteration.session_id == session_id).all():
            outputs = db.query(AgentOutput).filter(AgentOutput.iteration_id == it.id).all()
            print(f"[iteration {it.iteration_number}] status={it.status} agents={[o.agent_name for o in outputs]}")

        return 0 if result.get("status") == "completed" else 1
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
