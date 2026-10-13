import pytest

from job_hunt_assistant.utils.config import ConfigurationError, load_config

VALUES = {
    "GEMINI_API_KEY": "synthetic-gemini-value",
    "USAJOBS_API_KEY": "synthetic-usajobs-value",
    "USAJOBS_USER_AGENT": "synthetic-identity",
}


def test_valid_configuration_preserves_values_and_hides_representation():
    config = load_config(VALUES)
    config.validate_gemini()
    config.validate_usajobs()
    assert config.gemini_api_key == VALUES["GEMINI_API_KEY"]
    assert config.usajobs_api_key == VALUES["USAJOBS_API_KEY"]
    assert config.usajobs_user_agent == VALUES["USAJOBS_USER_AGENT"]
    assert all(value not in repr(config) for value in VALUES.values())


@pytest.mark.parametrize("name", VALUES)
@pytest.mark.parametrize("value", [None, "", " ", "\t\n"])
def test_missing_and_blank_values_are_actionable_and_safe(name, value):
    environ = dict(VALUES)
    if value is None:
        del environ[name]
    else:
        environ[name] = value
    config = load_config(environ)
    validate = (
        config.validate_gemini if name == "GEMINI_API_KEY" else config.validate_usajobs
    )
    with pytest.raises(ConfigurationError, match=f"Set {name}") as caught:
        validate()
    assert all(secret not in str(caught.value) for secret in VALUES.values())


@pytest.mark.parametrize("name", VALUES)
@pytest.mark.parametrize("control", ["\r", "\n", "\x00", "\x7f"])
def test_control_characters_are_rejected_without_secret_disclosure(name, control):
    environ = dict(VALUES)
    environ[name] += control + "synthetic-private-suffix"
    config = load_config(environ)
    validate = (
        config.validate_gemini if name == "GEMINI_API_KEY" else config.validate_usajobs
    )
    with pytest.raises(
        ConfigurationError, match=f"Remove control characters from {name}"
    ) as caught:
        validate()
    assert "synthetic" not in str(caught.value)
    assert environ[name] not in str(caught.value)
    assert caught.value.__context__ is None


def test_demo_and_service_validation_are_independent():
    assert load_config({}).gemini_api_key is None
    load_config({"GEMINI_API_KEY": VALUES["GEMINI_API_KEY"]}).validate_gemini()
    load_config(
        {key: value for key, value in VALUES.items() if key != "GEMINI_API_KEY"}
    ).validate_usajobs()


def test_process_environment_snapshot_and_explicit_empty_mapping(monkeypatch):
    for name, value in VALUES.items():
        monkeypatch.setenv(name, value)
    config = load_config()
    monkeypatch.setenv("GEMINI_API_KEY", "synthetic-replacement")
    assert config.gemini_api_key == VALUES["GEMINI_API_KEY"]
    assert load_config({}).gemini_api_key is None
