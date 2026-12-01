"""Bridge CrewAI's current LLM interface to direct LangChain Gemini invocation.

The private chat client is never included in the adapter's repr/serialization.
No model call occurs during construction. Tracing and tool invocation are denied.
"""

import logging
from random import uniform
from time import sleep
from typing import Any

import httpx
import httpx2
from crewai import BaseLLM
from crewai.utilities.token_counter_callback import TokenCalcHandler
from google.auth.exceptions import GoogleAuthError
from google.genai.errors import APIError
from langchain_core.messages import AIMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_google_genai import chat_models as google_chat_models
from langchain_google_genai._common import GoogleGenerativeAIError
from langsmith import tracing_context
from pydantic import PrivateAttr, SecretStr

from job_hunt_assistant.utils.config import Configuration, load_config

GEMINI_MODEL = "gemini-3.8-flash"
GEMINI_TIMEOUT = 60.0
GEMINI_MAX_OUTPUT_TOKENS = 4096
GEMINI_MAX_ATTEMPTS = 3
GEMINI_INITIAL_BACKOFF = 1.0
GEMINI_MAX_BACKOFF = 4.0

_LOGGER = logging.getLogger(__name__)

# Fixed, value-free diagnostic vocabulary. Categories describe a validated
# numeric provider status or a known exception identity; they never claim a
# proven root cause. Only tokens from this module's own allowlist are emitted.
_FAILURE_STAGE = "invocation"
_FAILURE_CATEGORY_BY_CODE = {
    400: "invalid_request",
    401: "authentication_failed",
    403: "permission_denied",
    404: "resource_not_found",
    429: "rate_or_quota_limit",
    500: "service_unavailable",
    502: "service_unavailable",
    503: "service_unavailable",
    504: "service_unavailable",
}
_UNKNOWN_CATEGORY = "unknown_provider_failure"
_TIMEOUT_CATEGORY = "read_timeout"
_AUTHENTICATION_CATEGORY = "authentication_failed"
_TYPE_TOKENS_BY_EXCEPTION = (
    ((httpx.ReadTimeout, httpx2.ReadTimeout), "timeout_exception"),
    (httpx.ConnectTimeout, "connection_timeout_exception"),
    ((GoogleAuthError,), "google_auth_exception"),
    ((APIError,), "api_error_exception"),
    ((GoogleGenerativeAIError,), "sdk_exception"),
    ((httpx.HTTPError, httpx2.HTTPError), "transport_exception"),
    ((ValueError,), "value_exception"),
)
_UNKNOWN_TYPE_TOKEN = "unrecognized_exception"

# The installed LangChain Google integration translates the provider SDK's
# client errors (HTTP 400, 401, 403, 404, and 429) into dedicated exception
# classes. Those translated classes carry no numeric status code and are not
# provider APIError instances, yet they are what the production path actually
# raises for a client-side provider failure. They are therefore recognized by
# exception identity only, never by their message, so the fixed vocabulary
# stays reachable in production. Names are resolved defensively so an SDK
# version that lacks one family simply falls back to the unknown category.
_LANGCHAIN_CLIENT_ERROR_CATEGORIES = (
    ("GoogleInvalidRequestError", "invalid_request"),
    ("GoogleAuthenticationError", "authentication_failed"),
    ("GooglePermissionDeniedError", "permission_denied"),
    ("GoogleModelNotFoundError", "resource_not_found"),
    ("GoogleRateLimitError", "rate_or_quota_limit"),
)


def _client_error_categories() -> tuple[
    tuple[tuple[type[BaseException], ...], str], ...
]:
    """Resolve the installed SDK's translated client-error families.

    Returns:
        A tuple of ``(exception_families, category)`` pairs for every
        translated client-error family the installed SDK provides. Each family
        holds the single recognized exception class. No message is read and no
        category is derived from provider text.
    """
    resolved = []
    for name, category in _LANGCHAIN_CLIENT_ERROR_CATEGORIES:
        family = getattr(google_chat_models, name, None)
        if isinstance(family, type) and issubclass(family, BaseException):
            resolved.append(((family,), category))
    return tuple(resolved)


_CLIENT_ERROR_CATEGORIES = _client_error_categories()


def _is_transient(error: Exception) -> bool:
    # GoogleAPIError inherits SDK APIError; inspect numeric codes, never messages.
    if isinstance(error, APIError):
        return type(error.code) is int and error.code in (500, 502, 503, 504)
    # Connection establishment timed out before a request could be sent. Generic
    # ConnectError may instead indicate permanent DNS/TLS configuration failures;
    # read/write failures may follow provider processing, so fail fast on those.
    return isinstance(error, (httpx.ConnectTimeout, httpx2.ConnectTimeout))


