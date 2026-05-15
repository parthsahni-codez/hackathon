"""Deterministic agent mocks that simulate the multi-agent repair pipeline."""

from app.agents.build_analyzer import BuildAnalyzerOutput
from app.agents.planner import PlannerOutput, RepairTask
from app.agents.refactor import PatchDefinition, RefactorOutput
from app.agents.reviewer import ReviewerOutput


class MockBuildAnalyzerAgent:
    def run(self, input_data: str, response_model=BuildAnalyzerOutput):
        failing = []
        if "index.ts" in input_data or "TS2322" in input_data or "not-a-number" in input_data:
            failing.append("src/index.ts")
        if "math.ts" in input_data or "mysteryBonus" in input_data:
            failing.append("src/math.ts")
        if not failing:
            failing = ["src/index.ts", "src/math.ts"]
        return BuildAnalyzerOutput(
            error_type="compile_error",
            failing_files=failing,
            summary="TypeScript compile errors: wrong types and undefined identifier mysteryBonus.",
            severity="High",
        )


class MockPlannerAgent:
    def run(self, input_data: str, response_model=PlannerOutput):
        tasks = [
            RepairTask(
                file_path="src/index.ts",
                action="modify",
                description="Fix count to be a number and call add() with two arguments only.",
            ),
            RepairTask(
                file_path="src/math.ts",
                action="modify",
                description="Remove reference to undefined mysteryBonus variable.",
            ),
        ]
        return PlannerOutput(
            repair_strategy="Fix type mismatch in index.ts and undefined variable in math.ts.",
            tasks=tasks,
        )


class MockRefactorAgent:
    def run(self, input_data: str, response_model=RefactorOutput):
        patches = [
            PatchDefinition(
                file_path="src/math.ts",
                unified_diff="""--- a/src/math.ts
+++ b/src/math.ts
@@ -1,4 +1,4 @@
 export function add(a: number, b: number): number {
   // typo: uses undefined variable
-  return a + b + mysteryBonus;
+  return a + b;
 }
""",
            ),
            PatchDefinition(
                file_path="src/index.ts",
                unified_diff="""--- a/src/index.ts
+++ b/src/index.ts
@@ -1,11 +1,11 @@
 import { add } from "./math";
 
 // Intentional errors for repair-agent testing
-const count: number = "not-a-number";
-const total = add(1, 2, 3);
+const count: number = 0;
+const total = add(1, 2);
 
 export function main(): void {
   console.log(count, total);
 }
 
 main();
""",
            ),
        ]
        return RefactorOutput(patches=patches)


class MockReviewerAgent:
    def run(self, input_data: str, response_model=ReviewerOutput):
        if "eval(" in input_data or "exec(" in input_data:
            return ReviewerOutput(
                approved=False,
                security_violations=["dangerous call"],
                reasoning="Rejected unsafe patch",
            )
        return ReviewerOutput(
            approved=True,
            security_violations=[],
            reasoning="Patch is minimal and addresses compile errors.",
        )
