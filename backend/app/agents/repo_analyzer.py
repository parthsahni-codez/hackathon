import json
from pathlib import Path

from pydantic import BaseModel, Field

from app.agents.core import BaseAgent
from app.config.settings import settings


class RepoAnalyzerOutput(BaseModel):
    language: str = Field(description="Primary language, e.g. typescript")
    framework: str = Field(description="Detected framework, e.g. nextjs, express, unknown")
    package_manager: str = Field(description="npm or yarn or pnpm")
    build_system: str = Field(description="How the project is built")
    entry_files: list[str] = Field(description="Important entry/config files detected")


class RepoAnalyzerAgent(BaseAgent[RepoAnalyzerOutput]):
    """Detects language, framework, and build system from repository structure."""

    def __init__(self):
        super().__init__(fallback_models_csv=settings.LLM_MODEL_EXPLAIN)

    def _get_system_prompt(self) -> str:
        return (
            "You are a repository structure analyzer. Given a file tree summary and "
            "package.json excerpt, identify the language, framework, and build system. "
            "Only support Node.js/TypeScript/npm projects for MVP."
        )

    @staticmethod
    def analyze_locally(workspace_dir: str) -> RepoAnalyzerOutput:
        """Deterministic stack detection without LLM."""
        root = Path(workspace_dir)
        pkg = root / "package.json"
        framework = "unknown"
        language = "javascript"
        package_manager = "npm"

        if (root / "pnpm-lock.yaml").exists():
            package_manager = "pnpm"
        elif (root / "yarn.lock").exists():
            package_manager = "yarn"

        if pkg.exists():
            data = json.loads(pkg.read_text(encoding="utf-8"))
            deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
            if "typescript" in deps:
                language = "typescript"
            if "next" in deps:
                framework = "nextjs"
            elif "react" in deps:
                framework = "react"
            elif "express" in deps:
                framework = "express"

        entry_files = [
            str(p.relative_to(root).as_posix())
            for p in [
                root / "package.json",
                root / "tsconfig.json",
                root / "vite.config.ts",
                root / "next.config.js",
            ]
            if p.exists()
        ]

        return RepoAnalyzerOutput(
            language=language,
            framework=framework,
            package_manager=package_manager,
            build_system="npm scripts",
            entry_files=entry_files,
        )
