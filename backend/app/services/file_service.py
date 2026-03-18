"""File service — upload validation and storage."""

import os
import re
import uuid

from app.core.config import settings
from app.core.exceptions import FileTooLargeError, InvalidFileTypeError

# Allowed MIME types → file_type mapping
ALLOWED_MIME_TYPES: dict[str, str] = {
    "application/pdf": "pdf",
    "image/png": "image",
    "image/jpeg": "image",
    "text/csv": "csv",
}

MAX_FILE_SIZE = settings.MAX_FILE_SIZE_MB * 1024 * 1024  # bytes


def _sanitize_filename(filename: str) -> str:
    """Remove unsafe characters from a filename."""
    name = os.path.basename(filename)
    name = re.sub(r"[^\w.\-]", "_", name)
    return name


def validate_file(content_type: str | None, file_size: int) -> str:
    """Validate MIME type and size. Returns the normalized file_type string."""
    if content_type not in ALLOWED_MIME_TYPES:
        raise InvalidFileTypeError()
    if file_size > MAX_FILE_SIZE:
        raise FileTooLargeError()
    return ALLOWED_MIME_TYPES[content_type]


async def save_file(
    file_content: bytes,
    filename: str,
    school_id: uuid.UUID,
    exam_id: uuid.UUID,
) -> str:
    """Persist the uploaded file and return its storage path."""
    safe_name = _sanitize_filename(filename)
    directory = os.path.join(settings.STORAGE_PATH, str(school_id), str(exam_id))
    os.makedirs(directory, exist_ok=True)

    file_path = os.path.join(directory, safe_name)
    with open(file_path, "wb") as f:
        f.write(file_content)

    return file_path