def _retry_delay(attempt: int) -> float:
    base = min(GEMINI_MAX_BACKOFF, GEMINI_INITIAL_BACKOFF * 2**attempt)
    return uniform(0.75 * base, base)


def _failure_diagnostic(error: Exception) -> tuple[str, int | None, str]:
    """Classify one provider exception with value-free evidence only.

    Args:
        error: The caught provider or transport exception. Its message is
            never read.

    Returns:
        A ``(category, status_code, type_token)`` tuple. The category comes
        only from a validated numeric status code or a known exception
        identity and stays within the module's fixed vocabulary, falling back
        to ``unknown_provider_failure`` when the evidence cannot discriminate.
        The status code is returned only when it is an ``APIError`` carrying a
        genuine ``int`` in the HTTP range. The type token comes only from the
        fixed exception-identity allowlist above. The installed SDK's
        translated client-error families are recognized by identity, so a
        client-side provider failure keeps its coarse category even though
        those classes carry no numeric status code.
    """
    status = None
    category = _UNKNOWN_CATEGORY
    if isinstance(error, APIError) and type(error.code) is int:
        if 100 <= error.code <= 599:
            status = error.code
            category = _FAILURE_CATEGORY_BY_CODE.get(error.code, _UNKNOWN_CATEGORY)
    elif isinstance(error, (httpx.ReadTimeout, httpx2.ReadTimeout)):
        category = _TIMEOUT_CATEGORY
    elif isinstance(error, GoogleAuthError):
        category = _AUTHENTICATION_CATEGORY
    else:
        for families, mapped_category in _CLIENT_ERROR_CATEGORIES:
            if isinstance(error, families):
                category = mapped_category
                break
    for exception_types, token in _TYPE_TOKENS_BY_EXCEPTION:
        if isinstance(error, exception_types):
            return category, status, token
    return category, status, _UNKNOWN_TYPE_TOKEN


class GeminiBoundaryError(RuntimeError):
    """Report model initialization/invocation failure without provider details."""


