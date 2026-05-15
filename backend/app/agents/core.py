from pydantic import BaseModel
from typing import TypeVar, Generic, Type, List
import json
import structlog
from openai import OpenAI
from app.config.settings import settings

logger = structlog.get_logger()

T = TypeVar('T', bound=BaseModel)

class BaseAgent(Generic[T]):
    """
    Base class for all Agents. Forces a structured output based on a Pydantic schema
    using OpenRouter with a robust manual fallback mechanism.
    """
    def __init__(self, fallback_models_csv: str):
        self.fallback_models = [m.strip() for m in fallback_models_csv.split(",") if m.strip()]
        self.client = OpenAI(
            base_url=settings.OPENROUTER_BASE_URL,
            api_key=settings.OPENROUTER_API_KEY or "DUMMY_KEY_FOR_TESTS",
            # OpenRouter requires these headers for ranking/analytics
            default_headers={
                "HTTP-Referer": "https://github.com/Acme-AI-Repairs",
                "X-Title": "Autonomous AI Repository Repair Platform",
            }
        )

    def _get_system_prompt(self) -> str:
        raise NotImplementedError()

    def run(self, input_data: str, response_model: Type[T]) -> T:
        """
        Calls the LLM with the defined system prompt and input data, 
        expecting JSON matching the response_model schema.
        Iterates through fallback models on failure.
        """
        logger.info("agent.run.start", agent_type=self.__class__.__name__, models=self.fallback_models)
        
        system_prompt = self._get_system_prompt()
        
        # We append a strong instruction to return JSON matching the schema
        schema_json = json.dumps(response_model.model_json_schema())
        enforced_prompt = f"{system_prompt}\n\nYou MUST return raw valid JSON. Do not use markdown blocks. Your response must exactly match this JSON schema:\n{schema_json}"

        for model in self.fallback_models:
            try:
                logger.info("agent.run.attempt", model=model)
                response = self.client.chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "system", "content": enforced_prompt},
                        {"role": "user", "content": input_data}
                    ],
                    response_format={"type": "json_object"},
                    temperature=0.1 # Low temp for deterministic outputs
                )
                
                content = response.choices[0].message.content
                logger.info("agent.run.success", model=model)
                return response_model.model_validate_json(content)
            
            except Exception as e:
                logger.error("agent.run.failure", model=model, error=str(e))
                continue
                
        logger.error("agent.run.all_models_failed", agent_type=self.__class__.__name__)
        raise RuntimeError(f"All fallback models failed for agent {self.__class__.__name__}")
