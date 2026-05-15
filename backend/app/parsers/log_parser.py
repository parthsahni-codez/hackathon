import re

_SECRET_PATTERNS = [
    re.compile(r"(?i)(api[_-]?key|token|secret|password)\s*[:=]\s*\S+"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
]

_ERROR_LINE_PATTERNS = [
    re.compile(r"error\s+TS\d+", re.IGNORECASE),
    re.compile(r"SyntaxError:", re.IGNORECASE),
    re.compile(r"Module not found", re.IGNORECASE),
    re.compile(r"Cannot find module", re.IGNORECASE),
    re.compile(r"npm ERR!", re.IGNORECASE),
    re.compile(r"✖\s+\d+\s+problem", re.IGNORECASE),
    re.compile(r"FAIL\s+", re.IGNORECASE),
]

_FILE_REF_PATTERN = re.compile(
    r"(?:^|\s)((?:[\w.-]+/)+[\w.-]+\.(?:ts|tsx|js|jsx))(?:\(\d+,\d+\))?:",
    re.MULTILINE,
)


def sanitize_logs(logs: str, max_length: int = 50_000) -> str:
    truncated = logs[-max_length:] if len(logs) > max_length else logs
    for pattern in _SECRET_PATTERNS:
        truncated = pattern.sub("[REDACTED]", truncated)
    return truncated


def extract_error_snippets(logs: str, context_lines: int = 3) -> str:
    """Extract lines around likely errors for agent consumption."""
    sanitized = sanitize_logs(logs)
    lines = sanitized.splitlines()
    indices: set[int] = set()

    for i, line in enumerate(lines):
        if any(p.search(line) for p in _ERROR_LINE_PATTERNS):
            for j in range(max(0, i - context_lines), min(len(lines), i + context_lines + 1)):
                indices.add(j)

    if not indices:
        return sanitized[-8000:]

    selected = [lines[i] for i in sorted(indices)]
    return "\n".join(selected)
