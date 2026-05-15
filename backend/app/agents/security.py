import re

from pydantic import BaseModel, Field

from app.agents.core import BaseAgent
from app.config.settings import settings


class SecurityReviewOutput(BaseModel):
    safe: bool = Field(description="True if patch passes security checks")
    violations: list[str] = Field(default_factory=list)
    reasoning: str = ""


_DANGEROUS_PATTERNS = [
    (r"eval\s*\(", "eval() usage"),
    (r"exec\s*\(", "exec() usage"),
    (r"child_process", "child_process access"),
    (r"fs\.readFileSync\s*\(\s*['\"]\/etc", "sensitive file read"),
    (r"curl\s+.*\|\s*bash", "pipe to shell"),
    (r"wget\s+.*\|\s*sh", "pipe to shell"),
    (r"process\.env\.[A-Z_]+\s*=", "environment mutation"),
]


class SecurityAgent(BaseAgent[SecurityReviewOutput]):
    """Validates patches for dangerous modifications before application."""

    def __init__(self):
        super().__init__(fallback_models_csv=settings.LLM_MODEL_ANSWER)

    def _get_system_prompt(self) -> str:
        return (
            "You are a security reviewer for code patches. Reject patches that introduce "
            "malware, credential exfiltration, arbitrary code execution, or destructive changes."
        )

    @staticmethod
    def check_patch_locally(unified_diff: str) -> SecurityReviewOutput:
        violations: list[str] = []
        for pattern, label in _DANGEROUS_PATTERNS:
            if re.search(pattern, unified_diff, re.IGNORECASE):
                violations.append(label)
        return SecurityReviewOutput(
            safe=len(violations) == 0,
            violations=violations,
            reasoning="Local static analysis" if violations else "No local violations detected",
        )
