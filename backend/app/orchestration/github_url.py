import re
from dataclasses import dataclass
from urllib.parse import urlparse

import httpx
import structlog

logger = structlog.get_logger()

_GITHUB_URL_RE = re.compile(
    r"^https?://github\.com/(?P<owner>[\w.-]+)/(?P<repo>[\w.-]+?)(?:\.git)?/?$"
)


@dataclass
class ParsedRepository:
    owner: str
    name: str
    clone_url: str
    html_url: str
    default_branch: str
    is_public: bool


def parse_github_url(url: str) -> ParsedRepository:
    normalized = url.strip().rstrip("/")
    if normalized.endswith(".git"):
        normalized = normalized[:-4]

    match = _GITHUB_URL_RE.match(normalized)
    if not match:
        raise ValueError("Only public GitHub repository URLs are supported")

    owner = match.group("owner")
    repo = match.group("repo")
    return ParsedRepository(
        owner=owner,
        name=repo,
        clone_url=f"https://github.com/{owner}/{repo}.git",
        html_url=f"https://github.com/{owner}/{repo}",
        default_branch="main",
        is_public=False,
    )


async def validate_public_repository(url: str) -> ParsedRepository:
    """Verify repository exists and is public via GitHub REST API."""
    parsed = parse_github_url(url)
    api_url = f"https://api.github.com/repos/{parsed.owner}/{parsed.name}"

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get(api_url, headers={"Accept": "application/vnd.github+json"})

    if response.status_code == 404:
        raise ValueError("Repository not found or is private")
    if response.status_code != 200:
        raise ValueError(f"GitHub API error: {response.status_code}")

    data = response.json()
    if data.get("private"):
        raise ValueError("Only public repositories are supported for MVP")

    parsed.default_branch = data.get("default_branch") or "main"
    parsed.is_public = True
    parsed.clone_url = data.get("clone_url", parsed.clone_url)
    return parsed
