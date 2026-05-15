"""Quick import smoke test — run: python scripts/smoke_test.py from backend/"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.builders import detect_stack, get_build_plan
from app.patches.validator import validate_unified_diff
from app.orchestration.github_url import parse_github_url


def main() -> None:
    parsed = parse_github_url("https://github.com/octocat/Hello-World")
    assert parsed.owner == "octocat"
    ok, _ = validate_unified_diff(
        "--- a/foo.ts\n+++ b/foo.ts\n@@ -1,3 +1,3 @@\n line\n-old\n+new\n",
        "foo.ts",
    )
    assert ok
    print("smoke_test: ok")


if __name__ == "__main__":
    main()
