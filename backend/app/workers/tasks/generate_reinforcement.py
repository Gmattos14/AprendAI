"""Task: generate reinforcement exercises using Ollama."""

import structlog

from app.workers.celery_app import celery_app
from app.services.ollama_client import OllamaClient, parse_llm_json
from app.workers.prompts.reinforcement import build_reinforcement_prompt

logger = structlog.get_logger(__name__)


@celery_app.task(
    name="generate_reinforcement",
    bind=True,
    max_retries=2,
    default_retry_delay=30,
    autoretry_for=(Exception,),
    retry_backoff=True,
)
def generate_reinforcement_task(
    self, exam_result_id: str, error_category: str
) -> dict:
    """Generate reinforcement exercises for a specific error category.

    Returns a dict with 'exercicios' list.
    """
    prompt = build_reinforcement_prompt(error_category)

    client = OllamaClient()
    raw_response = client.generate(prompt, temperature=0.6)
    response_text = raw_response.get("response", "")

    logger.info(
        "generate_reinforcement",
        exam_result_id=exam_result_id,
        error_category=error_category,
        raw_response_length=len(response_text),
    )

    parsed = parse_llm_json(response_text)
    parsed["raw_response"] = raw_response

    return parsed
