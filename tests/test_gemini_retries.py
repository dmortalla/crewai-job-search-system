import traceback
from unittest.mock import Mock

import httpx
import httpx2
import pytest
from google.auth.exceptions import RefreshError
from google.genai import types
from google.genai.errors import APIError, ServerError
from langchain_core.messages import AIMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_google_genai.chat_models import (
    GoogleAPIError,
    GoogleAuthenticationError,
    GoogleInvalidRequestError,
    GooglePermissionDeniedError,
    GoogleRateLimitError,
)

from job_hunt_assistant.utils import gemini
from job_hunt_assistant.utils.config import load_config
from job_hunt_assistant.utils.gemini import GeminiBoundaryError, GeminiLangChainLLM

PRIVATE = "synthetic-sensitive-provider-message-body-credential"


def provider_error(code, error_type=GoogleAPIError):
    return error_type(
        code=code,
        response_json={
            "error": {
                "code": code,
                "message": PRIVATE,
                "status": "SYNTHETIC_STATUS",
            }
        },
    )


@pytest.fixture
def boundary(monkeypatch):
    chat = Mock(spec=ChatGoogleGenerativeAI)
    delays = []
    monkeypatch.setattr(gemini, "sleep", delays.append)
    monkeypatch.setattr(gemini, "uniform", lambda low, high: high)
    return GeminiLangChainLLM(chat_model=chat), chat, delays


@pytest.mark.parametrize("code", [500, 502, 503, 504])
def test_transient_provider_failure_then_success(boundary, code):
    llm, chat, delays = boundary
    chat.invoke.side_effect = [
        provider_error(code),
        AIMessage(content="Synthetic report"),
    ]
    assert llm.call("Synthetic job") == "Synthetic report"
    assert chat.invoke.call_count == 2
    assert delays == [1.0]
    assert chat.invoke.call_args_list[0] == chat.invoke.call_args_list[1]
    assert llm.model == "gemini-3.8-flash"


def test_exhaustion_has_finite_exponential_backoff_and_safe_chain(
    boundary, caplog, capsys
):
    llm, chat, delays = boundary
    chat.invoke.side_effect = provider_error(503)
    with pytest.raises(GeminiBoundaryError, match="analysis failed") as caught:
        llm.call("Synthetic job")
    assert chat.invoke.call_count == gemini.GEMINI_MAX_ATTEMPTS == 3
    assert delays == [1.0, 2.0]
    assert sum(delays) <= 3.0
    rendered = "".join(traceback.format_exception(caught.value))
    assert PRIVATE not in rendered
    assert "SYNTHETIC_STATUS" not in rendered
    assert caught.value.__context__ is None
    assert isinstance(caught.value.__cause__, GeminiBoundaryError)
    assert caught.value.__cause__.__context__ is None
    assert PRIVATE not in caplog.text
    captured = capsys.readouterr()
    assert PRIVATE not in captured.out + captured.err


@pytest.mark.parametrize("position", [0.0, 0.5, 1.0])
def test_jitter_stays_within_exponential_capped_bounds(monkeypatch, position):
    def sample(low, high):
        return low + (high - low) * position

    monkeypatch.setattr(gemini, "uniform", sample)
    for attempt, base in enumerate([1.0, 2.0, 4.0, 4.0, 4.0]):
        delay = gemini._retry_delay(attempt)
        assert 0.75 * base <= delay <= base <= gemini.GEMINI_MAX_BACKOFF
        assert delay == base * (0.75 + 0.25 * position)


@pytest.mark.parametrize("code", [400, 401, 402, 403, 404, 408, 429, 501, 505])
def test_unapproved_provider_status_fails_fast(boundary, code):
    llm, chat, delays = boundary
    chat.invoke.side_effect = provider_error(code, APIError)
    with pytest.raises(GeminiBoundaryError) as caught:
        llm.call("Synthetic job")
    assert chat.invoke.call_count == 1
    assert delays == []
    assert PRIVATE not in "".join(traceback.format_exception(caught.value))


@pytest.mark.parametrize(
    "error",
    [
        GooglePermissionDeniedError(PRIVATE),
        GoogleAuthenticationError(PRIVATE),
        GoogleInvalidRequestError(PRIVATE),
        GoogleRateLimitError(PRIVATE),
        ValueError(PRIVATE),
        RefreshError(PRIVATE),
        httpx.ConnectError(PRIVATE),
        httpx.ReadTimeout(PRIVATE),
        httpx.WriteError(PRIVATE),
        httpx2.ConnectError(PRIVATE),
        httpx2.ReadTimeout(PRIVATE),
    ],
)
def test_auth_client_and_ambiguous_transport_failures_are_not_retried(boundary, error):
    llm, chat, delays = boundary
    chat.invoke.side_effect = error
    with pytest.raises(GeminiBoundaryError) as caught:
        llm.call("Synthetic job")
    assert chat.invoke.call_count == 1
    assert delays == []
    assert PRIVATE not in "".join(traceback.format_exception(caught.value))


@pytest.mark.parametrize("error_type", [httpx.ConnectTimeout, httpx2.ConnectTimeout])
def test_connection_establishment_timeout_can_retry_safely(boundary, error_type):
    llm, chat, delays = boundary
    chat.invoke.side_effect = [
        error_type(PRIVATE),
        AIMessage(content="Synthetic report"),
    ]
    assert llm.call("Synthetic job") == "Synthetic report"
    assert chat.invoke.call_count == 2
    assert delays == [1.0]


def test_transient_then_permanent_error_stops_immediately(boundary):
    llm, chat, delays = boundary
    chat.invoke.side_effect = [
        provider_error(503),
        GooglePermissionDeniedError(PRIVATE),
    ]
    with pytest.raises(GeminiBoundaryError):
        llm.call("Synthetic job")
    assert chat.invoke.call_count == 2
    assert delays == [1.0]


def test_real_langchain_server_error_translation_reaches_retry_loop(
    monkeypatch, boundary
):
    _, _, delays = boundary

    sdk = Mock()
    response = types.GenerateContentResponse(
        candidates=[
            types.Candidate(
                content=types.Content(
                    role="model", parts=[types.Part(text="Synthetic report")]
                ),
                finish_reason="STOP",
            )
        ]
    )
    sdk.return_value.models.generate_content.side_effect = [
        provider_error(503, ServerError),
        response,
    ]
    monkeypatch.setattr("langchain_google_genai.chat_models.Client", sdk)

    llm = GeminiLangChainLLM(
        configuration=load_config(
            {
                "GEMINI_API_KEY": "synthetic-test-key",
            }
        )
    )
    assert issubclass(GoogleAPIError, APIError)
    assert llm.call("Synthetic job") == "Synthetic report"
    assert sdk.return_value.models.generate_content.call_count == 2
    assert delays == [1.0]
