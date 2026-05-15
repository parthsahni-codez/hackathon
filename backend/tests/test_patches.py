from pathlib import Path

from app.patches import apply_patch, validate_unified_diff


def test_validate_unified_diff_accepts_valid_diff(sample_unified_diff: str):
    ok, reason = validate_unified_diff(sample_unified_diff, "src/math.ts")
    assert ok, reason


def test_validate_rejects_dangerous_diff():
    bad = """--- a/x.ts
+++ b/x.ts
@@ -1 +1 @@
-eval('hack')
"""
    ok, reason = validate_unified_diff(bad, "x.ts")
    assert not ok


def test_apply_patch_modifies_file(broken_fixture_dir: Path, sample_unified_diff: str):
    target = broken_fixture_dir / "src" / "math.ts"
    before = target.read_text(encoding="utf-8")
    assert "mysteryBonus" in before

    applied = apply_patch(sample_unified_diff, "src/math.ts", str(broken_fixture_dir))
    assert applied

    after = target.read_text(encoding="utf-8")
    assert "mysteryBonus" not in after
    assert "return a + b;" in after
