import os
import traceback
from unittest.mock import Mock

import pytest
from crewai import Agent
from google.auth.exceptions import DefaultCredentialsError, RefreshError
from langchain_google_genai import ChatGoogleGenerativeAI

from job_hunt_assistant.agents.jd_analyst import get_jd_analyst_agent
from job_hunt_assistant.utils.config import ConfigurationError, load_config
from job_hunt_assistant.utils.gemini import GeminiBoundaryError

ADC_ENV = {
    "GEMINI_AUTH_MODE": "adc",
    "GOOGLE_CLOUD_PROJECT": "synthetic-project",
    "GOOGLE_CLOUD_LOCATION": "global",
}
SECRET = "synthetic-private-credential-only"


@pytest.fixture(autouse=True)
def forbid_real_adc(monkeypatch):
    def blocked(*args, **kwargs):
        pytest.fail("Offline tests must not discover real ADC credentials.")

    monkeypatch.setattr("google.auth.default", blocked)


def test_default_and_explicit_api_key_modes():
    for extra in ({}, {"GEMINI_AUTH_MODE": "api_key"}):
        config = load_config({"GEMINI_API_KEY": SECRET, **extra})
        assert config.gemini_auth_mode == "api_key"
        config.validate_gemini()
    with pytest.raises(ConfigurationError, match="GEMINI_API_KEY"):
        load_config(
            {
                "GOOGLE_CLOUD_PROJECT": "synthetic-project",
                "GOOGLE_CLOUD_LOCATION": "global",
            }
        ).validate_gemini()


@pytest.mark.parametrize("mode", ["", " ", "ADC", "api-key", "unexpected", "adc\n"])
def test_invalid_auth_mode_is_value_free(mode):
    with pytest.raises(ConfigurationError, match="Set GEMINI_AUTH_MODE") as caught:
        load_config(
            {"GEMINI_AUTH_MODE": mode, "GEMINI_API_KEY": SECRET}
        ).validate_gemini()
    assert str(caught.value) == "Set GEMINI_AUTH_MODE to api_key or adc."
    assert SECRET not in str(caught.value)


@pytest.mark.parametrize("name", ["GOOGLE_CLOUD_PROJECT", "GOOGLE_CLOUD_LOCATION"])
@pytest.mark.parametrize("value", [None, "", " \t\n", SECRET + "\x00"])
def test_adc_requires_explicit_valid_project_and_location(name, value):
    environ = {**ADC_ENV}
    if value is None:
        del environ[name]
    else:
        environ[name] = value
    with pytest.raises(ConfigurationError, match=name) as caught:
        load_config(environ).validate_gemini()
    assert SECRET not in str(caught.value)


def test_adc_config_needs_no_key_and_hides_values():
    config = load_config(ADC_ENV)
    config.validate_gemini()
    assert config.gemini_api_key is None
    assert config.google_cloud_project == ADC_ENV["GOOGLE_CLOUD_PROJECT"]
    assert config.google_cloud_location == "global"
    assert "synthetic-project" not in repr(config)


def test_auth_config_is_loaded_from_explicit_environment(monkeypatch):
    for name, value in ADC_ENV.items():
        monkeypatch.setenv(name, value)
    config = load_config()
    config.validate_gemini()
    assert config.gemini_auth_mode == "adc"
    assert config.google_cloud_location == "global"
    # Passing an empty map must still ignore incidental process state.
    assert load_config({}).gemini_auth_mode == "api_key"


