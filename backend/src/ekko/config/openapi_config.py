"""OpenAPI specification configuration for EKKO."""

from __future__ import annotations

from typing import Final

# OpenAPI metadata
OPENAPI_TITLE: Final[str] = "EKKO API"
OPENAPI_DESCRIPTION: Final[str] = """\
AI-powered voice assistant platform with real-time transcription, \
chat summarization, and PII anonymization.

## Authentication

The API has no built-in authentication. Keep ingress private or place it behind
an authenticating gateway (Container Apps authentication or API Management)
before exposing it.

## Error Responses

Errors return a single human-readable detail:

```json
{"detail": "..."}
```
"""

OPENAPI_CONTACT: Final[dict[str, str]] = {
    "name": "EKKO Development Team",
    "email": "lfr@tik-ai.dk",
}

# OpenAPI 3.1 SPDX identifier; mutually exclusive with `url`.
OPENAPI_LICENSE: Final[dict[str, str]] = {"name": "MIT", "identifier": "MIT"}

# A relative URL resolves against whichever host serves the docs (desktop, container, or Azure).
OPENAPI_SERVERS: Final[list[dict[str, str]]] = [
    {"url": "/", "description": "Current host"},
]
