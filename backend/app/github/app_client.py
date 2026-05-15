import os
import subprocess
import time
from pathlib import Path
from typing import Any

import jwt
import requests
import structlog

from app.config.settings import settings

logger = structlog.get_logger()


class GitHubAppClient:
    """GitHub REST integration for fork, push, and pull request creation."""

    def __init__(self):
        self.app_id = settings.GITHUB_APP_ID
        self.private_key = settings.GITHUB_APP_PRIVATE_KEY
        self.base_url = "https://api.github.com"

    def _auth_headers(self, token: str) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    def _generate_jwt(self) -> str:
        if not self.private_key or not self.app_id:
            return ""
        payload = {
            "iat": int(time.time()) - 60,
            "exp": int(time.time()) + (10 * 60),
            "iss": self.app_id,
        }
        return jwt.encode(payload, self.private_key, algorithm="RS256")

    def get_installation_token(self, installation_id: int) -> str:
        jwt_token = self._generate_jwt()
        if not jwt_token:
            return settings.GITHUB_TOKEN or ""

        response = requests.post(
            f"{self.base_url}/app/installations/{installation_id}/access_tokens",
            headers=self._auth_headers(jwt_token),
            timeout=30,
        )
        if response.status_code == 201:
            return response.json()["token"]
        logger.error("github.token.failed", status=response.status_code, body=response.text[:500])
        return settings.GITHUB_TOKEN or ""

    def fork_repository(self, owner: str, repo: str, org: str) -> dict[str, Any]:
        token = settings.GITHUB_TOKEN
        if not token:
            raise RuntimeError("GITHUB_TOKEN required for forking")

        response = requests.post(
            f"{self.base_url}/repos/{owner}/{repo}/forks",
            headers=self._auth_headers(token),
            json={"organization": org},
            timeout=60,
        )
        if response.status_code not in (200, 202):
            raise RuntimeError(f"Fork failed: {response.status_code} {response.text[:300]}")
        return response.json()

    def push_branch(self, workspace: str, branch: str, token: str) -> None:
        workspace_path = Path(workspace)
        env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}

        subprocess.run(
            ["git", "config", "user.email", "repair-bot@local"],
            cwd=workspace,
            check=True,
            capture_output=True,
        )
        subprocess.run(
            ["git", "config", "user.name", "AI Repair Bot"],
            cwd=workspace,
            check=True,
            capture_output=True,
        )
        subprocess.run(["git", "checkout", "-b", branch], cwd=workspace, capture_output=True)
        subprocess.run(["git", "add", "-A"], cwd=workspace, check=True, capture_output=True)
        status = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=workspace,
            capture_output=True,
            text=True,
        )
        if not status.stdout.strip():
            logger.info("github.push_skipped", reason="no changes")
            return

        subprocess.run(
            ["git", "commit", "-m", "AI: Fix TypeScript build failures"],
            cwd=workspace,
            check=True,
            capture_output=True,
        )

        remote_url = self._inject_token(workspace_path, token)
        subprocess.run(
            ["git", "push", "-u", remote_url, branch],
            cwd=workspace,
            check=True,
            capture_output=True,
            text=True,
            env=env,
        )

    def _inject_token(self, workspace: Path, token: str) -> str:
        result = subprocess.run(
            ["git", "remote", "get-url", "origin"],
            cwd=workspace,
            capture_output=True,
            text=True,
            check=True,
        )
        url = result.stdout.strip()
        if url.startswith("https://"):
            return url.replace("https://", f"https://x-access-token:{token}@")
        return url

    def create_pull_request(
        self,
        original_owner: str,
        original_repo: str,
        branch_name: str,
        fork_owner: str,
        token: str,
        base_branch: str = "main",
    ) -> str:
        headers = self._auth_headers(token)
        head = f"{fork_owner}:{branch_name}"
        payload = {
            "title": "AI: Fix TypeScript build failures",
            "body": (
                "Automated repair by the Autonomous AI Repository Repair Platform.\n\n"
                "This PR addresses build/test failures detected in the fork sandbox."
            ),
            "head": head,
            "base": base_branch,
        }
        response = requests.post(
            f"{self.base_url}/repos/{original_owner}/{original_repo}/pulls",
            json=payload,
            headers=headers,
            timeout=30,
        )
        if response.status_code == 201:
            return response.json()["html_url"]
        logger.error("github.pr.failed", status=response.status_code, body=response.text[:500])
        return ""
