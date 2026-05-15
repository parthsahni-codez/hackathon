import json
from pathlib import Path

from app.builders.types import BuildPlan


class NodeJsBuilder:
    """Detect npm scripts and produce deterministic build commands for Node/TS repos."""

    def __init__(self, workspace_dir: str):
        self.workspace = Path(workspace_dir)
        self.package_json = self.workspace / "package.json"

    def plan(self) -> BuildPlan:
        scripts = self._read_scripts()
        build_cmd = self._pick_script(scripts, ["build", "compile"])
        lint_cmd = self._pick_script(scripts, ["lint", "eslint"])
        test_cmd = self._pick_script(scripts, ["test", "test:unit"])

        return BuildPlan(
            stack="nodejs",
            install_command=["npm", "ci"] if (self.workspace / "package-lock.json").exists() else ["npm", "install"],
            build_command=build_cmd or ["npm", "run", "build"],
            lint_command=lint_cmd,
            test_command=test_cmd,
        )

    def _read_scripts(self) -> dict[str, str]:
        if not self.package_json.exists():
            return {}
        data = json.loads(self.package_json.read_text(encoding="utf-8"))
        return data.get("scripts", {})

    def _pick_script(self, scripts: dict[str, str], candidates: list[str]) -> list[str] | None:
        for name in candidates:
            if name in scripts:
                return ["npm", "run", name]
        return None
