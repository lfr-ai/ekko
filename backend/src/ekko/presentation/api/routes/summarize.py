"""Transcript summarization endpoint with format template support."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from ekko.application.services.summarizer_service import SummarizerService
from ekko.presentation.api.dependencies import get_summarizer_service
from ekko.presentation.api.enums import APIRoute, APITag, StandardErrorDetail
from ekko.presentation.api.responses import error_responses
from ekko.presentation.api.schemas.summarize import SummarizeRequest, SummarizeResponse

router = APIRouter(
    tags=[APITag.SUMMARIZE],
    responses=error_responses(
        StandardErrorDetail.PII_ANONYMIZER_UNAVAILABLE,
        StandardErrorDetail.LLM_SERVICE_ERROR,
        StandardErrorDetail.PROMPT_SERVICE_ERROR,
    ),
)

type SummarizerServiceDependency = Annotated[
    SummarizerService, Depends(get_summarizer_service)
]


# Sync def: the LLM call is blocking I/O, so FastAPI runs this in its threadpool
# instead of blocking the event loop.
@router.post(APIRoute.SUMMARIZE)
def summarize(
    request: SummarizeRequest, service: SummarizerServiceDependency
) -> SummarizeResponse:
    """Summarize submitted transcript chunks with optional format template.

    Every chunk and the template (if provided) pass through the PII policy
    before reaching the LLM gateway; a policy failure fails closed with HTTP 503.

    Args:
        request (SummarizeRequest): Submitted transcript chunks and optional template.
        service (SummarizerServiceDependency): Application summarizer.

    Returns:
        SummarizeResponse: Final summary after template application (if provided).
    """
    final_summary = service.summarize(
        chunks=request.chunks,
        format_template=request.summary_format_template,
    )

    return SummarizeResponse(summary=final_summary)
