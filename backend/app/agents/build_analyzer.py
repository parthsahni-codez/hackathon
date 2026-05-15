from pydantic import BaseModel, Field
from typing import List
from app.agents.core import BaseAgent
from app.config.settings import settings

class BuildAnalyzerOutput(BaseModel):
    error_type: str = Field(description="The category of the error (e.g., compile_error, missing_module, syntax_error)")
    failing_files: List[str] = Field(description="A list of file paths that are causing the build to fail.")
    summary: str = Field(description="A concise, 1-2 sentence summary of what the error means.")
    severity: str = Field(description="High, Medium, or Low severity.")

class BuildAnalyzerAgent(BaseAgent[BuildAnalyzerOutput]):
    """
    Analyzes raw stderr/stdout from a build process to identify the exact failures.
    """
    def __init__(self):
        super().__init__(fallback_models_csv=settings.LLM_MODEL_EXPLAIN)

    def _get_system_prompt(self) -> str:
        return (
            "You are an expert compiler and build system analyzer. "
            "Your job is to read raw, unstructured standard output and standard error logs "
            "from a failed build or test execution, and extract the exact error, the failing files, "
            "and a clear summary of what went wrong. "
            "Ignore warnings unless they are directly responsible for the failure."
        )
