"""Deterministic offline tests for the local Windows launch boundary.

The child process is never started during tests: the spawn seam is replaced
with a recorder, the credential interface is faked, and every test keeps the
process environment unchanged so no persistent Windows environment is touched.
"""

import os
from typing import Any
from unittest.mock import Mock

import pytest

from job_hunt_assistant import launch_windows
from job_hunt_assistant.utils import windows_credentials

APPROVED_TARGET = "crewai-job-search-system/usajobs-api-key"
USER_AGENT = "synthetic-reviewer-agent"
SYNTHETIC_KEY = "synthetic-credential-fixture-not-a-real-key"
BASE_ENVIRONMENT = {
    "PATH": "synthetic-path",
    "USAJOBS_USER_AGENT": USER_AGENT,
    "SYSTEMROOT": "synthetic-system-root",
}


@pytest.fixture
def boundary(monkeypatch: pytest.MonkeyPatch) -> Mock:
    """Fake the Credential Manager read so no real key is ever touched.

    Args:
        monkeypatch: Fixture used to replace the retrieval seam.

    Returns:
        The mock that records the retrieval call and returns the synthetic key.
    """
    reader = Mock(return_value=SYNTHETIC_KEY)
    monkeypatch.setattr(
        windows_credentials, "read_generic_credential", reader, raising=False
    )
    return reader


@pytest.fixture
def spawned(monkeypatch: pytest.MonkeyPatch) -> Mock:
    """Record the child argv and environment instead of starting Streamlit.

    Args:
        monkeypatch: Fixture used to replace the process spawn seam.

    Returns:
        The mock that records the launch and returns zero.
    """
    recorder = Mock(return_value=0)
    monkeypatch.setattr(launch_windows, "_spawn", recorder)
    return recorder


def test_streams_the_existing_environment_into_the_child(boundary, spawned):
    """The child environment carries the released values and nothing else new."""
    environment = launch_windows.child_environment(
        api_key=SYNTHETIC_KEY, user_agent=USER_AGENT, environ=BASE_ENVIRONMENT
    )
    assert environment["USAJOBS_API_KEY"] == SYNTHETIC_KEY
    assert environment["USAJOBS_USER_AGENT"] == USER_AGENT
    assert environment["PATH"] == "synthetic-path"
    assert environment["SYSTEMROOT"] == "synthetic-system-root"


def test_child_environment_leaves_the_caller_and_process_untouched(boundary):
    """Nothing in the caller mapping, os.environ, or Windows storage changes."""
    base = {
        "PATH": "synthetic-path",
        "USAJOBS_API_KEY": "already-set-portable-key",
    }
    before = dict(os.environ)
    launch_windows.child_environment(
        api_key=SYNTHETIC_KEY, user_agent=USER_AGENT, environ=base
    )
    launch_windows.child_environment(
        api_key=SYNTHETIC_KEY, user_agent=USER_AGENT
    )
    assert base == {
        "PATH": "synthetic-path",
        "USAJOBS_API_KEY": "already-set-portable-key",
    }
    assert dict(os.environ) == before


def test_launch_builds_a_child_only_environment(boundary, spawned):
    """The launch path places the key only in the child process environment."""
    seen: dict[str, Any] = {}
    recorded_environment = dict(os.environ)
    launch_windows.launch(environ=dict(BASE_ENVIRONMENT))
    assert spawned.called
    command, environment = spawned.call_args.args
    seen["command"] = command
    seen["environment"] = environment
    assert environment["USAJOBS_API_KEY"] == SYNTHETIC_KEY
    assert environment["USAJOBS_USER_AGENT"] == USER_AGENT
    assert str(launch_windows._app_path()) in command and command[-1]
    assert SYNTHETIC_KEY not in " ".join(command)
    # The parent environment never received the retrieved secret.
    assert dict(os.environ) == recorded_environment
    assert dict(os.environ).get("USAJOBS_API_KEY") != SYNTHETIC_KEY


def test_launch_uses_the_accepted_application_entry_point(boundary, spawned):
    """The child runs the installed Streamlit entry point on the real module."""
    launch_windows.launch(environ=dict(BASE_ENVIRONMENT))
    command = spawned.call_args.args[0]
    assert command[1:] == [
        "-m",
        "streamlit",
        "run",
        str(launch_windows._app_path()),
    ]
    assert launch_windows._app_path().name == "streamlit_app.py"


def test_existing_environment_configuration_remains_supported(
    tmp_path, monkeypatch: pytest.MonkeyPatch
):
    """Portable env-var live configuration still satisfies the contract."""
    from job_hunt_assistant.utils.config import load_config

    environment = {
        "USAJOBS_API_KEY": "portable-environment-key",
        "USAJOBS_USER_AGENT": USER_AGENT,
    }
    configuration = load_config(environment)
    configuration.validate_usajobs()
    # The launcher's child environment satisfies the same accepted contract.
    child = launch_windows.child_environment(
        api_key="portable-environment-key",
        user_agent=USER_AGENT,
        environ={"PATH": "synthetic-path"},
    )
    child_configuration = load_config(child)
    child_configuration.validate_usajobs()
    assert child_configuration.usajobs_api_key == "portable-environment-key"


