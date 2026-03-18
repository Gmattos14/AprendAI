"""Access policy helpers for role-based and subject-based restrictions."""

import unicodedata
from typing import Any


def normalize_subject(subject: str | None) -> str | None:
    if not subject:
        return None
    normalized = unicodedata.normalize("NFKD", subject)
    ascii_only = normalized.encode("ascii", "ignore").decode("ascii")
    collapsed = "_".join(ascii_only.lower().replace("-", " ").split())
    return collapsed or None


def user_is_professor(user: Any) -> bool:
    return getattr(user.role, "value", None) == "professor"


def subject_matches_user_designation(user: Any, subject: str | None) -> bool:
    if not user_is_professor(user):
        return True

    designated = normalize_subject(getattr(user, "designated_subject", None))
    target = normalize_subject(subject)

    return bool(designated and target and designated == target)


def can_create_or_edit_subject(user: Any, subject: str | None) -> bool:
    return subject_matches_user_designation(user, subject)


def can_access_class(user: Any, classe: Any) -> bool:
    if not user_is_professor(user):
        return True

    same_teacher = getattr(classe, "teacher_id", None) == getattr(user, "id", None)
    return same_teacher and subject_matches_user_designation(user, getattr(classe, "subject", None))


def can_access_exam(user: Any, exam: Any) -> bool:
    if not user_is_professor(user):
        return True

    same_teacher = getattr(exam, "teacher_id", None) == getattr(user, "id", None)
    return same_teacher and subject_matches_user_designation(user, getattr(exam, "subject", None))
