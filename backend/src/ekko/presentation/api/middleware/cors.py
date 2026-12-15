"""CORS configuration for the local development frontend."""

from __future__ import annotations

from http import HTTPMethod
from typing import TYPE_CHECKING

from fastapi.middleware.cors import CORSMiddleware

from ekko.presentation.api.middleware.correlation import REQUEST_ID_HEADER

if TYPE_CHECKING:
    from fastapi import FastAPI

_LOCAL_ORIGINS = (
    "http://localhost:3000",
    "http://localhost:5173",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:5173",
)
_ALLOWED_METHODS = (HTTPMethod.GET, HTTPMethod.POST)
_ALLOWED_HEADERS = ("Content-Type", REQUEST_ID_HEADER)


def setup_cors(app: FastAPI) -> None:
    """Allow the local frontend origins to call the API without credentials.

    Only the methods and request headers the API uses are allowed, and the
    correlation header is exposed so browser clients can read it.
    """
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_LOCAL_ORIGINS,
        allow_methods=_ALLOWED_METHODS,
        allow_headers=_ALLOWED_HEADERS,
        expose_headers=(REQUEST_ID_HEADER,),
    )
