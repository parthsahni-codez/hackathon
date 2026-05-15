import shutil
import sys
from pathlib import Path

import pytest

# Ensure `app` package is importable when running pytest from backend/
BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

FIXTURE_ROOT = Path(__file__).parent / "fixtures" / "broken-node-app"


def _normalize_lf(path: Path) -> None:
    """Ensure LF line endings so `patch` works inside Linux sandboxes."""
    for file in path.rglob("*"):
        if file.is_file() and file.suffix in {".ts", ".json", ".md"}:
            text = file.read_text(encoding="utf-8")
            file.write_text(text.replace("\r\n", "\n"), encoding="utf-8", newline="\n")


@pytest.fixture
def broken_fixture_dir(tmp_path: Path) -> Path:
    """Copy the broken Node app into a temp workspace."""
    target = tmp_path / "workspace"
    shutil.copytree(FIXTURE_ROOT, target)
    _normalize_lf(target)
    return target


@pytest.fixture
def sample_unified_diff() -> str:
    return """--- a/src/math.ts
+++ b/src/math.ts
@@ -1,4 +1,4 @@
 export function add(a: number, b: number): number {
   // typo: uses undefined variable
-  return a + b + mysteryBonus;
+  return a + b;
 }
"""
