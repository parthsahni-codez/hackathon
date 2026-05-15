import docker
from typing import List, Dict, Optional
import structlog
import subprocess
import os
import shutil
from pathlib import Path

logger = structlog.get_logger()

class DockerSandboxManager:
    """
    Manages the lifecycle of ephemeral, isolated Docker containers for executing builds and tests.
    """
    def __init__(self, host_url: str = "unix://var/run/docker.sock"):
        self.client = docker.DockerClient(base_url=host_url)
        self.base_workspace_dir = Path("/data/workspaces")
        # In a real deployed setup, we would mount /data/workspaces to the worker

    def setup_workspace(self, session_id: str, clone_url: str) -> str:
        """
        Clones the target repository into a unique host directory for this session.
        Returns the absolute path to the workspace.
        """
        workspace_dir = self.base_workspace_dir / str(session_id)
        if workspace_dir.exists():
            shutil.rmtree(workspace_dir)
        workspace_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info("sandbox.clone.start", session=session_id, url=clone_url)
        # We run git clone on the host (worker) since we have network access and git installed
        result = subprocess.run(
            ["git", "clone", clone_url, "."],
            cwd=str(workspace_dir),
            capture_output=True,
            text=True
        )
        if result.returncode != 0:
            logger.error("sandbox.clone.failed", stderr=result.stderr)
            raise RuntimeError(f"Git clone failed: {result.stderr}")
            
        return str(workspace_dir)

    def install_dependencies(self, workspace_volume: str, image: str = "sandbox-node:latest") -> Dict:
        """
        Runs npm install (or equivalent) in an isolated container.
        Allows network access temporarily.
        """
        logger.info("sandbox.install.start", volume=workspace_volume)
        return self.run_command(
            image=image,
            command=["npm", "install"],
            workspace_volume=workspace_volume,
            allow_network=True
        )

    def run_build(self, build_command: str, workspace_volume: str, image: str = "sandbox-node:latest") -> Dict:
        """
        Executes the build/test command completely isolated from the network.
        """
        logger.info("sandbox.build.start", command=build_command, volume=workspace_volume)
        # Assuming npm run build for MVP
        command_list = build_command.split(" ")
        return self.run_command(
            image=image,
            command=command_list,
            workspace_volume=workspace_volume,
            allow_network=False
        )

    def run_command(self, image: str, command: List[str], workspace_volume: str, allow_network: bool = False) -> Dict:
        """
        Runs a command in a tightly constrained container.
        """
        logger.info("sandbox.run_command", image=image, command=command, network=allow_network)
        try:
            # Ephemeral container with strict limits
            # 2 CPUs, 2GB Memory, No Network (except when allowed), Read-only parts
            network_mode = 'bridge' if allow_network else 'none'
            container = self.client.containers.run(
                image=image,
                command=command,
                volumes={workspace_volume: {'bind': '/workspace', 'mode': 'rw'}},
                working_dir='/workspace',
                mem_limit='2g',
                memswap_limit='2g',
                nano_cpus=2000000000, # 2.0 CPUs
                pids_limit=512,
                network_mode=network_mode,

                detach=True,
                remove=False # Keep it temporarily to fetch exit code, manually clean up
            )
            
            result = container.wait(timeout=600) # 10 minutes max
            logs = container.logs(stdout=True, stderr=True).decode('utf-8')
            
            container.remove(force=True)
            
            return {
                "exit_code": result["StatusCode"],
                "logs": logs
            }
        except Exception as e:
            logger.error("sandbox.error", error=str(e))
            return {"exit_code": -1, "logs": str(e)}
