"""Common response schemas."""

from pydantic import BaseModel


class ErrorResponse(BaseModel):
    """Error response format."""

    code: str
    message: str


class SuccessResponse[T](BaseModel):
    """Success response wrapper."""

    data: T


class ErrorWrapper(BaseModel):
    """Error wrapper for responses."""

    error: ErrorResponse
