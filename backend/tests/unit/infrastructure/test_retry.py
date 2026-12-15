"""Tests for infrastructure retry policies."""

from __future__ import annotations

import litellm
import pytest

from ekko.infrastructure.helpers.retry import api_retry


class TestAPIRetry:
    """Test retries for LiteLLM provider failures."""

    @pytest.mark.unit
    def test_transient_provider_error_retries_until_success(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Verify transient provider error retries until success."""
        monkeypatch.setattr("tenacity.nap.time.sleep", lambda _seconds: None)
        call_count = 0

        @api_retry
        def rate_limited() -> str:
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise litellm.RateLimitError(
                    message="temporarily unavailable",
                    llm_provider="openai",
                    model="gpt-4o",
                )
            return "ok"

        result = rate_limited()

        assert result == "ok"
        assert call_count == 3

    @pytest.mark.unit
    def test_non_transient_error_is_not_retried(self) -> None:
        """Verify non transient error is not retried."""
        call_count = 0

        @api_retry
        def invalid_request() -> str:
            nonlocal call_count
            call_count += 1
            msg = "invalid input"
            raise ValueError(msg)

        with pytest.raises(ValueError, match="invalid input"):
            invalid_request()

        assert call_count == 1

    @pytest.mark.unit
    def test_timeout_raises_after_max_attempts(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Verify a persistent timeout re-raises once attempts are exhausted."""
        monkeypatch.setattr("tenacity.nap.time.sleep", lambda _seconds: None)
        call_count = 0

        @api_retry
        def timed_out() -> str:
            nonlocal call_count
            call_count += 1
            raise TimeoutError("timeout")

        with pytest.raises(TimeoutError, match="timeout"):
            timed_out()

        assert call_count == 3
