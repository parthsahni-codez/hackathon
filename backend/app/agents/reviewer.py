from pydantic import BaseModel, Field
from typing import List
from app.agents.core import BaseAgent
from app.config.settings import settings

class ReviewerOutput(BaseModel):
    approved: bool = Field(description="True if the patch is safe and correct, False otherwise.")
    security_violations: List[str] = Field(description="A list of any identified security risks or destructive commands.")
    reasoning: str = Field(description="An explanation for the approval or rejection.")

class ReviewerAgent(BaseAgent[ReviewerOutput]):
    """
    Validates patches to ensure they are safe, do not contain malicious code,
    and actually address the issue without hallucinating nonexistent variables.
    """
    def __init__(self):
        super().__init__(fallback_models_csv=settings.LLM_MODEL_ANSWER)

    def _get_system_prompt(self) -> str:
        return (
            "You are a strict Principal Security and Code Reviewer. "
            "Your job is to review a proposed Unified Diff patch before it is executed "
            "on our servers. You must reject the patch if it contains: "
            "1. Malicious code (e.g. reverse shells, data exfiltration). "
            "2. Arbitrary subprocess execution (`exec`, `eval`, `shell=True`). "
            "3. Hallucinated variables or methods that clearly don't exist in the context. "
            "4. Highly destructive deletions that aren't justified. "
            "If it is safe and seems correct, approve it."
        )
