"""Custom exceptions."""


class AppException(Exception):
    """Base application exception."""

    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


class NotFoundError(AppException):
    """Resource not found."""

    def __init__(self, resource: str):
        super().__init__("not_found", f"{resource} not found")


class ValidationError(AppException):
    """Invalid input data."""

    def __init__(self, message: str):
        super().__init__("validation_error", message)


class ImportError(AppException):
    """Import process failed."""

    def __init__(self, message: str):
        super().__init__("import_failed", message)


class LLMProviderError(AppException):
    """LLM provider error."""

    def __init__(self, message: str):
        super().__init__("llm_provider_error", message)


class BranchStateError(AppException):
    """Branch state error."""

    def __init__(self, message: str):
        super().__init__("branch_state_error", message)


class ConflictError(AppException):
    """Resource conflict."""

    def __init__(self, message: str):
        super().__init__("conflict", message)