@pytest.mark.parametrize("mode", ["api_key", "adc"])
def test_real_langchain_construction_respects_explicit_mode(monkeypatch, mode):
    # Fake only the external SDK client; CrewAI and LangChain validation are real.
    sdk = Mock()
    monkeypatch.setattr("langchain_google_genai.chat_models.Client", sdk)
    constructor_fields = []
    original_init = ChatGoogleGenerativeAI.__init__

    def record_constructor(self, **kwargs):
        constructor_fields.append(set(kwargs))
        original_init(self, **kwargs)

    monkeypatch.setattr(ChatGoogleGenerativeAI, "__init__", record_constructor)
    monkeypatch.setenv(
        "GOOGLE_GENAI_USE_VERTEXAI", "true" if mode == "api_key" else "false"
    )
    monkeypatch.setenv("GOOGLE_API_KEY", SECRET)
    monkeypatch.setenv("GEMINI_API_KEY", SECRET)
    environ = {**ADC_ENV, "GEMINI_AUTH_MODE": mode}
    if mode == "api_key":
        environ["GEMINI_API_KEY"] = SECRET
    agent = get_jd_analyst_agent(configuration=load_config(environ))
    assert isinstance(agent, Agent)
    model = agent.llm._chat_model
    assert isinstance(model, ChatGoogleGenerativeAI)
    assert model.model == "gemini-3.8-flash"
    assert len(constructor_fields) == 1
    assert "temperature" not in constructor_fields[0]
    assert model.temperature is None
    assert agent.llm.temperature is None
    assert agent.llm.api_key is None
    kwargs = sdk.call_args.kwargs
    if mode == "adc":
        assert model.vertexai is True
        assert model.google_api_key is None
        assert model.credentials is None
        assert kwargs["vertexai"] is True
        assert kwargs["project"] == "synthetic-project"
        assert kwargs["location"] == "global"
        assert kwargs["credentials"] is None
        assert "api_key" not in kwargs
    else:
        assert model.vertexai is False
        assert bool(kwargs["api_key"] == SECRET)
        assert "vertexai" not in kwargs  # Developer API Client constructor.
        assert "credentials" not in kwargs
    for rendered in (
        repr(model),
        repr(agent.llm),
        repr(agent),
        agent.model_dump_json(),
    ):
        assert SECRET not in rendered
    sdk.return_value.models.generate_content.assert_not_called()
    # LangChain must not temporarily alter a machine API-key environment variable.

    assert bool(os.environ["GOOGLE_API_KEY"] == SECRET)
    assert bool(os.environ["GEMINI_API_KEY"] == SECRET)


def test_real_sdk_prefers_explicit_vertex_project_over_environment_key(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", SECRET)
    monkeypatch.setenv("GEMINI_API_KEY", SECRET)
    agent = get_jd_analyst_agent(configuration=load_config(ADC_ENV))
    model = agent.llm._chat_model
    # SDK source documents this precedence; exercise it without ADC discovery,
    # token refresh, or any model call. The SDK discovers ADC lazily on request.
    client = model.client
    try:
        assert client._api_client.vertexai is True
        assert client._api_client.api_key is None
        assert client._api_client.project == "synthetic-project"
        assert client._api_client.location == "global"
    finally:
        client.close()


@pytest.mark.parametrize("phase", ["construction", "invocation"])
def test_adc_authentication_errors_have_safe_chained_tracebacks(monkeypatch, phase):
    sdk = Mock()
    if phase == "construction":
        sdk.side_effect = DefaultCredentialsError(SECRET)
    else:
        sdk.return_value.models.generate_content.side_effect = RefreshError(SECRET)
    monkeypatch.setattr("langchain_google_genai.chat_models.Client", sdk)
    with pytest.raises(GeminiBoundaryError) as caught:
        agent = get_jd_analyst_agent(configuration=load_config(ADC_ENV))
        agent.llm.call("Synthetic job text")
    assert SECRET not in "".join(traceback.format_exception(caught.value))
    assert caught.value.__context__ is None
    assert caught.value.__cause__ is not None
    if phase == "invocation":
        assert "classified as authentication_failed" in str(caught.value)
        assert SECRET not in str(caught.value)


def test_usajobs_validation_remains_independent_of_auth_mode():
    config = load_config(
        {
            "GEMINI_AUTH_MODE": "invalid",
            "USAJOBS_API_KEY": SECRET,
            "USAJOBS_USER_AGENT": SECRET,
        }
    )
    config.validate_usajobs()
    with pytest.raises(ConfigurationError, match="USAJOBS_API_KEY"):
        load_config(ADC_ENV).validate_usajobs()
