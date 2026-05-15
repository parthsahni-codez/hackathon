from app.tasks.worker import celery_app
from app.sandbox.docker_client import DockerSandboxManager
from app.agents.build_analyzer import BuildAnalyzerAgent
from app.agents.planner import PlannerAgent
from app.agents.refactor import RefactorAgent
from app.agents.reviewer import ReviewerAgent
from app.patches import apply_patch, backup_file, restore_backup, cleanup_backup
import structlog
from uuid import UUID

logger = structlog.get_logger()

MAX_ITERATIONS = 5

@celery_app.task(bind=True, max_retries=3)
def start_repair_session(self, session_id: str, clone_url: str = "https://github.com/example/repo.git"):
    """
    Main background task to orchestrate the repair loop.
    """
    logger.info("repair_task.started", session_id=session_id)
    
    # 1. Initialize Sandbox
    sandbox = DockerSandboxManager()
    
    try:
        workspace_dir = sandbox.setup_workspace(session_id, clone_url)
        sandbox.install_dependencies(workspace_volume=workspace_dir)
        
        # 2. Initialize Agents
        analyzer = BuildAnalyzerAgent()
        planner = PlannerAgent()
        refactor = RefactorAgent()
        reviewer = ReviewerAgent()
        
        # 3. Main Repair Loop
        for iteration in range(MAX_ITERATIONS):
            logger.info("repair_task.iteration", session=session_id, iteration=iteration)
            
            # Step A: Run Build
            build_result = sandbox.run_build("npm run build", workspace_volume=workspace_dir)
            
            if build_result["exit_code"] == 0:
                logger.info("repair_task.success", session=session_id, iterations=iteration)
                # TODO: Push to GitHub and create PR
                break
                
            # Step B: Analyze Logs
            logs = build_result["logs"]
            analysis = analyzer.run(logs, response_model=analyzer.__orig_bases__[0].__args__[0])
            
            # Helper to fetch file contents for the planner
            file_contents = fetch_file_contents(workspace_dir, analysis.failing_files)
            
            # Step C: Plan
            plan_input = f"Error Summary: {analysis.summary}\n\nFiles:\n{file_contents}"
            plan = planner.run(plan_input, response_model=planner.__orig_bases__[0].__args__[0])
            
            # Step D: Refactor
            refactor_input = f"Plan: {plan.model_dump_json()}\n\nFiles:\n{file_contents}"
            patches = refactor.run(refactor_input, response_model=refactor.__orig_bases__[0].__args__[0])
            
            # Step E: Review & Apply
            for patch in patches.patches:
                review_input = f"Patch:\n{patch.unified_diff}\n\nOriginal File:\n{fetch_single_file(workspace_dir, patch.file_path)}"
                review = reviewer.run(review_input, response_model=reviewer.__orig_bases__[0].__args__[0])
                
                if not review.approved:
                    logger.warning("repair_task.patch_rejected", session=session_id, file=patch.file_path, reason=review.reasoning)
                    continue
                
                # Safe application
                backup_file(patch.file_path, workspace_dir)
                applied = apply_patch(patch.unified_diff, patch.file_path, workspace_dir)
                
                if not applied:
                    restore_backup(patch.file_path, workspace_dir)
                    
        else:
            logger.error("repair_task.failed_max_iterations", session=session_id)
            
    except Exception as e:
        logger.error("repair_task.fatal_error", session=session_id, error=str(e))
        raise e
        
    logger.info("repair_task.completed", session_id=session_id)
    return {"status": "success"}

def fetch_file_contents(workspace_dir: str, file_paths: list[str]) -> str:
    """Helper to dump file contents for LLM context."""
    from pathlib import Path
    output = ""
    for path in file_paths:
        file_path = Path(workspace_dir) / path
        if file_path.exists():
            with open(file_path, "r", encoding="utf-8") as f:
                output += f"--- {path} ---\n{f.read()}\n\n"
    return output

def fetch_single_file(workspace_dir: str, file_path: str) -> str:
    from pathlib import Path
    full_path = Path(workspace_dir) / file_path
    if full_path.exists():
        with open(full_path, "r", encoding="utf-8") as f:
            return f.read()
    return ""
