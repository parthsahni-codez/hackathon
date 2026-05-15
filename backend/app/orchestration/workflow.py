from pathlib import Path
from uuid import UUID, uuid4

import structlog
from sqlalchemy.orm import Session as OrmSession

from app.agents.build_analyzer import BuildAnalyzerOutput
from app.agents.planner import PlannerOutput
from app.agents.refactor import RefactorOutput
from app.agents.repo_analyzer import RepoAnalyzerAgent
from app.agents.reviewer import ReviewerOutput
from app.agents.security import SecurityAgent
from app.orchestration.agent_bundle import AgentBundle, default_agents
from app.builders import detect_stack, get_build_plan
from app.config.settings import settings
from app.github.app_client import GitHubAppClient
from app.observability.events import publish_session_event
from app.parsers.log_parser import extract_error_snippets, sanitize_logs
from app.patches import apply_patch, backup_file, cleanup_backup, restore_backup, validate_unified_diff
from app.sandbox.docker_client import DockerSandboxManager
from app.storage.models.agent_output import AgentOutput
from app.storage.models.build_log import BuildLog
from app.storage.models.iteration import Iteration
from app.storage.models.patch import Patch as PatchModel
from app.storage.models.session import Repository, Session as SessionModel

logger = structlog.get_logger()


class RepairWorkflow:
    """Deterministic orchestration of clone → build → analyze → patch → rebuild loop."""

    def __init__(self, db: OrmSession, session_id: UUID, agents: AgentBundle | None = None):
        self.db = db
        self.session_id = session_id
        self.session = db.get(SessionModel, session_id)
        if not self.session:
            raise ValueError(f"Session not found: {session_id}")
        self.sandbox = DockerSandboxManager(host_url=settings.SANDBOX_DOCKER_HOST)
        self.github = GitHubAppClient()
        self._custom_agents = agents is not None
        self.agents = agents or default_agents()

    @staticmethod
    def ai_is_configured() -> bool:
        key = settings.OPENROUTER_API_KEY
        return bool(key and key not in ("your_openrouter_key", "DUMMY_KEY_FOR_TESTS", "changeme"))

    def run(self, workspace: str | None = None) -> dict:
        try:
            if workspace:
                self._set_status("PREPARING")
                self.session.workspace_path = workspace
                self.db.commit()
            else:
                self._set_status("CLONING")
                clone_url = self._resolve_clone_url()
                workspace = self.sandbox.setup_workspace(str(self.session_id), clone_url)
                self.session.workspace_path = workspace
                self.db.commit()

            stack = detect_stack(workspace)
            if stack != "nodejs":
                raise ValueError(f"Unsupported stack: {stack}. MVP supports Node.js only.")

            plan = get_build_plan(workspace)
            self._emit("stack_detected", {"stack": plan.stack, "build": plan.build_command})

            self._set_status("INSTALLING")
            install_result = self.sandbox.run_command(
                image=settings.SANDBOX_IMAGE,
                command=plan.install_command,
                workspace_volume=workspace,
                allow_network=True,
            )
            if install_result["exit_code"] != 0:
                raise RuntimeError(f"Dependency install failed:\n{install_result['logs'][-2000:]}")

            analyzer = self.agents.build_analyzer
            planner = self.agents.planner
            refactor = self.agents.refactor
            reviewer = self.agents.reviewer
            RepoAnalyzerAgent.analyze_locally(workspace)

            for iteration_num in range(1, settings.MAX_REPAIR_ITERATIONS + 1):
                iteration = self._start_iteration(iteration_num)
                self._set_status("BUILDING")
                self._emit("iteration_started", {"iteration": iteration_num})

                build_result = self.sandbox.run_command(
                    image=settings.SANDBOX_IMAGE,
                    command=plan.build_command,
                    workspace_volume=workspace,
                    allow_network=False,
                )
                self._save_build_log(iteration, plan.build_command, build_result)

                if build_result["exit_code"] == 0:
                    iteration.status = "SUCCESS"
                    self.db.commit()
                    self._emit("build_passed", {"iteration": iteration_num})
                    return self._finalize_success(workspace, iteration_num)

                logs = sanitize_logs(build_result["logs"])
                self._emit("build_failed", {"iteration": iteration_num, "logs": logs[-4000:]})

                if not self._custom_agents and not self.ai_is_configured():
                    self._fail("OPENROUTER_API_KEY not configured; cannot run AI repair")
                    return {"status": "failed", "reason": "missing_api_key"}

                snippet = extract_error_snippets(logs)
                analysis = self._run_agent(analyzer, snippet, BuildAnalyzerOutput, iteration, "build_analyzer")
                file_contents = self._read_files(workspace, analysis.failing_files)

                plan_input = f"Error Summary: {analysis.summary}\nError Type: {analysis.error_type}\n\nFiles:\n{file_contents}"
                repair_plan = self._run_agent(planner, plan_input, PlannerOutput, iteration, "planner")

                refactor_input = f"Plan: {repair_plan.model_dump_json()}\n\nFiles:\n{file_contents}"
                patches = self._run_agent(refactor, refactor_input, RefactorOutput, iteration, "refactor")

                applied_any = False
                for patch_def in patches.patches:
                    local_security = SecurityAgent.check_patch_locally(patch_def.unified_diff)
                    if not local_security.safe:
                        self._record_patch(iteration, patch_def, "REJECTED", local_security.reasoning)
                        continue

                    valid, reason = validate_unified_diff(patch_def.unified_diff, patch_def.file_path)
                    if not valid:
                        self._record_patch(iteration, patch_def, "REJECTED", reason)
                        continue

                    review_input = (
                        f"Patch:\n{patch_def.unified_diff}\n\n"
                        f"Original:\n{self._read_single_file(workspace, patch_def.file_path)}"
                    )
                    review = self._run_agent(reviewer, review_input, ReviewerOutput, iteration, "reviewer")
                    if not review.approved:
                        self._record_patch(iteration, patch_def, "REJECTED", review.reasoning)
                        continue

                    backup_file(patch_def.file_path, workspace)
                    if not apply_patch(patch_def.unified_diff, patch_def.file_path, workspace):
                        restore_backup(patch_def.file_path, workspace)
                        self._record_patch(iteration, patch_def, "ROLLED_BACK", "apply failed")
                        continue

                    cleanup_backup(patch_def.file_path, workspace)
                    self._record_patch(iteration, patch_def, "APPLIED", "ok")
                    applied_any = True
                    self._emit("patch_applied", {"file": patch_def.file_path, "iteration": iteration_num})

                iteration.status = "FAILED" if not applied_any else "PATCHED"
                self.db.commit()

                if not applied_any:
                    logger.warning("workflow.no_patches_applied", session=str(self.session_id), iteration=iteration_num)

            self._fail("Maximum repair iterations exceeded")
            return {"status": "failed", "reason": "max_iterations"}

        except Exception as exc:
            logger.exception("workflow.error", session=str(self.session_id))
            self._fail(str(exc))
            raise

    def _resolve_clone_url(self) -> str:
        repo = self.session.repository
        if not repo:
            raise ValueError("Session has no associated repository")
        if settings.GITHUB_TOKEN and settings.GITHUB_ORG:
            try:
                fork = self.github.fork_repository(repo.owner, repo.name, settings.GITHUB_ORG)
                fork_clone = fork.get("clone_url") or repo.clone_url
                self.session.fork_owner = fork.get("owner", {}).get("login")
                self.session.branch_name = f"ai/fix-build-{self.session_id}"
                self.db.commit()
                return fork_clone
            except Exception as exc:
                logger.warning("workflow.fork_skipped", error=str(exc))
        return repo.clone_url

    def _finalize_success(self, workspace: str, iterations: int) -> dict:
        self._set_status("PUSHING")
        branch = self.session.branch_name or f"ai/fix-build-{self.session_id}"
        self.session.branch_name = branch

        pr_url = None
        if settings.GITHUB_TOKEN:
            try:
                self.github.push_branch(workspace, branch, settings.GITHUB_TOKEN)
                repo = self.session.repository
                pr_url = self.github.create_pull_request(
                    original_owner=repo.owner,
                    original_repo=repo.name,
                    branch_name=branch,
                    fork_owner=self.session.fork_owner or settings.GITHUB_ORG,
                    token=settings.GITHUB_TOKEN,
                    base_branch=repo.default_branch or "main",
                )
            except Exception as exc:
                logger.warning("workflow.github_push_skipped", error=str(exc))

        self.session.pr_url = pr_url
        self.session.iteration_count = iterations
        self._set_status("COMPLETED")
        self._emit("completed", {"pr_url": pr_url, "iterations": iterations})
        return {"status": "completed", "pr_url": pr_url, "iterations": iterations}

    def _run_agent(self, agent, input_data: str, model, iteration: Iteration, name: str):
        output = agent.run(input_data, response_model=model)
        record = AgentOutput(
            id=uuid4(),
            iteration_id=iteration.id,
            agent_name=name,
            raw_response=output.model_dump(),
        )
        self.db.add(record)
        self.db.commit()
        self._emit("agent_completed", {"agent": name, "iteration": iteration.iteration_number})
        return output

    def _start_iteration(self, number: int) -> Iteration:
        iteration = Iteration(
            id=uuid4(),
            session_id=self.session_id,
            iteration_number=number,
            status="RUNNING",
        )
        self.db.add(iteration)
        self.session.current_iteration = number
        self.db.commit()
        return iteration

    def _save_build_log(self, iteration: Iteration, command: list[str], result: dict) -> None:
        log = BuildLog(
            id=uuid4(),
            iteration_id=iteration.id,
            command=" ".join(command),
            exit_code=result.get("exit_code", -1),
            stdout=result.get("logs", "")[:100_000],
            stderr="",
        )
        self.db.add(log)
        self.db.commit()

    def _record_patch(self, iteration: Iteration, patch_def, status: str, note: str) -> None:
        record = PatchModel(
            id=uuid4(),
            iteration_id=iteration.id,
            file_path=patch_def.file_path,
            unified_diff=patch_def.unified_diff[:200_000],
            status=status,
        )
        self.db.add(record)
        self.db.commit()
        self._emit("patch_status", {"file": patch_def.file_path, "status": status, "note": note})

    def _read_files(self, workspace: str, file_paths: list[str]) -> str:
        output = ""
        for path in file_paths[:10]:
            output += self._read_single_file(workspace, path, header=path)
        return output

    def _read_single_file(self, workspace: str, file_path: str, header: str | None = None) -> str:
        full = Path(workspace) / file_path
        if not full.exists() or full.stat().st_size > 100_000:
            return ""
        try:
            content = full.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            return ""
        label = header or file_path
        return f"--- {label} ---\n{content}\n\n"

    def _set_status(self, status: str) -> None:
        self.session.status = status
        self.db.commit()
        self._emit("status", {"status": status})

    def _fail(self, message: str) -> None:
        self.session.status = "FAILED"
        self.session.error_message = message[:2000]
        self.db.commit()
        self._emit("failed", {"error": message})

    def _emit(self, event_type: str, payload: dict | None = None) -> None:
        publish_session_event(self.session_id, event_type, payload)