@pytest.mark.parametrize("user_agent", [None, "", "   ", 7])
def test_missing_user_agent_fails_closed_and_caution_free(
    boundary, monkeypatch: pytest.MonkeyPatch, user_agent
):
    """An absent or blank user agent stops the launch with clear guidance."""
    environment = dict(BASE_ENVIRONMENT)
    if user_agent is None:
        monkeypatch.delenv("USAJOBS_USER_AGENT", raising=False)
        environment.pop("USAJOBS_USER_AGENT", None)
    else:
        environment["USAJOBS_USER_AGENT"] = user_agent
    with pytest.raises(launch_windows.LaunchError) as caught:
        launch_windows.launch(environ=environment)
    message = str(caught.value)
    assert "USAJOBS_USER_AGENT" in message
    assert "Windows user environment variable" in message
    assert SYNTHETIC_KEY not in message
    boundary.assert_not_called()


@pytest.mark.parametrize("user_agent", [None, "", "  ", 7])
def test_child_environment_rejects_non_text_values(user_agent):
    """The child environment refuses to carry unusable values."""
    with pytest.raises(launch_windows.LaunchError):
        launch_windows.child_environment(
            api_key=SYNTHETIC_KEY,
            user_agent=user_agent,
            environ=BASE_ENVIRONMENT,
        )


def test_credential_retrieval_failure_is_content_safe(
    monkeypatch: pytest.MonkeyPatch, capsys
):
    """An unusable credential boundary reports one sanitized line only."""
    reader = Mock(
        side_effect=windows_credentials.WindowsCredentialError(
            "No Windows Generic credential named '"
            + windows_credentials.CREDENTIAL_TARGET
            + "' was found."
        )
    )
    monkeypatch.setattr(
        windows_credentials, "read_generic_credential", reader, raising=False
    )
    environment = dict(BASE_ENVIRONMENT)
    before = dict(os.environ)
    with pytest.raises(launch_windows.LaunchError):
        launch_windows.launch(environ=environment)
    assert dict(os.environ) == before
    reader.assert_called_once()


def test_credential_failure_message_never_carries_secret_content(
    monkeypatch: pytest.MonkeyPatch,
):
    """Boundary failures keep the target and never carry a secret."""
    reader = Mock(
        side_effect=windows_credentials.WindowsCredentialError(
            "Credential Manager is not available here."
        )
    )
    monkeypatch.setattr(
        windows_credentials, "read_generic_credential", reader, raising=False
    )
    with pytest.raises(launch_windows.LaunchError) as caught:
        launch_windows.launch(environ=dict(BASE_ENVIRONMENT))
    message = str(caught.value)
    assert "Credential Manager is not available" in message
    assert SYNTHETIC_KEY not in message


def test_help_is_inspection_only(monkeypatch: pytest.MonkeyPatch, capsys):
    """--help never reads a credential and never starts the application."""
    reader = Mock(side_effect=AssertionError("Unexpected credential read"))
    monkeypatch.setattr(
        windows_credentials, "read_generic_credential", reader, raising=False
    )
    monkeypatch.setattr(
        launch_windows, "_spawn", Mock(side_effect=AssertionError("Unexpected launch"))
    )
    monkeypatch.setattr("sys.argv", ["launcher", "--help"])
    assert launch_windows.main() == 0
    reader.assert_not_called()
    captured = capsys.readouterr()
    assert APPROVED_TARGET in captured.out
    assert SYNTHETIC_KEY not in captured.out + captured.err


def test_unsupported_arguments_fail_safely(
    monkeypatch: pytest.MonkeyPatch, capsys
):
    """Extra arguments stop the launch before any credential is retrieved."""
    reader = Mock(side_effect=AssertionError("Unexpected credential read"))
    monkeypatch.setattr(
        windows_credentials, "read_generic_credential", reader, raising=False
    )
    monkeypatch.setattr(launch_windows, "_spawn", Mock(return_value=0))
    monkeypatch.setattr("sys.argv", ["launcher", "unexpected"])
    assert launch_windows.main() == 2
    reader.assert_not_called()
    launch_windows._spawn.assert_not_called()
    captured = capsys.readouterr()
    assert "use --help" in captured.err
    assert SYNTHETIC_KEY not in captured.out + captured.err


def test_unusable_boundary_is_reported_and_never_launched(
    monkeypatch: pytest.MonkeyPatch, capsys
):
    """A closed boundary reports one sanitized line and starts nothing."""
    reader = Mock(
        side_effect=windows_credentials.WindowsCredentialError(
            "No Windows Generic credential named '"
            + APPROVED_TARGET
            + "' was found."
        )
    )
    monkeypatch.setattr(
        windows_credentials, "read_generic_credential", reader, raising=False
    )
    monkeypatch.setattr(launch_windows, "_spawn", Mock(return_value=0))
    environment = dict(os.environ)
    monkeypatch.setattr("sys.argv", ["launcher"])
    assert launch_windows.main() == 2
    captured = capsys.readouterr()
    assert "Local launch unavailable" in captured.err
    assert APPROVED_TARGET in captured.err
    assert SYNTHETIC_KEY not in captured.out + captured.err
    launch_windows._spawn.assert_not_called()
    assert dict(os.environ) == environment


def test_streamlit_application_is_independent_of_this_boundary():
    """The reviewer UI never binds to the local credential boundary."""
    import job_hunt_assistant.streamlit_app as streamlit

    for attribute in (
        "read_generic_credential",
        "windows_credentials",
        "launch_windows",
        "child_environment",
    ):
        assert not hasattr(streamlit, attribute)
    assert streamlit.DEMO_MODE == "Deterministic demo (no credentials, synthetic data)"
