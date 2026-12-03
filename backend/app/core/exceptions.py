class AppError(Exception):
    """Base exception for all predictable domain errors."""

    def __init__(self, message: str, status_code: int = 500, error_code: str = "INTERNAL_ERROR"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code


class NotFoundError(AppError):
    def __init__(self, resource: str, resource_id: str):
        super().__init__(
            message=f"{resource} '{resource_id}' not found.",
            status_code=404,
            error_code="NOT_FOUND",
        )


class ValidationError(AppError):
    def __init__(self, message: str):
        super().__init__(
            message=message,
            status_code=400,
            error_code="VALIDATION_ERROR",
        )


class UnauthorizedError(AppError):
    def __init__(self, message: str = "Authentication required."):
        super().__init__(
            message=message,
            status_code=401,
            error_code="UNAUTHORIZED",
        )