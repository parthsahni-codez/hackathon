from pydantic import BaseModel, Field
from typing import List
from app.agents.core import BaseAgent
from app.config.settings import settings

class RepairTask(BaseModel):
    file_path: str = Field(description="The exact relative path to the file to modify.")
    action: str = Field(description="modify, create, or delete")
    description: str = Field(description="A detailed explanation of the exact code changes needed.")

class PlannerOutput(BaseModel):
    repair_strategy: str = Field(description="A high level explanation of how to fix the issue.")
    tasks: List[RepairTask] = Field(description="Step-by-step instructions on files to modify.")

class PlannerAgent(BaseAgent[PlannerOutput]):
    """
    Generates a repair strategy based on the identified build errors and the source code.
    """
    def __init__(self):
        super().__init__(fallback_models_csv=settings.LLM_MODEL_TEACH)

    def _get_system_prompt(self) -> str:
        return (
            "You are a Staff Software Engineer. Your job is to take a summary of build/compile errors "
            "and the relevant source code, and design a precise, minimal plan to fix the codebase. "
            "You should not output code diffs, only clear architectural instructions on what lines to change "
            "and how they should behave. Prioritize the simplest, safest fix."
        )
