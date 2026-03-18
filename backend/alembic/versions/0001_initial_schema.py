"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-03-04 00:00:00.000000
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect as sa_inspect
from sqlalchemy.dialects.postgresql import UUID, JSONB

# revision identifiers, used by Alembic.
revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def _existing(bind) -> tuple[set, set]:
    """Return (existing_tables, existing_indexes) from current schema."""
    insp = sa_inspect(bind)
    existing_tables = set(insp.get_table_names())
    existing_indexes: set[str] = set()
    for tname in existing_tables:
        for idx in insp.get_indexes(tname):
            existing_indexes.add(idx["name"])
    return existing_tables, existing_indexes


def _idx(name: str, table: str, cols: list, eidx: set, **kw) -> None:
    if name not in eidx:
        op.create_index(name, table, cols, **kw)


def upgrade() -> None:
    bind = op.get_bind()
    tables, indexes = _existing(bind)

    # -------------------------------------------------------------------------
    # ENUMs — checkfirst=True handles pre-existing types safely
    # -------------------------------------------------------------------------
    sa.Enum("professor", "coordenador", name="user_role").create(bind, checkfirst=True)
    sa.Enum("pdf", "image", "csv", name="file_type").create(bind, checkfirst=True)
    sa.Enum("pending", "processing", "completed", "error", name="exam_status").create(bind, checkfirst=True)
    sa.Enum(
        "conceitual", "calculo_operacional", "interpretacao_leitura", "desatencao", "correto",
        name="error_category",
    ).create(bind, checkfirst=True)
    sa.Enum("student", "class", "exam", name="report_type").create(bind, checkfirst=True)

    # -------------------------------------------------------------------------
    # schools
    # -------------------------------------------------------------------------
    if "schools" not in tables:
        op.create_table(
            "schools",
            sa.Column("id", UUID(as_uuid=True), primary_key=True),
            sa.Column("name", sa.String(255), nullable=False),
            sa.Column("slug", sa.String(100), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
            sa.UniqueConstraint("slug", name="uq_schools_slug"),
        )

    # -------------------------------------------------------------------------
    # users
    # -------------------------------------------------------------------------
    if "users" not in tables:
        op.create_table(
            "users",
            sa.Column("id", UUID(as_uuid=True), primary_key=True),
            sa.Column("school_id", UUID(as_uuid=True), sa.ForeignKey("schools.id", ondelete="CASCADE"), nullable=False),
            sa.Column("email", sa.String(255), nullable=False),
            sa.Column("hashed_password", sa.String(255), nullable=False),
            sa.Column("full_name", sa.String(255), nullable=False),
            sa.Column("role", sa.Enum(name="user_role", create_type=False), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
            sa.UniqueConstraint("email", name="uq_users_email"),
        )
    _idx("ix_users_school_id", "users", ["school_id"], indexes)
    _idx("ix_users_email", "users", ["email"], indexes)

    # -------------------------------------------------------------------------
    # classes
    # -------------------------------------------------------------------------
    if "classes" not in tables:
        op.create_table(
            "classes",
            sa.Column("id", UUID(as_uuid=True), primary_key=True),
            sa.Column("school_id", UUID(as_uuid=True), sa.ForeignKey("schools.id", ondelete="CASCADE"), nullable=False),
            sa.Column("name", sa.String(100), nullable=False),
            sa.Column("subject", sa.String(100), nullable=False),
            sa.Column("teacher_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        )
    _idx("ix_classes_school_id", "classes", ["school_id"], indexes)
    _idx("ix_classes_teacher_id", "classes", ["teacher_id"], indexes)

    # -------------------------------------------------------------------------
    # students
    # -------------------------------------------------------------------------
    if "students" not in tables:
        op.create_table(
            "students",
            sa.Column("id", UUID(as_uuid=True), primary_key=True),
            sa.Column("school_id", UUID(as_uuid=True), sa.ForeignKey("schools.id", ondelete="CASCADE"), nullable=False),
            sa.Column("class_id", UUID(as_uuid=True), sa.ForeignKey("classes.id", ondelete="CASCADE"), nullable=False),
            sa.Column("full_name", sa.String(255), nullable=False),
            sa.Column("enrollment_code", sa.String(50), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        )
    _idx("ix_students_school_id", "students", ["school_id"], indexes)
    _idx("ix_students_class_id", "students", ["class_id"], indexes)

    # -------------------------------------------------------------------------
    # exams
    # -------------------------------------------------------------------------
    if "exams" not in tables:
        op.create_table(
            "exams",
            sa.Column("id", UUID(as_uuid=True), primary_key=True),
            sa.Column("school_id", UUID(as_uuid=True), sa.ForeignKey("schools.id", ondelete="CASCADE"), nullable=False),
            sa.Column("class_id", UUID(as_uuid=True), sa.ForeignKey("classes.id", ondelete="CASCADE"), nullable=False),
            sa.Column("teacher_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("title", sa.String(255), nullable=False),
            sa.Column("subject", sa.String(100), nullable=False),
            sa.Column("file_path", sa.String(500), nullable=False),
            sa.Column("file_type", sa.Enum(name="file_type", create_type=False), nullable=False),
            sa.Column(
                "status",
                sa.Enum(name="exam_status", create_type=False),
                nullable=False,
                server_default="pending",
            ),
            sa.Column("uploaded_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
            sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        )
    _idx("ix_exams_school_id", "exams", ["school_id"], indexes)
    _idx("ix_exams_class_id", "exams", ["class_id"], indexes)
    _idx("ix_exams_teacher_id", "exams", ["teacher_id"], indexes)
    _idx("ix_exams_status", "exams", ["status"], indexes)

    # -------------------------------------------------------------------------
    # exam_results
    # -------------------------------------------------------------------------
    if "exam_results" not in tables:
        op.create_table(
            "exam_results",
            sa.Column("id", UUID(as_uuid=True), primary_key=True),
            sa.Column("exam_id", UUID(as_uuid=True), sa.ForeignKey("exams.id", ondelete="CASCADE"), nullable=False),
            sa.Column("student_id", UUID(as_uuid=True), sa.ForeignKey("students.id", ondelete="CASCADE"), nullable=False),
            sa.Column("school_id", UUID(as_uuid=True), sa.ForeignKey("schools.id", ondelete="CASCADE"), nullable=False),
            sa.Column("raw_answer", sa.Text(), nullable=True),
            sa.Column("score", sa.Numeric(5, 2), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        )
    _idx("ix_exam_results_exam_id", "exam_results", ["exam_id"], indexes)
    _idx("ix_exam_results_student_id", "exam_results", ["student_id"], indexes)
    _idx("ix_exam_results_school_id", "exam_results", ["school_id"], indexes)

    # -------------------------------------------------------------------------
    # error_classifications
    # -------------------------------------------------------------------------
    if "error_classifications" not in tables:
        op.create_table(
            "error_classifications",
            sa.Column("id", UUID(as_uuid=True), primary_key=True),
            sa.Column(
                "exam_result_id",
                UUID(as_uuid=True),
                sa.ForeignKey("exam_results.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("category", sa.Enum(name="error_category", create_type=False), nullable=False),
            sa.Column("explanation", sa.Text(), nullable=False),
            sa.Column("question_number", sa.Integer(), nullable=True),
            sa.Column("confidence", sa.Numeric(3, 2), nullable=True),
            sa.Column("raw_llm_response", JSONB(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        )
    _idx("ix_error_classifications_exam_result_id", "error_classifications", ["exam_result_id"], indexes)
    _idx("ix_error_classifications_category", "error_classifications", ["category"], indexes)

    # -------------------------------------------------------------------------
    # reinforcement_tasks
    # -------------------------------------------------------------------------
    if "reinforcement_tasks" not in tables:
        op.create_table(
            "reinforcement_tasks",
            sa.Column("id", UUID(as_uuid=True), primary_key=True),
            sa.Column(
                "exam_result_id",
                UUID(as_uuid=True),
                sa.ForeignKey("exam_results.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("student_id", UUID(as_uuid=True), sa.ForeignKey("students.id", ondelete="CASCADE"), nullable=False),
            sa.Column("error_category", sa.String(50), nullable=False),
            sa.Column("exercises", JSONB(), nullable=False),
            sa.Column("raw_llm_response", JSONB(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        )
    _idx("ix_reinforcement_tasks_exam_result_id", "reinforcement_tasks", ["exam_result_id"], indexes)
    _idx("ix_reinforcement_tasks_student_id", "reinforcement_tasks", ["student_id"], indexes)

    # -------------------------------------------------------------------------
    # cognitive_reports
    # -------------------------------------------------------------------------
    if "cognitive_reports" not in tables:
        op.create_table(
            "cognitive_reports",
            sa.Column("id", UUID(as_uuid=True), primary_key=True),
            sa.Column("school_id", UUID(as_uuid=True), sa.ForeignKey("schools.id", ondelete="CASCADE"), nullable=False),
            sa.Column("exam_id", UUID(as_uuid=True), sa.ForeignKey("exams.id", ondelete="SET NULL"), nullable=True),
            sa.Column("class_id", UUID(as_uuid=True), sa.ForeignKey("classes.id", ondelete="SET NULL"), nullable=True),
            sa.Column("student_id", UUID(as_uuid=True), sa.ForeignKey("students.id", ondelete="SET NULL"), nullable=True),
            sa.Column("report_type", sa.Enum(name="report_type", create_type=False), nullable=False),
            sa.Column("strengths", sa.Text(), nullable=True),
            sa.Column("weaknesses", sa.Text(), nullable=True),
            sa.Column("suggestions", sa.Text(), nullable=True),
            sa.Column("highlights", JSONB(), nullable=True),
            sa.Column("raw_llm_response", JSONB(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        )
    _idx("ix_cognitive_reports_school_id", "cognitive_reports", ["school_id"], indexes)
    _idx("ix_cognitive_reports_exam_id", "cognitive_reports", ["exam_id"], indexes)
    _idx("ix_cognitive_reports_class_id", "cognitive_reports", ["class_id"], indexes)
    _idx("ix_cognitive_reports_student_id", "cognitive_reports", ["student_id"], indexes)
    _idx("ix_cognitive_reports_report_type", "cognitive_reports", ["report_type"], indexes)


def downgrade() -> None:
    # Drop tables in reverse FK dependency order
    op.drop_table("cognitive_reports")
    op.drop_table("reinforcement_tasks")
    op.drop_table("error_classifications")
    op.drop_table("exam_results")
    op.drop_table("exams")
    op.drop_table("students")
    op.drop_table("classes")
    op.drop_table("users")
    op.drop_table("schools")

    # Drop ENUMs
    op.execute("DROP TYPE IF EXISTS report_type")
    op.execute("DROP TYPE IF EXISTS error_category")
    op.execute("DROP TYPE IF EXISTS exam_status")
    op.execute("DROP TYPE IF EXISTS file_type")
    op.execute("DROP TYPE IF EXISTS user_role")

