"""Task: main pipeline to process an uploaded exam."""

import csv
import io
import traceback
from datetime import datetime, timezone

import structlog
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models.error_classification import ErrorClassification, ErrorCategory
from app.db.models.exam import Exam, ExamStatus
from app.db.models.exam_result import ExamResult
from app.db.models.reinforcement_task import ReinforcementTask
from app.db.models.student import Student
from app.services.ollama_client import OllamaClient, parse_llm_json
from app.workers.celery_app import celery_app
from app.workers.prompts.classification import build_classification_prompt
from app.workers.prompts.reinforcement import build_reinforcement_prompt

logger = structlog.get_logger(__name__)


def _get_sync_session() -> Session:
    """Create a synchronous DB session for Celery tasks."""
    engine = create_engine(settings.DATABASE_URL_SYNC, pool_pre_ping=True)
    return Session(engine)


def _extract_text_from_file(file_path: str, file_type: str) -> str:
    """Extract text content from the uploaded file."""
    if file_type == "pdf":
        try:
            import pdfplumber

            with pdfplumber.open(file_path) as pdf:
                return "\n".join(page.extract_text() or "" for page in pdf.pages)
        except Exception as exc:
            logger.error("pdf_extraction_error", error=str(exc))
            raise

    elif file_type == "image":
        try:
            from PIL import Image
            import pytesseract

            image = Image.open(file_path)
            return pytesseract.image_to_string(image, lang="por")
        except Exception as exc:
            logger.error("ocr_extraction_error", error=str(exc))
            raise

    elif file_type == "csv":
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()

    return ""


def _parse_csv_answers(csv_text: str) -> list[dict]:
    """Parse a CSV with columns: aluno, resposta, [nota].

    Returns a list of dicts with 'aluno', 'resposta', 'nota'.
    """
    reader = csv.DictReader(io.StringIO(csv_text))
    answers = []
    for row in reader:
        answers.append({
            "aluno": row.get("aluno", "").strip(),
            "resposta": row.get("resposta", "").strip(),
            "nota": row.get("nota", ""),
        })
    return answers


# Category name mapping from Portuguese LLM output to DB enum values
CATEGORY_MAP = {
    "conceitual": ErrorCategory.CONCEITUAL,
    "cálculo/operacional": ErrorCategory.CALCULO_OPERACIONAL,
    "calculo_operacional": ErrorCategory.CALCULO_OPERACIONAL,
    "cálculo operacional": ErrorCategory.CALCULO_OPERACIONAL,
    "interpretação/leitura": ErrorCategory.INTERPRETACAO_LEITURA,
    "interpretacao_leitura": ErrorCategory.INTERPRETACAO_LEITURA,
    "interpretação leitura": ErrorCategory.INTERPRETACAO_LEITURA,
    "desatenção": ErrorCategory.DESATENCAO,
    "desatencao": ErrorCategory.DESATENCAO,
    "correto": ErrorCategory.CORRETO,
}


