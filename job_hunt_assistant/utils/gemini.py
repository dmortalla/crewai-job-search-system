"""Bridge CrewAI's current LLM interface to direct LangChain Gemini invocation.

The private chat client is never included in the adapter's repr/serialization.
No model call occurs during construction. Tracing and tool invocation are denied.
"""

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
            with bounded jitter; SDK attempts stay at one per invocation.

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
        for attempt in range(GEMINI_MAX_ATTEMPTS):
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
            else:
                failed = False
                break
            if not retryable or attempt + 1 == GEMINI_MAX_ATTEMPTS:
                break
            # Outside the handler: retain no provider exception across backoff
            # or in the final public error chain. Never log raw retry diagnostics.
            sleep(_retry_delay(attempt))
        if failed:
            raise GeminiBoundaryError(
                "Gemini analysis failed; check authentication, API access, quota, "
                "and service availability."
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
