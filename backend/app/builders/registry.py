from pathlib import Path

import structlog

from app.builders.nodejs import NodeJsBuilder
from app.builders.types import BuildPlan

logger = structlog.get_logger()


def detect_stack(workspace_dir: str) -> str:
    path = Path(workspace_dir)
    if (path / "package.json").exists():
        return "nodejs"
    logger.warning("builders.unknown_stack", workspace=workspace_dir)
    return "unknown"


def get_build_plan(workspace_dir: str) -> BuildPlan:
    stack = detect_stack(workspace_dir)
    if stack == "nodejs":
        builder = NodeJsBuilder(workspace_dir)
        return builder.plan()
    raise ValueError(f"Unsupported project stack: {stack}")
