"""PII anonymization endpoint."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from ekko.application.services import PIIService
from ekko.core.exceptions import PIIPolicyViolationError
from ekko.presentation.api.dependencies import get_pii_service
from ekko.presentation.api.enums import APIRoute, APITag, StandardErrorDetail
from ekko.presentation.api.responses import error_responses
from ekko.presentation.api.schemas.pii import PIIAnonymizeRequest, PIIAnonymizeResponse

router = APIRouter(
    tags=[APITag.PII],
    responses=error_responses(StandardErrorDetail.PII_ANONYMIZER_UNAVAILABLE),
)

type PIIServiceDependency = Annotated[PIIService, Depends(get_pii_service)]


@router.post(APIRoute.PII_ANONYMIZE)
async def anonymize_pii(
    request: PIIAnonymizeRequest, service: PIIServiceDependency
) -> PIIAnonymizeResponse:
    """Anonymize PII in submitted text."""
    outcome = service.anonymize(request.text)
    if outcome.errors:
        raise PIIPolicyViolationError(
            "; ".join(error.message for error in outcome.errors)
        )

    return PIIAnonymizeResponse(
        anonymized_text=outcome.anonymized_text,
        pii_found=outcome.pii_found,
        match_count=outcome.match_count,
    )
