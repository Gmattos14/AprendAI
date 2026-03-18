"""Task: classify a student's error using Ollama."""

import structlog

from app.workers.celery_app import celery_app
from app.services.ollama_client import OllamaClient, parse_llm_json
from app.workers.prompts.classification import build_classification_prompt

logger = structlog.get_logger(__name__)

# Category name mapping from Portuguese LLM output to DB enum values
CATEGORY_MAP = {
    "conceitual": "conceitual",
    "cálculo/operacional": "calculo_operacional",
    "calculo_operacional": "calculo_operacional",
    "cálculo operacional": "calculo_operacional",
    "interpretação/leitura": "interpretacao_leitura",
    "interpretacao_leitura": "interpretacao_leitura",
    "interpretação leitura": "interpretacao_leitura",
    "desatenção": "desatencao",
    "desatencao": "desatencao",
    "correto": "correto",
}


@celery_app.task(
    name="classify_error",
    bind=True,
    max_retries=2,
    default_retry_delay=30,
    autoretry_for=(Exception,),
    retry_backoff=True,
)
def classify_error_task(self, exam_result_id: str, subject: str, student_answer: str) -> dict:
    """Classify the error in a student's answer using the LLM.

    Returns a dict with 'categoria' and 'explicacao'.
    """
    prompt = build_classification_prompt(subject, student_answer)

    client = OllamaClient()
    raw_response = client.generate(prompt, temperature=0.2)
    response_text = raw_response.get("response", "")

    logger.info(
        "classify_error",
        exam_result_id=exam_result_id,
        raw_response_length=len(response_text),
    )

    parsed = parse_llm_json(response_text)

    # Normalize category to enum value
    raw_category = parsed.get("categoria", "").lower().strip()
    normalized = CATEGORY_MAP.get(raw_category, raw_category)
    parsed["categoria"] = normalized
    parsed["raw_response"] = raw_response

    return parsed
