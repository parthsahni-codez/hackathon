from tests.mocks.mock_agents import (
    MockBuildAnalyzerAgent,
    MockPlannerAgent,
    MockRefactorAgent,
    MockReviewerAgent,
)


def test_mock_agents_produce_structured_output():
    logs = "src/math.ts(3,18): error TS2304: Cannot find name 'mysteryBonus'."
    analyzer = MockBuildAnalyzerAgent()
    analysis = analyzer.run(logs)
    assert "src/math.ts" in analysis.failing_files

    planner = MockPlannerAgent()
    plan = planner.run(analysis.summary)
    assert len(plan.tasks) >= 1

    refactor = MockRefactorAgent()
    patches = refactor.run(plan.model_dump_json())
    assert len(patches.patches) >= 1

    reviewer = MockReviewerAgent()
    review = reviewer.run(patches.patches[0].unified_diff)
    assert review.approved
