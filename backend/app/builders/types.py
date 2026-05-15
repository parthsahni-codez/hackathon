from dataclasses import dataclass


@dataclass
class BuildPlan:
    stack: str
    install_command: list[str]
    build_command: list[str]
    lint_command: list[str] | None
    test_command: list[str] | None
