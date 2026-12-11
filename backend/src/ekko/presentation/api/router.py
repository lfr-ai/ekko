"""Aggregator router: the one place every feature router is registered."""

from __future__ import annotations

from fastapi import APIRouter

from ekko.presentation.api.routes.pii import router as pii_router
from ekko.presentation.api.routes.prompts import router as prompts_router
from ekko.presentation.api.routes.root import router as root_router
from ekko.presentation.api.routes.stream import router as stream_router
from ekko.presentation.api.routes.summarize import router as summarize_router
from ekko.presentation.api.routes.transcript import router as transcript_router

api_router = APIRouter()
api_router.include_router(root_router)
api_router.include_router(pii_router)
api_router.include_router(prompts_router)
api_router.include_router(stream_router)
api_router.include_router(summarize_router)
api_router.include_router(transcript_router)
