import traceback
from unittest.mock import Mock

import httpx
import httpx2
import pytest
from google.auth.exceptions import RefreshError
from google.genai import types
from google.genai.errors import APIError, ClientError, ServerError
from langchain_core.messages import AIMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_google_genai.chat_models import (
    GoogleAPIError,
    GoogleAuthenticationError,
    GoogleInvalidRequestError,
    GooglePermissionDeniedError,
    GoogleRateLimitError,
    _handle_client_error,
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


@pytest.mark.parametrize(
    "code,category",
    [
        (400, "invalid_request"),
        (401, "authentication_failed"),
        (403, "permission_denied"),
        (404, "resource_not_found"),
        (429, "rate_or_quota_limit"),
    ],
)
def test_non_transient_status_categories_are_classified_sanitized(
    boundary, caplog, code, category
):
    llm, chat, _ = boundary
    chat.invoke.side_effect = provider_error(code, APIError)
    with pytest.raises(
        GeminiBoundaryError, match=f"classified as {category} after 1 attempt"
    ) as caught:
        llm.call("Synthetic job")
    assert chat.invoke.call_count == 1
    rendered = "".join(traceback.format_exception(caught.value))
    assert PRIVATE not in rendered
    records = [
        record
        for record in caplog.records
        if "Gemini invocation failed" in record.getMessage()
    ]
    assert len(records) == 1
    message = records[0].getMessage()
    assert f"category={category}" in message
    assert f"status={code}" in message
    assert "exhausted=False" in message
    assert PRIVATE not in caplog.text


def test_transient_exhaustion_classifies_service_unavailable(
    boundary, caplog
):
    llm, chat, _ = boundary
    chat.invoke.side_effect = provider_error(503, APIError)
    with pytest.raises(
        GeminiBoundaryError,
        match="classified as service_unavailable after 3 attempt",
    ) as caught:
        llm.call("Synthetic job")
    assert chat.invoke.call_count == 3
    records = [
        record
        for record in caplog.records
        if "Gemini invocation failed" in record.getMessage()
    ]
    assert len(records) == 1
    message = records[0].getMessage()
    assert "attempts=3" in message
    assert "exhausted=True" in message
    assert PRIVATE not in caplog.text
    assert PRIVATE not in str(caught.value)


def test_read_timeout_classifies_as_read_timeout(boundary, caplog):
    llm, chat, _ = boundary
    for timeout_type in (httpx.ReadTimeout, httpx2.ReadTimeout):
        caplog.clear()
        chat.invoke.side_effect = timeout_type(PRIVATE)
        with pytest.raises(
            GeminiBoundaryError, match="classified as read_timeout after 1 attempt"
        ):
            llm.call("Synthetic job")
        records = [
            record
            for record in caplog.records
            if "Gemini invocation failed" in record.getMessage()
        ]
        assert len(records) == 1
        assert "category=read_timeout" in records[0].getMessage()
        assert "status=none" in records[0].getMessage()
        assert PRIVATE not in caplog.text


def test_unknown_exception_classifies_as_unknown_without_echo(boundary, caplog):
    llm, chat, _ = boundary
    chat.invoke.side_effect = ValueError(PRIVATE)
    with pytest.raises(
        GeminiBoundaryError, match="classified as unknown_provider_failure"
    ) as caught:
        llm.call("Synthetic job")
    assert PRIVATE not in str(caught.value)
    records = [
        record
        for record in caplog.records
        if "Gemini invocation failed" in record.getMessage()
    ]
    assert len(records) == 1
    assert "category=unknown_provider_failure" in records[0].getMessage()
    assert PRIVATE not in caplog.text


def test_diagnostic_rejects_out_of_range_and_invalid_status_codes():
    for code in (700, 99, 0, -1):
        category, status, token = gemini._failure_diagnostic(
            provider_error(code, APIError)
        )
        assert status is None
        assert category == "unknown_provider_failure"
    for hostile in (True, "403", None):
        category, status, token = gemini._failure_diagnostic(
            provider_error(hostile, APIError)
        )
        assert status is None
        assert category == "unknown_provider_failure"


def test_diagnostic_type_tokens_come_only_from_the_allowlist():
    class _UnrecognizedError(Exception):
        pass

    _, _, token = gemini._failure_diagnostic(_UnrecognizedError(PRIVATE))
    assert token == "unrecognized_exception"
    _, _, token = gemini._failure_diagnostic(httpx.ReadTimeout(PRIVATE))
    assert token == "timeout_exception"
    _, _, token = gemini._failure_diagnostic(RefreshError(PRIVATE))
    assert token == "google_auth_exception"


def test_successful_invocation_emits_no_failure_log(boundary, caplog):
    llm, chat, _ = boundary
    chat.invoke.side_effect = [AIMessage(content="Synthetic report")]
    assert llm.call("Synthetic job") == "Synthetic report"
    assert not [
        record
        for record in caplog.records
        if "Gemini invocation failed" in record.getMessage()
    ]


def test_adversarial_provider_message_never_reaches_public_or_log_surface(
    boundary, caplog, capsys
):
    llm, chat, _ = boundary
    hostile = (
        "synthetic-api-key-ABC123 https://secret.example/path candidate-name "
        + PRIVATE
    )
    chat.invoke.side_effect = provider_error(403, APIError)
    with pytest.raises(GeminiBoundaryError) as caught:
        llm.call("Synthetic job")
    captured = capsys.readouterr()
    surfaces = (
        str(caught.value),
        "".join(traceback.format_exception(caught.value)),
        caplog.text,
        captured.out + captured.err,
    )
    for surface in surfaces:
        assert hostile not in surface
        assert "secret.example" not in surface
        assert "candidate-name" not in surface
        assert "synthetic-api-key-ABC123" not in surface


def test_langchain_translated_client_errors_keep_their_coarse_category(
    boundary, caplog
):
    """The production translation path must reach the fixed vocabulary.

    The installed LangChain Google integration converts the provider SDK's
    client errors into dedicated exception classes that carry no numeric
    status code and are not provider APIError instances. Those are the
    exceptions the live path actually raises, so each one must still be
    classified into its coarse category.
    """
    llm, chat, _ = boundary
    expected = {
        400: "invalid_request",
        401: "authentication_failed",
        403: "permission_denied",
        404: "resource_not_found",
        429: "rate_or_quota_limit",
    }
    for code, category in expected.items():
        caplog.clear()
        client_error = ClientError(
            code=code,
            response_json={
                "error": {"code": code, "message": PRIVATE, "status": "SYNTHETIC"}
            },
        )
        with pytest.raises(Exception) as translated:
            _handle_client_error(client_error, {"model": gemini.GEMINI_MODEL})
        assert type(translated.value).__name__ in {
            "GoogleInvalidRequestError",
            "GoogleAuthenticationError",
            "GooglePermissionDeniedError",
            "GoogleModelNotFoundError",
            "GoogleRateLimitError",
        }
        assert not isinstance(translated.value, APIError)
        assert gemini._failure_diagnostic(translated.value)[0] == category
        chat.invoke.side_effect = translated.value
        with pytest.raises(
            GeminiBoundaryError, match=f"classified as {category} after 1 attempt"
        ):
            llm.call("Synthetic job")
        records = [
            record
            for record in caplog.records
            if "Gemini invocation failed" in record.getMessage()
        ]
        assert len(records) == 1
        assert f"category={category}" in records[0].getMessage()
        assert PRIVATE not in caplog.text


def test_translated_client_errors_are_not_retried(boundary):
    """A translated client error stays non-retryable, as the raw code was."""
    llm, chat, delays = boundary
    client_error = ClientError(
        code=403,
        response_json={
            "error": {"code": 403, "message": PRIVATE, "status": "SYNTHETIC"}
        },
    )
    with pytest.raises(Exception) as translated:
        _handle_client_error(client_error, {"model": gemini.GEMINI_MODEL})
    chat.invoke.side_effect = translated.value
    with pytest.raises(GeminiBoundaryError):
        llm.call("Synthetic job")
    assert chat.invoke.call_count == 1
    assert delays == []