@celery_app.task(
    name="process_exam",
    bind=True,
    max_retries=2,
    default_retry_delay=30,
    autoretry_for=(Exception,),
    retry_backoff=True,
)
def process_exam_task(self, exam_id: str) -> dict:
    """Main pipeline: extract content, classify errors, generate reinforcement.

    Steps:
      1. Update status → processing
      2. Read file from storage
      3. Extract content (PDF/Image/CSV)
      4. Parse individual student answers
      5. For each student answer: classify error via Ollama
      6. For each student with errors: generate reinforcement via Ollama
      7. Generate cognitive report
      8. Update status → completed
    """
    session = _get_sync_session()
    ollama = OllamaClient()

    try:
        # 1. Load exam and mark as processing
        exam = session.execute(
            select(Exam).where(Exam.id == exam_id)
        ).scalar_one_or_none()

        if not exam:
            logger.error("process_exam_not_found", exam_id=exam_id)
            return {"error": "Exam not found"}

        # Idempotency check
        if exam.status == ExamStatus.COMPLETED:
            logger.info("process_exam_already_completed", exam_id=exam_id)
            return {"status": "already_completed"}

        exam.status = ExamStatus.PROCESSING
        session.commit()

        # 2-3. Extract content
        raw_text = _extract_text_from_file(exam.file_path, exam.file_type.value)
        logger.info("file_extracted", exam_id=exam_id, text_length=len(raw_text))

        # 4. Parse answers
        if exam.file_type.value == "csv":
            answers = _parse_csv_answers(raw_text)
        else:
            # For PDF/image, treat entire content as a single answer block
            answers = [{"aluno": "geral", "resposta": raw_text, "nota": ""}]

        # Get students for this class
        students = session.execute(
            select(Student).where(Student.class_id == exam.class_id)
        ).scalars().all()
        student_map = {s.full_name.lower().strip(): s for s in students}

        processed_results = []

        for answer in answers:
            student_name = answer["aluno"].lower().strip()
            student = student_map.get(student_name)

            if not student and students:
                # If we can't match by name, use the first student as fallback for non-CSV
                if exam.file_type.value != "csv":
                    student = students[0] if students else None
                else:
                    continue

            if not student:
                continue

            # Create exam result
            score = None
            if answer.get("nota"):
                try:
                    score = float(answer["nota"])
                except (ValueError, TypeError):
                    pass

            exam_result = ExamResult(
                exam_id=exam.id,
                student_id=student.id,
                school_id=exam.school_id,
                raw_answer=answer["resposta"],
                score=score,
            )
            session.add(exam_result)
            session.flush()

            # 5. Classify error
            try:
                prompt = build_classification_prompt(exam.subject, answer["resposta"])
                raw_response = ollama.generate(prompt, temperature=0.2)
                response_text = raw_response.get("response", "")
                parsed = parse_llm_json(response_text)

                raw_category = parsed.get("categoria", "").lower().strip()
                category = CATEGORY_MAP.get(raw_category, ErrorCategory.DESATENCAO)

                classification = ErrorClassification(
                    exam_result_id=exam_result.id,
                    category=category,
                    explanation=parsed.get("explicacao", "Sem explicação"),
                    raw_llm_response=raw_response,
                )
                session.add(classification)
                session.flush()

                # 6. Generate reinforcement for non-correct answers
                if category != ErrorCategory.CORRETO:
                    try:
                        reinf_prompt = build_reinforcement_prompt(category.value)
                        reinf_response = ollama.generate(reinf_prompt, temperature=0.6)
                        reinf_text = reinf_response.get("response", "")
                        reinf_parsed = parse_llm_json(reinf_text)

                        task = ReinforcementTask(
                            exam_result_id=exam_result.id,
                            student_id=student.id,
                            error_category=category.value,
                            exercises=reinf_parsed.get("exercicios", []),
                            raw_llm_response=reinf_response,
                        )
                        session.add(task)
                    except Exception as exc:
                        logger.error(
                            "reinforcement_generation_error",
                            exam_result_id=str(exam_result.id),
                            error=str(exc),
                        )

                processed_results.append({
                    "student": student.full_name,
                    "category": category.value,
                })

            except Exception as exc:
                logger.error(
                    "classification_error",
                    exam_result_id=str(exam_result.id),
                    error=str(exc),
                )

        session.commit()

        # 7. Generate cognitive report (fire and forget via separate task)
        try:
            from app.workers.tasks.generate_report import generate_report_task
            generate_report_task.delay(str(exam.id))
        except Exception:
            pass

        # 8. Mark completed
        exam.status = ExamStatus.COMPLETED
        exam.processed_at = datetime.now(timezone.utc)
        session.commit()

        logger.info(
            "process_exam_completed",
            exam_id=exam_id,
            results_count=len(processed_results),
        )

        return {"status": "completed", "results": processed_results}

    except Exception as exc:
        # Mark exam as error
        try:
            exam = session.execute(
                select(Exam).where(Exam.id == exam_id)
            ).scalar_one_or_none()
            if exam:
                exam.status = ExamStatus.ERROR
                session.commit()
        except Exception:
            session.rollback()

        logger.error(
            "process_exam_error",
            exam_id=exam_id,
            error=str(exc),
            traceback=traceback.format_exc(),
        )
        raise
    finally:
        session.close()
