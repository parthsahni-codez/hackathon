from app.builders import detect_stack, get_build_plan


def test_detect_stack_nodejs(broken_fixture_dir):
    assert detect_stack(str(broken_fixture_dir)) == "nodejs"


def test_build_plan_has_tsc(broken_fixture_dir):
    plan = get_build_plan(str(broken_fixture_dir))
    assert plan.stack == "nodejs"
    assert "build" in plan.build_command
