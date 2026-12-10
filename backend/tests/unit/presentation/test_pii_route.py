"""Tests for the REST PII endpoint."""

from __future__ import annotations

from typing import TYPE_CHECKING

from fastapi import FastAPI, status
from fastapi.testclient import TestClient

from ekko.ai.pii.anonymizer import PIIAnonymizer
from ekko.application.services import PIIService
from ekko.presentation.api.enums import StandardErrorDetail
from ekko.presentation.api.exception_handlers import register_exception_handlers
from ekko.presentation.api.routes.pii import router

if TYPE_CHECKING:
    from ekko.core.ports import PIIAnonymizerPort
    from ekko.core.value_objects import AnonymizedText


class _FailingAnonymizer:
    def anonymize(self, text: str) -> AnonymizedText:
        raise RuntimeError(text)

    def contains_pii(self, text: str) -> bool:
        raise RuntimeError(text)


def _client(*, anonymizer: PIIAnonymizerPort | None = None) -> TestClient:
    app = FastAPI()
    app.include_router(router)
    register_exception_handlers(app)
    app.state.pii_service = PIIService(
        anonymizer=anonymizer or PIIAnonymizer(), profile="strict"
    )
    return TestClient(app)


def test_anonymize_pii_returns_redacted_text() -> None:
    """Expose PII anonymization through canonical REST semantics."""
    response = _client().post("/pii/anonymize", json={"text": "Email test@example.com"})

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {
        "anonymized_text": "Email [EMAIL-REDACTED]",
        "pii_found": True,
        "match_count": 1,
    }


def test_anonymize_pii_rejects_empty_text() -> None:
    """Reject empty request text at the HTTP boundary."""
    response = _client().post("/pii/anonymize", json={"text": ""})

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


def test_anonymize_pii_reports_strict_anonymizer_failure() -> None:
    """Fail closed with the standard 503 detail when anonymization breaks."""
    response = _client(anonymizer=_FailingAnonymizer()).post(
        "/pii/anonymize", json={"text": "secret"}
    )

    assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
    assert response.json() == {"detail": StandardErrorDetail.PII_ANONYMIZER_UNAVAILABLE}
