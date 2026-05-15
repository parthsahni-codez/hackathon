from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "Autonomous AI Repository Repair Platform"
    VERSION: str = "1.0.0"
    
    # API & Network
    API_V1_STR: str = "/api/v1"
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # PostgreSQL Database
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/repair_platform"

    # Redis / Celery
    REDIS_URL: str = "redis://localhost:6379/0"

    # External APIs
    OPENROUTER_API_KEY: Optional[str] = None
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"
    
    # Model configuration fallbacks
    LLM_MODEL_ANSWER: str = "openai/gpt-oss-120b:free,meta-llama/llama-3.3-70b-instruct:free,google/gemma-4-31b-it:free,nvidia/nemotron-3-super-120b-a12b:free,minimax/minimax-m2.5:free"
    LLM_MODEL_TEACH: str = "meta-llama/llama-3.3-70b-instruct:free,openai/gpt-oss-120b:free,google/gemma-4-31b-it:free,nvidia/nemotron-3-super-120b-a12b:free"
    LLM_MODEL_EXPLAIN: str = "nvidia/nemotron-3-super-120b-a12b:free,openai/gpt-oss-120b:free,meta-llama/llama-3.3-70b-instruct:free,google/gemma-4-31b-it:free"
    LLM_MODEL_REFACTOR: str = "qwen/qwen3-coder:free,poolside/laguna-m.1:free,inclusionai/ring-2.6-1t:free,openai/gpt-oss-120b:free"
    GITHUB_APP_ID: Optional[str] = None
    GITHUB_APP_PRIVATE_KEY: Optional[str] = None
    GITHUB_WEBHOOK_SECRET: Optional[str] = None

    # Sandbox
    SANDBOX_DOCKER_HOST: str = "unix://var/run/docker.sock"

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True)

settings = Settings()
