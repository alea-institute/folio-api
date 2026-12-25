"""One shape for the API's JSON errors.

Every error body holds ``detail``, as FastAPI's own errors do. Some routes named the
same text ``error`` or ``message`` first; they keep that field for existing clients.
"""

from pydantic import BaseModel, ConfigDict, Field
from starlette.responses import JSONResponse


class ErrorResponse(BaseModel):
    """Body of an error answer."""

    model_config = ConfigDict(extra="allow")

    detail: str = Field(description="What went wrong")


def error_body(detail: str, legacy_field: str) -> dict[str, str]:
    return {legacy_field: detail, "detail": detail}


def not_found(detail: str, legacy_field: str) -> JSONResponse:
    return JSONResponse(status_code=404, content=error_body(detail, legacy_field))
