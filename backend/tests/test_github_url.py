import pytest

from app.orchestration.github_url import parse_github_url


def test_parse_github_url():
    parsed = parse_github_url("https://github.com/octocat/Hello-World")
    assert parsed.owner == "octocat"
    assert parsed.name == "Hello-World"


def test_parse_rejects_non_github():
    with pytest.raises(ValueError):
        parse_github_url("https://gitlab.com/foo/bar")
