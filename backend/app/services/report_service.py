"""Report service — queries for exam, student, and class reports."""

import uuid
from collections import Counter
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.core.exceptions import (
    ClassNotFoundError,
    ExamNotFoundError,
    ForbiddenError,
    StudentNotFoundError,
)
from app.db.models.classe import Classe
from app.db.models.cognitive_report import CognitiveReport, ReportType
from app.db.models.error_classification import ErrorClassification
from app.db.models.exam import Exam
from app.db.models.exam_result import ExamResult
from app.db.models.reinforcement_task import ReinforcementTask
from app.db.models.student import Student
from app.db.models.user import User
from app.schemas.report import (
    AggregatedReport,
    ClassInfo,
    ClassReportResponse,
    CognitiveMap,
    ErrorDistribution,
    ErrorHistoryItem,
    ExamInfo,
    ExamReportResponse,
    Exercise,
    PerformancePoint,
    ReinforcementTaskItem,
    StudentInfo,
    StudentReportResponse,
    StudentSummary,
)
from app.services.access_policy import can_access_class, can_access_exam


def _build_error_distribution(classifications: list[ErrorClassification]) -> ErrorDistribution:
    """Aggregate error classifications into a distribution."""
    counts: Counter[str] = Counter()
    for c in classifications:
        counts[c.category.value] += 1
    return ErrorDistribution(
        conceitual=counts.get("conceitual", 0),
        calculo_operacional=counts.get("calculo_operacional", 0),
        interpretacao_leitura=counts.get("interpretacao_leitura", 0),
        desatencao=counts.get("desatencao", 0),
        correto=counts.get("correto", 0),
    )


async def get_exam_report(
    db: AsyncSession,
    exam_id: uuid.UUID,
    user: User,
) -> ExamReportResponse:
    """Build a full exam report with error distribution and student summaries."""
    # Fetch exam with class
    result = await db.execute(
        select(Exam)
        .options(joinedload(Exam.classe))
        .where(Exam.id == exam_id, Exam.school_id == user.school_id)
    )
    exam = result.unique().scalar_one_or_none()
    if not exam:
        raise ExamNotFoundError(str(exam_id))
    if not can_access_exam(user, exam):
        raise ForbiddenError("Professor sem acesso a esta prova")

    # Fetch class roster to always expose students in exam detail views.
    students_result = await db.execute(
        select(Student).where(Student.class_id == exam.class_id, Student.school_id == user.school_id)
    )
    class_students = students_result.scalars().all()

    # Fetch results with students and classifications
    results = await db.execute(
        select(ExamResult)
        .options(
            joinedload(ExamResult.student),
            joinedload(ExamResult.error_classifications),
        )
        .where(ExamResult.exam_id == exam_id)
    )
    exam_results = results.unique().scalars().all()

    result_by_student: dict[uuid.UUID, ExamResult] = {}
    for er in exam_results:
        # Keep latest row if duplicates exist for the same exam/student pair.
        current = result_by_student.get(er.student_id)
        if current is None or er.created_at > current.created_at:
            result_by_student[er.student_id] = er

    # Build error distribution
    all_classifications: list[ErrorClassification] = []
    students_summary: list[StudentSummary] = []

    for er in exam_results:
        all_classifications.extend(er.error_classifications)

    for student in class_students:
        er = result_by_student.get(student.id)
        if not er:
            students_summary.append(
                StudentSummary(
                    student_id=student.id,
                    student_name=student.full_name,
                    score=None,
                    main_error_category=None,
                    error_count=0,
                )
            )
            continue

        # Determine main error category
        cat_counter: Counter[str] = Counter()
        for ec in er.error_classifications:
            if ec.category.value != "correto":
                cat_counter[ec.category.value] += 1
        main_cat = cat_counter.most_common(1)[0][0] if cat_counter else None

        students_summary.append(
            StudentSummary(
                student_id=student.id,
                student_name=student.full_name,
                score=er.score,
                main_error_category=main_cat,
                error_count=sum(cat_counter.values()),
            )
        )

    # Average score
    scores = [er.score for er in exam_results if er.score is not None]
    avg_score = sum(scores) / len(scores) if scores else None

    return ExamReportResponse(
        exam=ExamInfo(
            id=exam.id,
            title=exam.title,
            class_name=exam.classe.name if exam.classe else "",
            subject=exam.subject,
            total_students=len(class_students),
            average_score=avg_score,
        ),
        error_distribution=_build_error_distribution(all_classifications),
        students_summary=students_summary,
    )


