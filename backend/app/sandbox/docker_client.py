import os
import shutil
import subprocess
from pathlib import Path
from typing import Dict, List

import docker
import structlog

from app.config.settings import settings

logger = structlog.get_logger()


class DockerSandboxManager:
    """Manages ephemeral Docker containers for isolated build/test execution."""

    def __init__(self, host_url: str | None = None):
        url = host_url or settings.SANDBOX_DOCKER_HOST
        self.client = docker.DockerClient(base_url=url)
        self.base_workspace_dir = Path(os.environ.get("WORKSPACE_ROOT", "/data/workspaces"))
        self.base_workspace_dir.mkdir(parents=True, exist_ok=True)

    def setup_workspace(self, session_id: str, clone_url: str) -> str:
        workspace_dir = self.base_workspace_dir / str(session_id)
        if workspace_dir.exists():
            shutil.rmtree(workspace_dir)
        workspace_dir.mkdir(parents=True, exist_ok=True)

        logger.info("sandbox.clone.start", session=session_id, url=clone_url)
        result = subprocess.run(
            ["git", "clone", "--depth", "1", clone_url, "."],
            cwd=str(workspace_dir),
            capture_output=True,
            text=True,
            timeout=300,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
        )
        if result.returncode != 0:
            logger.error("sandbox.clone.failed", stderr=result.stderr[:2000])
            raise RuntimeError(f"Git clone failed: {result.stderr}")

        return str(workspace_dir)

    def install_dependencies(self, workspace_volume: str) -> Dict:
        from app.builders import get_build_plan

        plan = get_build_plan(workspace_volume)
        return self.run_command(
            command=plan.install_command,
            workspace_volume=workspace_volume,
            allow_network=True,
        )

    def run_build(self, build_command: List[str], workspace_volume: str) -> Dict:
        return self.run_command(
            command=build_command,
            workspace_volume=workspace_volume,
            allow_network=False,
        )

    def run_command(
        self,
        command: List[str],
        workspace_volume: str,
        allow_network: bool = False,
        image: str | None = None,
    ) -> Dict:
        image = image or settings.SANDBOX_IMAGE
        session_id = Path(workspace_volume).name
        # Mount the named Docker volume (not a container path) so sibling sandbox containers see files.
        working_dir = f"/data/workspaces/{session_id}"
        logger.info(
            "sandbox.run_command",
            image=image,
            command=command,
            network=allow_network,
            working_dir=working_dir,
        )

        container = None
        try:
            container = self.client.containers.run(
                image=image,
                command=command,
                volumes={
                    settings.WORKSPACE_VOLUME_NAME: {"bind": "/data/workspaces", "mode": "rw"}
                },
                working_dir=working_dir,
                mem_limit=settings.SANDBOX_MEM_LIMIT,
                memswap_limit=settings.SANDBOX_MEM_LIMIT,
                nano_cpus=int(settings.SANDBOX_CPU_LIMIT * 1e9),
                pids_limit=512,
                network_mode="bridge" if allow_network else "none",
                detach=True,
                remove=False,
            )
            result = container.wait(timeout=settings.SANDBOX_TIMEOUT_SECONDS)
            logs = container.logs(stdout=True, stderr=True).decode("utf-8", errors="replace")
            return {"exit_code": result.get("StatusCode", -1), "logs": logs}
        except Exception as exc:
            logger.error("sandbox.error", error=str(exc))
            return {"exit_code": -1, "logs": str(exc)}
        finally:
            if container is not None:
                try:
                    container.remove(force=True)
                except Exception:
                    pass
