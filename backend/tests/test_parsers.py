from app.parsers.log_parser import extract_error_snippets, sanitize_logs


def test_sanitize_redacts_secrets():
    logs = "token=abc123 ghp_abcdefghijklmnopqrstuvwxyz1234567890"
    clean = sanitize_logs(logs)
    assert "abc123" not in clean
    assert "ghp_" not in clean


def test_extract_error_snippets_finds_ts_errors():
    logs = """
info: starting build
src/index.ts(4,7): error TS2322: Type 'string' is not assignable to type 'number'.
src/math.ts(3,18): error TS2304: Cannot find name 'mysteryBonus'.
"""
    snippet = extract_error_snippets(logs)
    assert "TS2322" in snippet
    assert "mysteryBonus" in snippet
