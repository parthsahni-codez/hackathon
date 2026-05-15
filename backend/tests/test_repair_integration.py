"""Integration tests for the multi-agent repair loop (mock agents + Docker sandbox)."""

import os
import shutil
import uuid
from pathlib import Path

import pytest

from app.config.settings import settings
from app.orchestration.agent_bundle import AgentBundle
from app.orchestration.workflow import RepairWorkflow
from app.storage.database import SessionLocal
from app.storage.models.session import Repository, Session as SessionModel
from tests.mocks.mock_agents import (
    MockBuildAnalyzerAgent,
    MockPlannerAgent,
    MockRefactorAgent,
    MockReviewerAgent,
)

FIXTURE_ROOT = Path(__file__).parent / "fixtures" / "broken-node-app"
RUN_DOCKER = os.environ.get("RUN_DOCKER_TESTS", "0") == "1"


def _mock_agents() -> AgentBundle:
    return AgentBundle(
        build_analyzer=MockBuildAnalyzerAgent(),
        planner=MockPlannerAgent(),
        refactor=MockRefactorAgent(),
        reviewer=MockReviewerAgent(),
    )


def _create_session(db, session_id: uuid.UUID) -> SessionModel:
    repo = Repository(
        id=uuid.uuid4(),
        owner="test",
        name="broken-node-app",
        clone_url="https://example.com/test/broken.git",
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
    return session


@pytest.mark.skipif(not RUN_DOCKER, reason="Set RUN_DOCKER_TESTS=1 to run sandbox integration")
def test_full_repair_loop_with_mock_agents():
    """Clone fixture into workspace volume, fail build, repair via 4 mock agents, rebuild passes."""
    session_id = uuid.uuid4()
    db = SessionLocal()
    try:
        _create_session(db, session_id)
        workspace = Path(os.environ.get("WORKSPACE_ROOT", settings.WORKSPACE_ROOT)) / str(session_id)
        workspace.parent.mkdir(parents=True, exist_ok=True)
        if workspace.exists():
            shutil.rmtree(workspace)
        shutil.copytree(FIXTURE_ROOT, workspace)
        from tests.conftest import _normalize_lf

        _normalize_lf(workspace)

        workflow = RepairWorkflow(db=db, session_id=session_id, agents=_mock_agents())
        result = workflow.run(workspace=str(workspace))

        assert result["status"] == "completed"
        session = db.get(SessionModel, session_id)
        assert session.status == "COMPLETED"
        assert (session.iteration_count or 0) >= 1

        from app.storage.models.iteration import Iteration
        from app.storage.models.patch import Patch

        iterations = db.query(Iteration).filter(Iteration.session_id == session_id).all()
        assert len(iterations) >= 1
        applied = (
            db.query(Patch)
            .filter(Patch.iteration_id == iterations[0].id, Patch.status == "APPLIED")
            .count()
        )
        assert applied >= 1
    finally:
        db.close()


def test_workflow_detects_missing_api_key_without_mocks(broken_fixture_dir, monkeypatch):
    """Without mock agents, missing API key should fail after first build error."""
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "your_openrouter_key")
    session_id = uuid.uuid4()
    db = SessionLocal()
    try:
        _create_session(db, session_id)
        workflow = RepairWorkflow(db=db, session_id=session_id)
        # Only test the guard — don't run docker
        assert not RepairWorkflow.ai_is_configured()
    finally:
        db.close()
