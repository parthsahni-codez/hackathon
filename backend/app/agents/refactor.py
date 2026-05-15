from pydantic import BaseModel, Field
from typing import List
from app.agents.core import BaseAgent
from app.config.settings import settings

class PatchDefinition(BaseModel):
    file_path: str = Field(description="The exact relative path to the file.")
    unified_diff: str = Field(description="A strictly valid UNIX Unified Diff (diff -u) containing the code changes.")

class RefactorOutput(BaseModel):
    patches: List[PatchDefinition] = Field(description="A list of unified diff patches to apply.")

class RefactorAgent(BaseAgent[RefactorOutput]):
    """
    Takes a detailed plan and the source code, and outputs raw unified diff patches.
    """
    def __init__(self):
        super().__init__(fallback_models_csv=settings.LLM_MODEL_REFACTOR)

    def _get_system_prompt(self) -> str:
        return (
            "You are an expert coder. Your job is to take a set of instructions (a plan) "
            "and the original source code, and implement the requested changes perfectly. "
            "You must output valid, clean UNIX Unified Diffs (`--- a/file` and `+++ b/file`). "
            "Do NOT truncate the files unnecessarily, but only include the hunks needed for the change. "
            "Ensure syntax is perfectly valid. Do not omit necessary imports."
        )