async def get_student_report(
    db: AsyncSession,
    student_id: uuid.UUID,
    user: User,
    exam_id: uuid.UUID | None = None,
) -> StudentReportResponse:
    """Build a cognitive map report for a specific student."""
    # Fetch student with class
    result = await db.execute(
        select(Student)
        .options(joinedload(Student.classe))
        .where(Student.id == student_id, Student.school_id == user.school_id)
    )
    student = result.unique().scalar_one_or_none()
    if not student:
        raise StudentNotFoundError(str(student_id))
    if student.classe and not can_access_class(user, student.classe):
        raise ForbiddenError("Professor sem acesso a esta turma")

    # Fetch exam results
    query = (
        select(ExamResult)
        .options(
            joinedload(ExamResult.exam),
            joinedload(ExamResult.error_classifications),
            joinedload(ExamResult.reinforcement_tasks),
        )
        .where(ExamResult.student_id == student_id)
    )
    if exam_id:
        query = query.where(ExamResult.exam_id == exam_id)

    results = await db.execute(query)
    exam_results = results.unique().scalars().all()

    # Build cognitive map
    error_history: list[ErrorHistoryItem] = []
    all_categories: Counter[str] = Counter()
    reinforcement_items: list[ReinforcementTaskItem] = []

    for er in exam_results:
        for ec in er.error_classifications:
            all_categories[ec.category.value] += 1
            error_history.append(
                ErrorHistoryItem(
                    exam_title=er.exam.title if er.exam else "",
                    date=er.created_at.strftime("%Y-%m-%d"),
                    category=ec.category.value,
                    explanation=ec.explanation,
                )
            )

        for rt in er.reinforcement_tasks:
            exercises_data = rt.exercises if isinstance(rt.exercises, list) else rt.exercises.get("exercicios", [])
            reinforcement_items.append(
                ReinforcementTaskItem(
                    id=rt.id,
                    target_category=rt.error_category,
                    exercises=[Exercise(**ex) for ex in exercises_data],
                )
            )

    # Determine strengths/weaknesses
    strengths = [cat for cat, count in all_categories.items() if cat == "correto"]
    weaknesses = [
        cat
        for cat, count in all_categories.most_common()
        if cat != "correto" and count > 0
    ]

    return StudentReportResponse(
        student=StudentInfo(
            id=student.id,
            full_name=student.full_name,
            class_name=student.classe.name if student.classe else "",
        ),
        cognitive_map=CognitiveMap(
            strengths=strengths,
            weaknesses=weaknesses,
            error_history=error_history,
        ),
        reinforcement_tasks=reinforcement_items,
    )


async def get_class_report(
    db: AsyncSession,
    class_id: uuid.UUID,
    user: User,
) -> ClassReportResponse:
    """Build an aggregated report for a class."""
    # Fetch class
    result = await db.execute(
        select(Classe).where(Classe.id == class_id, Classe.school_id == user.school_id)
    )
    classe = result.scalar_one_or_none()
    if not classe:
        raise ClassNotFoundError(str(class_id))
    if not can_access_class(user, classe):
        raise ForbiddenError("Professor sem acesso a esta turma")

    # Count students
    student_count_result = await db.execute(
        select(func.count()).where(Student.class_id == class_id)
    )
    student_count = student_count_result.scalar() or 0

    # Fetch all exam results for the class
    results = await db.execute(
        select(ExamResult)
        .options(
            joinedload(ExamResult.exam),
            joinedload(ExamResult.error_classifications),
        )
        .join(Exam, ExamResult.exam_id == Exam.id)
        .where(Exam.class_id == class_id, Exam.school_id == user.school_id)
    )
    exam_results = results.unique().scalars().all()

    # Build error distribution
    all_classifications: list[ErrorClassification] = []
    for er in exam_results:
        all_classifications.extend(er.error_classifications)

    # Performance over time
    exam_scores: dict[uuid.UUID, list] = {}
    for er in exam_results:
        if er.exam_id not in exam_scores:
            exam_scores[er.exam_id] = {
                "title": er.exam.title if er.exam else "",
                "date": er.exam.uploaded_at.strftime("%Y-%m-%d") if er.exam else "",
                "scores": [],
            }
        if er.score is not None:
            exam_scores[er.exam_id]["scores"].append(er.score)

    performance = [
        PerformancePoint(
            exam_title=data["title"],
            date=data["date"],
            avg_score=(
                sum(data["scores"]) / len(data["scores"]) if data["scores"] else None
            ),
        )
        for data in exam_scores.values()
    ]

    # Fetch cognitive report if available
    cog_result = await db.execute(
        select(CognitiveReport).where(
            CognitiveReport.class_id == class_id,
            CognitiveReport.report_type == ReportType.CLASS,
            CognitiveReport.school_id == user.school_id,
        )
        .order_by(CognitiveReport.created_at.desc())
        .limit(1)
    )
    cog_report = cog_result.scalar_one_or_none()

    aggregated = AggregatedReport()
    if cog_report:
        aggregated = AggregatedReport(
            pontos_fortes=cog_report.strengths or "",
            pontos_fracos=cog_report.weaknesses or "",
            sugestoes_reforco=cog_report.suggestions or "",
            destaques_alunos=(
                cog_report.highlights.get("destaques_alunos", [])
                if cog_report.highlights
                else []
            ),
        )

    return ClassReportResponse(
        class_info=ClassInfo(
            id=classe.id,
            name=classe.name,
            subject=classe.subject,
            student_count=student_count,
        ),
        aggregated_report=aggregated,
        error_distribution=_build_error_distribution(all_classifications),
        performance_over_time=performance,
    )
