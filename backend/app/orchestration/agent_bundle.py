from dataclasses import dataclass
from typing import Any


@dataclass
class AgentBundle:
    build_analyzer: Any
    planner: Any
    refactor: Any
    reviewer: Any


def default_agents() -> AgentBundle:
    from app.agents.build_analyzer import BuildAnalyzerAgent
    from app.agents.planner import PlannerAgent
    from app.agents.refactor import RefactorAgent
    from app.agents.reviewer import ReviewerAgent

    return AgentBundle(
        build_analyzer=BuildAnalyzerAgent(),
        planner=PlannerAgent(),
        refactor=RefactorAgent(),
        reviewer=ReviewerAgent(),
    )
