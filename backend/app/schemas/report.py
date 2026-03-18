"""Report schemas."""

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


# --- Exam Report ---

class StudentSummary(BaseModel):
    student_id: uuid.UUID
    student_name: str
    score: Decimal | None = None
    main_error_category: str | None = None
    error_count: int = 0


class ErrorDistribution(BaseModel):
    conceitual: int = 0
    calculo_operacional: int = 0
    interpretacao_leitura: int = 0
    desatencao: int = 0
    correto: int = 0


class ExamInfo(BaseModel):
    id: uuid.UUID
    title: str
    class_name: str
    subject: str
    total_students: int
    average_score: Decimal | None = None


class ExamReportResponse(BaseModel):
    exam: ExamInfo
    error_distribution: ErrorDistribution
    students_summary: list[StudentSummary]


# --- Student Report ---

class ErrorHistoryItem(BaseModel):
    exam_title: str
    date: str
    category: str
    explanation: str


class CognitiveMap(BaseModel):
    strengths: list[str] = []
    weaknesses: list[str] = []
    error_history: list[ErrorHistoryItem] = []


class Exercise(BaseModel):
    enunciado: str
    dica: str = ""
    tipo: str = ""


class ReinforcementTaskItem(BaseModel):
    id: uuid.UUID
    target_category: str
    exercises: list[Exercise] = []


class StudentInfo(BaseModel):
    id: uuid.UUID
    full_name: str
    class_name: str


class StudentReportResponse(BaseModel):
    student: StudentInfo
    cognitive_map: CognitiveMap
    reinforcement_tasks: list[ReinforcementTaskItem] = []


# --- Class Report ---

class ClassInfo(BaseModel):
    id: uuid.UUID
    name: str
    subject: str
    student_count: int


class AggregatedReport(BaseModel):
    pontos_fortes: str = ""
    pontos_fracos: str = ""
    sugestoes_reforco: str = ""
    destaques_alunos: list[str] = []


class PerformancePoint(BaseModel):
    exam_title: str
    date: str
    avg_score: Decimal | None = None


class ClassReportResponse(BaseModel):
    class_info: ClassInfo
    aggregated_report: AggregatedReport
    error_distribution: ErrorDistribution
    performance_over_time: list[PerformancePoint] = []


# --- Health ---

class HealthResponse(BaseModel):
    status: str
    db: str
    redis: str
    ollama: str
    version: str
