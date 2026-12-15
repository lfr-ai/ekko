"""Prompt catalog REST endpoint."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from ekko.application.services.prompt_catalog_service import PromptCatalogService
from ekko.presentation.api.dependencies import get_prompt_catalog_service
from ekko.presentation.api.enums import APIRoute, APITag, StandardErrorDetail
from ekko.presentation.api.responses import error_responses
from ekko.presentation.api.schemas.prompts import PromptItem, PromptsResponse

router = APIRouter(
    tags=[APITag.PROMPTS],
    responses=error_responses(StandardErrorDetail.PROMPT_SERVICE_ERROR),
)

type PromptCatalogServiceDependency = Annotated[
    PromptCatalogService, Depends(get_prompt_catalog_service)
]
type IncludeContentQuery = Annotated[
    bool, Query(description="Include full prompt content in response")
]


@router.get(APIRoute.PROMPTS)
def list_prompts(
    *,
    service: PromptCatalogServiceDependency,
    include_content: IncludeContentQuery = False,
) -> PromptsResponse:
    """List available prompts from the active catalog.

    Args:
        service (PromptCatalogServiceDependency): Application prompt catalog service.
        include_content (IncludeContentQuery): Include full prompt template content.

    Returns:
        PromptsResponse: Catalog metadata and prompt inventory.
    """
    catalog = service.get_catalog(include_content=include_content)
    items = [
        PromptItem(key=prompt.key, version=prompt.version, content=prompt.content)
        for prompt in catalog.prompts
    ]
    return PromptsResponse(selector=catalog.selector, prompts=items)
