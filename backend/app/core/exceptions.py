"""Custom HTTP exceptions with structured error responses."""

from fastapi import HTTPException, status


class AppException(HTTPException):
    """Base application exception with a machine-readable error code."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        params: dict | None = None,
    ) -> None:
        detail = {"code": code, "message": message}
        if params:
            detail["params"] = params
        super().__init__(status_code=status_code, detail=detail)


# --- 400 Bad Request --------------------------------------------------------

class InvalidFileTypeError(AppException):
    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="INVALID_FILE_TYPE",
            message="Tipo de arquivo não suportado",
        )


class FileTooLargeError(AppException):
    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="FILE_TOO_LARGE",
            message="Arquivo excede 10MB",
        )


class InvalidPasswordError(AppException):
    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="INVALID_PASSWORD",
            message="Senha deve ter no mínimo 8 caracteres e pelo menos 1 número",
        )


# --- 401 Unauthorized -------------------------------------------------------

class InvalidCredentialsError(AppException):
    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="INVALID_CREDENTIALS",
            message="Email ou senha incorretos",
        )


class TokenExpiredError(AppException):
    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            code="TOKEN_EXPIRED",
            message="JWT expirado",
        )


# --- 403 Forbidden ----------------------------------------------------------

class ForbiddenError(AppException):
    def __init__(self, message: str = "Sem permissão para este recurso") -> None:
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            code="FORBIDDEN",
            message=message,
        )


class PublicSignupDisabledError(AppException):
    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            code="PUBLIC_SIGNUP_DISABLED",
            message="Criação pública de conta desativada",
        )


# --- 404 Not Found ----------------------------------------------------------

class ExamNotFoundError(AppException):
    def __init__(self, exam_id: str | None = None) -> None:
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            code="EXAM_NOT_FOUND",
            message="Prova não encontrada",
            params={"exam_id": exam_id} if exam_id else None,
        )


class StudentNotFoundError(AppException):
    def __init__(self, student_id: str | None = None) -> None:
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            code="STUDENT_NOT_FOUND",
            message="Aluno não encontrado",
            params={"student_id": student_id} if student_id else None,
        )


class ClassNotFoundError(AppException):
    def __init__(self, class_id: str | None = None) -> None:
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            code="CLASS_NOT_FOUND",
            message="Turma não encontrada",
            params={"class_id": class_id} if class_id else None,
        )


class UserNotFoundError(AppException):
    def __init__(self, user_id: str | None = None) -> None:
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            code="USER_NOT_FOUND",
            message="Usuário não encontrado",
            params={"user_id": user_id} if user_id else None,
        )


# --- 409 Conflict ------------------------------------------------------------

class EmailAlreadyExistsError(AppException):
    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            code="EMAIL_ALREADY_EXISTS",
            message="Email já cadastrado",
        )


# --- 500 Internal Server Error -----------------------------------------------

class AIProcessingError(AppException):
    def __init__(self, message: str = "Falha na chamada ao Ollama") -> None:
        super().__init__(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="AI_PROCESSING_ERROR",
            message=message,
        )


class InternalError(AppException):
    def __init__(self, message: str = "Erro genérico do servidor") -> None:
        super().__init__(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="INTERNAL_ERROR",
            message=message,
        )
