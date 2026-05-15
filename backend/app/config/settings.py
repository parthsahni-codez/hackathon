from typing import Any, Optional

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "Autonomous AI Repository Repair Platform"
    VERSION: str = "1.0.0"

    API_V1_STR: str = "/api/v1"
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/repair_platform"
    REDIS_URL: str = "redis://localhost:6379/0"

    OPENROUTER_API_KEY: Optional[str] = None
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"

    LLM_MODEL_ANSWER: str = "meta-llama/llama-3.3-70b-instruct:free"
    LLM_MODEL_TEACH: str = "meta-llama/llama-3.3-70b-instruct:free"
    LLM_MODEL_EXPLAIN: str = "meta-llama/llama-3.3-70b-instruct:free"
    LLM_MODEL_REFACTOR: str = "qwen/qwen3-coder:free"

    GITHUB_APP_ID: Optional[str] = None
    GITHUB_APP_PRIVATE_KEY: Optional[str] = None
    GITHUB_INSTALLATION_ID: Optional[int] = None
    GITHUB_TOKEN: Optional[str] = None
    GITHUB_ORG: Optional[str] = None
    GITHUB_WEBHOOK_SECRET: Optional[str] = None

    SANDBOX_DOCKER_HOST: str = "unix://var/run/docker.sock"
    SANDBOX_IMAGE: str = "sandbox-node:latest"
    WORKSPACE_VOLUME_NAME: str = "deploy_workspaces_data"
    SANDBOX_CPU_LIMIT: float = 2.0
    SANDBOX_MEM_LIMIT: str = "2g"
    SANDBOX_TIMEOUT_SECONDS: int = 600

    MAX_REPAIR_ITERATIONS: int = 5
    WORKSPACE_ROOT: str = "/data/workspaces"

    @field_validator("GITHUB_INSTALLATION_ID", mode="before")
    @classmethod
    def empty_optional_int(cls, value: Any) -> Any:
        if value == "" or value is None:
            return None
        return value

    @field_validator(
        "OPENROUTER_API_KEY",
        "GITHUB_APP_ID",
        "GITHUB_APP_PRIVATE_KEY",
        "GITHUB_TOKEN",
        "GITHUB_ORG",
        "GITHUB_WEBHOOK_SECRET",
        mode="before",
    )
    @classmethod
    def empty_optional_str(cls, value: Any) -> Any:
        if value == "":
            return None
        return value

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")


settings = Settings()