class GeminiLangChainLLM(BaseLLM):
    """Adapt text-only CrewAI calls to ChatGoogleGenerativeAI with no tools.

    The client lives in a private attribute; BaseLLM.api_key stays unset. Only
    system, user, and assistant text messages are accepted. Provider errors are
    replaced by value-free diagnostics so CrewAI cannot log raw credentials.
    """

    _chat_model: ChatGoogleGenerativeAI = PrivateAttr()

    def __init__(
        self,
        *,
        configuration: Configuration | None = None,
        chat_model: ChatGoogleGenerativeAI | None = None,
    ) -> None:
        """Build the adapter or wrap a caller-owned test/chat model.

        Args:
            configuration: Accepted credential snapshot for live construction.
            chat_model: Optional direct LangChain model injection, bypassing
                environment credential loading for deterministic tests.

        Raises:
            ConfigurationError: Selected authentication configuration is invalid.
            GeminiBoundaryError: Client initialization fails safely.
            ValueError: Injection is not ChatGoogleGenerativeAI.
        """
        super().__init__(model=GEMINI_MODEL, provider="gemini")
        if chat_model is not None:
            if not isinstance(chat_model, ChatGoogleGenerativeAI):
                raise ValueError("Inject a ChatGoogleGenerativeAI model.")
            self._chat_model = chat_model
            return
        config = load_config() if configuration is None else configuration
        config.validate_gemini()
        if config.gemini_auth_mode == "adc":
            # Explicit None prevents LangChain's environment API-key factory.
            # The SDK prioritizes explicit project/location over incidental keys
            # and discovers ADC natively. No credentials enter app configuration.
            authentication = {
                "vertexai": True,
                "api_key": None,
                "credentials": None,
                "project": config.google_cloud_project,
                "location": config.google_cloud_location,
            }
        else:
            authentication = {
                "vertexai": False,
                "api_key": SecretStr(config.gemini_api_key),
            }
        failed = False
        try:
            self._chat_model = ChatGoogleGenerativeAI(
                model=GEMINI_MODEL,
                **authentication,
                reasoning_effort="low",
                include_thoughts=False,
                max_output_tokens=GEMINI_MAX_OUTPUT_TOKENS,
                timeout=GEMINI_TIMEOUT,
                max_retries=1,
                callbacks=[],
            )
        except (
            ValueError,
            APIError,
            httpx.HTTPError,
            httpx2.HTTPError,
            GoogleAuthError,
        ):
            failed = True
        if failed:
            raise GeminiBoundaryError(
                "Gemini initialization failed; check authentication configuration, "
                "ADC setup if selected, and SDK compatibility."
            ) from GeminiBoundaryError(
                "Sanitized Gemini client initialization failure."
            )

    def supports_stop_words(self) -> bool:
        """Return False; the adapter returns complete reports without stop injection."""
        return False

    def get_context_window_size(self) -> int:
        """Return a conservative local text budget below the provider's context cap."""
        return 32768

    def call(
        self,
        messages: str | list[dict[str, Any]],
        tools: list | None = None,
        callbacks: list | None = None,
        available_functions: dict | None = None,
        from_task: Any = None,
        from_agent: Any = None,
        response_model: Any = None,
    ) -> str:
        """Invoke only the wrapped LangChain chat model and return report text.

        Args:
            messages: CrewAI text or role/content dictionaries.
            tools: Tool schemas; must be empty.
            callbacks: CrewAI token handlers are accepted but not forwarded;
                other callbacks are rejected to prevent external tracing.
            available_functions: Tool callables; must be empty.
            from_task: CrewAI context, unused.
            from_agent: CrewAI context, unused.
            response_model: Native structured schema; unsupported for Markdown.

        Returns:
            Non-empty text, combining text blocks if the provider returns blocks.
            Transient provider 500/502/503/504 and connection-establishment
            timeouts get at most three attempts. Delays use exponential backoff
            with bounded jitter; SDK attempts stay at one per invocation. A
            final failure emits one value-free log record and a public error
            carrying the coarse failure category; the category reflects only
            validated numeric status codes or known exception identities and
            never claims a proven root cause.

        Raises:
            GeminiBoundaryError: Unsupported call, provider failure, or unusable
                output. Raw provider exceptions are deliberately not retained.
        """
        if (
            tools
            or available_functions
            or response_model is not None
            or any(
                type(callback) is not TokenCalcHandler for callback in callbacks or []
            )
        ):
            raise GeminiBoundaryError(
                "JD analysis permits text only, without tools or callbacks."
            )
        if isinstance(messages, str):
            prepared = [("user", messages)]
        elif isinstance(messages, list) and messages:
            prepared = []
            for message in messages:
                if (
                    not isinstance(message, dict)
                    or message.get("role") not in ("system", "user", "assistant")
                    or not isinstance(message.get("content"), str)
                ):
                    raise GeminiBoundaryError(
                        "Provide supported text-only model messages."
                    )
                prepared.append((message["role"], message["content"]))
        else:
            raise GeminiBoundaryError("Provide non-empty text model messages.")
        failed = False
        attempts = 0
        category = _UNKNOWN_CATEGORY
        status = None
        type_token = _UNKNOWN_TYPE_TOKEN
        for attempt in range(GEMINI_MAX_ATTEMPTS):
            attempts = attempt + 1
            try:
                with tracing_context(enabled=False):
                    result = self._chat_model.invoke(prepared, config={"callbacks": []})
            except (
                GoogleGenerativeAIError,
                APIError,
                httpx.HTTPError,
                httpx2.HTTPError,
                ValueError,
                GoogleAuthError,
            ) as error:
                failed = True
                retryable = _is_transient(error)
                # Classification reads only validated numeric codes and known
                # exception identities; the message is never consulted and no
                # provider exception object survives this handler.
                category, status, type_token = _failure_diagnostic(error)
            else:
                failed = False
                break
            if not retryable or attempts == GEMINI_MAX_ATTEMPTS:
                break
            # Outside the handler: retain no provider exception across backoff
            # or in the final public error chain. Never log raw retry diagnostics.
            sleep(_retry_delay(attempt))
        if failed:
            exhausted = attempts == GEMINI_MAX_ATTEMPTS
            # One sanitized terminal record for the failed invocation, not one
            # per retry. Only allowlisted diagnostic fields are emitted.
            _LOGGER.warning(
                "Gemini invocation failed; stage=%s category=%s status=%s "
                "type=%s attempts=%d exhausted=%s",
                _FAILURE_STAGE,
                category,
                status if status is not None else "none",
                type_token,
                attempts,
                exhausted,
            )
            raise GeminiBoundaryError(
                f"Gemini analysis failed; the provider failure was classified "
                f"as {category} after {attempts} attempt(s). Check "
                "authentication, API access, quota, and service availability."
            ) from GeminiBoundaryError("Sanitized Gemini invocation failure.")
        if not isinstance(result, AIMessage) or result.tool_calls:
            raise GeminiBoundaryError(
                "Gemini must return analysis text without tool calls."
            )
        content = result.content
        if isinstance(content, list):
            parts = []
            for block in content:
                if isinstance(block, str):
                    parts.append(block)
                elif (
                    isinstance(block, dict)
                    and block.get("type") == "text"
                    and isinstance(block.get("text"), str)
                ):
                    parts.append(block["text"])
                else:
                    raise GeminiBoundaryError(
                        "Gemini returned unsupported analysis content."
                    )
            content = "".join(parts)
        if not isinstance(content, str) or not content.strip():
            raise GeminiBoundaryError("Gemini returned empty analysis text.")
        return content
