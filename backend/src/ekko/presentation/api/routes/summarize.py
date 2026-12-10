"""Transcript summarization endpoint."""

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
        StandardErrorDetail.REQUEST_NOT_PROCESSABLE,
        StandardErrorDetail.LLM_SERVICE_ERROR,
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
    """Summarize submitted transcript chunks.

    Every chunk passes through the PII policy before reaching the LLM gateway;
    a policy violation surfaces as a domain error (HTTP 422).

    Args:
        request (SummarizeRequest): Submitted transcript chunks.
        service (SummarizerServiceDependency): Application summarizer.

    Returns:
        SummarizeResponse: Summary of the anonymized transcript chunks.
    """
    summary = service.summarize(request.chunks)
    return SummarizeResponse(summary=summary)
