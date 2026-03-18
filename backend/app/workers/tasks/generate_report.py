"""Task: generate cognitive report using Ollama."""

import structlog
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, joinedload

from app.workers.celery_app import celery_app
from app.core.config import settings
from app.db.models.cognitive_report import CognitiveReport, ReportType
from app.db.models.error_classification import ErrorClassification
from app.db.models.exam import Exam
from app.db.models.exam_result import ExamResult
from app.services.ollama_client import OllamaClient, parse_llm_json
from app.workers.prompts.report import build_report_prompt

logger = structlog.get_logger(__name__)


def _get_sync_session() -> Session:
    """Create a synchronous DB session for Celery tasks."""
    engine = create_engine(settings.DATABASE_URL_SYNC, pool_pre_ping=True)
    return Session(engine)


@celery_app.task(
    name="generate_report",
    bind=True,
    max_retries=2,
    default_retry_delay=30,
    autoretry_for=(Exception,),
    retry_backoff=True,
)
def generate_report_task(self, exam_id: str) -> dict:
    """Aggregate exam results and generate a cognitive report via Ollama."""
    session = _get_sync_session()
    try:
        exam = session.execute(
            select(Exam).where(Exam.id == exam_id)
        ).scalar_one_or_none()

        if not exam:
            logger.error("generate_report_exam_not_found", exam_id=exam_id)
            return {"error": "Exam not found"}

        # Gather results
        results = session.execute(
            select(ExamResult)
            .options(
                joinedload(ExamResult.student),
                joinedload(ExamResult.error_classifications),
            )
            .where(ExamResult.exam_id == exam_id)
        ).unique().scalars().all()

        # Build analysis data for the prompt
        analyzed = []
        for er in results:
            student_name = er.student.full_name if er.student else "N/A"
            errors = [
                {"categoria": ec.category.value, "explicacao": ec.explanation}
                for ec in er.error_classifications
            ]
            analyzed.append({
                "aluno": student_name,
                "nota": float(er.score) if er.score else None,
                "erros": errors,
            })

        prompt = build_report_prompt(analyzed)
        client = OllamaClient()
        raw_response = client.generate(prompt, temperature=0.2)
        response_text = raw_response.get("response", "")

        parsed = parse_llm_json(response_text)

        # Save cognitive report
        report = CognitiveReport(
            school_id=exam.school_id,
            exam_id=exam.id,
            class_id=exam.class_id,
            report_type=ReportType.EXAM,
            strengths=parsed.get("pontos_fortes", ""),
            weaknesses=parsed.get("pontos_fracos", ""),
            suggestions=parsed.get("sugestoes_reforco", ""),
            highlights={"destaques_alunos": parsed.get("destaques_alunos", [])},
            raw_llm_response=raw_response,
        )
        session.add(report)
        session.commit()

        logger.info("generate_report_completed", exam_id=exam_id, report_id=str(report.id))
        return parsed

    except Exception as exc:
        session.rollback()
        logger.error("generate_report_error", exam_id=exam_id, error=str(exc))
        raise
    finally:
        session.close()
