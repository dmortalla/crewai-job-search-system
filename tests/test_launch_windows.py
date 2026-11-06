"""Deterministic offline tests for the local Windows launch boundary.

The child process is never started during tests: the spawn seam is replaced
with a recorder, the credential interface is faked, and every test keeps the
process environment unchanged so no persistent Windows environment is touched.
"""

import os
import runpy
import subprocess
import sys
from typing import Any
from unittest.mock import Mock

import pytest

from job_hunt_assistant import launch_windows
from job_hunt_assistant.utils import windows_credentials

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPROVED_TARGET = "crewai-job-search-system/usajobs-api-key"
USER_AGENT = "synthetic-reviewer-agent"
SYNTHETIC_KEY = "synthetic-credential-fixture-not-a-real-key"
BASE_ENVIRONMENT = {
    "PATH": "synthetic-path",
    "USAJOBS_USER_AGENT": USER_AGENT,
    "SYSTEMROOT": "synthetic-system-root",
}


@pytest.fixture(autouse=True)
def never_launch(monkeypatch: pytest.MonkeyPatch):
    """Refuse every real application start and real credential read in tests.

    The launcher's own process seam is replaced, and any subprocess call whose
    command would start the real Streamlit application is refused. This also
    covers fresh runpy-executed module instances, which define their own
    ``_spawn`` function and therefore bypass the instance-level seam guard,
    while still allowing a separate child interpreter to answer ``--help``,
    which reads no credential and starts no server. The credential read seam is
    refused by default, so a test must deliberately install a fake to observe a
    released key.

    Args:
        monkeypatch: Fixture used to replace the launcher's seams.
    """
    monkeypatch.setattr(
        launch_windows,
        "_spawn",
        lambda command, environment: pytest.fail(
            "Tests must not start the real application process."
        ),
    )
    original_run = subprocess.run

    def guarded_run(command, *args: Any, **kwargs: Any):
        arguments = [str(part) for part in command]
        if "streamlit" in arguments:
            pytest.fail("Tests must not start the real Streamlit application.")
        return original_run(command, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", guarded_run)
    monkeypatch.setattr(
        windows_credentials,
        "read_generic_credential",
        lambda *args, **kwargs: pytest.fail(
            "Tests must fake the credential seam to release a key."
        ),
        raising=False,
    )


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
    """The child environment carries exactly the two accepted overrides."""
    base = {"PATH": "synthetic-path", "SYSTEMROOT": "synthetic-system-root"}
    environment = launch_windows.child_environment(
        api_key=SYNTHETIC_KEY, user_agent=USER_AGENT, environ=base
    )
    assert environment["USAJOBS_API_KEY"] == SYNTHETIC_KEY
    assert environment["USAJOBS_USER_AGENT"] == USER_AGENT
    assert environment["PATH"] == "synthetic-path"
    assert environment["SYSTEMROOT"] == "synthetic-system-root"
    # The override delta is exactly the two accepted values, nothing else.
    delta = {
        name: value
        for name, value in environment.items()
        if base.get(name) != value
    }
    assert delta == {
        "USAJOBS_API_KEY": SYNTHETIC_KEY,
        "USAJOBS_USER_AGENT": USER_AGENT,
    }
    assert len(environment) == len(base) + 2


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
    base = {
        "PATH": "synthetic-path",
        "USAJOBS_USER_AGENT": USER_AGENT,
        "SYSTEMROOT": "synthetic-system-root",
    }
    recorded_environment = dict(os.environ)
    launch_windows.launch(environ=dict(base))
    assert spawned.called
    command, environment = spawned.call_args.args
    assert environment["USAJOBS_API_KEY"] == SYNTHETIC_KEY
    assert environment["USAJOBS_USER_AGENT"] == USER_AGENT
    # Only accepted keys may differ from the base environment, and the key is
    # always one of them.
    overridden = {
        name for name, value in environment.items() if base.get(name) != value
    }
    assert overridden <= {launch_windows.API_KEY_ENV, launch_windows.USER_AGENT_ENV}
    assert launch_windows.API_KEY_ENV in overridden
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


def _run_as_main_script(monkeypatch: pytest.MonkeyPatch, argv: list[str]):
    """Execute the launcher module as ``__main__`` the way ``-m`` does.

    Args:
        monkeypatch: Fixture used to install argv and the fake seams.
        argv: The argv the executed module observes.

    Returns:
        The ``SystemExit`` the module raised, so a test can assert the code.
    """
    monkeypatch.setattr(sys, "argv", argv)
    # Drop the already-imported copy so the module body executes fresh, the
    # way the documented command does, and runpy stays deterministic.
    monkeypatch.delitem(sys.modules, "job_hunt_assistant.launch_windows", raising=False)
    with pytest.raises(SystemExit) as caught:
        runpy.run_module("job_hunt_assistant.launch_windows", run_name="__main__")
    return caught.value


def test_module_entry_point_launches_through_the_documented_command(
    boundary, monkeypatch: pytest.MonkeyPatch
):
    """``python -m job_hunt_assistant.launch_windows`` starts the launcher."""
    started: dict[str, Any] = {}
    parent_environment = {
        "PATH": "synthetic-path",
        "SYSTEMROOT": "synthetic-root",
        "USAJOBS_USER_AGENT": USER_AGENT,
    }
    # A synthetic process environment keeps host configuration out of the test.
    monkeypatch.setattr(os, "environ", dict(parent_environment))

    def recorded_run(command, env=None, **kwargs: Any):
        started["command"] = command
        started["environment"] = dict(env or {})
        started["called"] = True
        return Mock(returncode=0)

    monkeypatch.setattr(subprocess, "run", recorded_run)
    exited = _run_as_main_script(
        monkeypatch,
        [
            str(launch_windows._app_path()),
        ],
    )
    assert exited.code == 0
    assert started["called"]
    command = started["command"]
    assert command[1:] == [
        "-m",
        "streamlit",
        "run",
        str(launch_windows._app_path()),
    ]
    environment = started["environment"]
    # Only the two accepted keys may be overridden, and the retrieved key is
    # always one of them regardless of what the parent environment contained.
    overridden = {
        name: value
        for name, value in environment.items()
        if parent_environment.get(name) != value
    }
    assert set(overridden) <= {
        launch_windows.API_KEY_ENV,
        launch_windows.USER_AGENT_ENV,
    }
    assert overridden[launch_windows.API_KEY_ENV] == SYNTHETIC_KEY
    assert environment[launch_windows.USER_AGENT_ENV] == USER_AGENT
    assert SYNTHETIC_KEY not in " ".join(command)
    # The parent process environment still holds no retrieved secret.
    assert dict(os.environ) == parent_environment


def test_module_entry_point_help_is_inspection_only(
    monkeypatch: pytest.MonkeyPatch, capsys
):
    """Module execution with --help never reads a credential or launches."""
    reader = Mock(side_effect=AssertionError("Unexpected credential read"))
    monkeypatch.setattr(
        windows_credentials, "read_generic_credential", reader, raising=False
    )
    monkeypatch.setattr(
        subprocess,
        "run",
        Mock(side_effect=AssertionError("Unexpected application start")),
    )
    exited = _run_as_main_script(
        monkeypatch,
        [str(launch_windows._app_path()), "--help"],
    )
    assert exited.code == 0
    reader.assert_not_called()
    captured = capsys.readouterr()
    assert APPROVED_TARGET in captured.out
    assert "no secret is printed" in captured.out
    assert SYNTHETIC_KEY not in captured.out + captured.err


def test_module_entry_point_closes_an_unusable_boundary(
    monkeypatch: pytest.MonkeyPatch, capsys
):
    """Module execution reports a closed boundary and starts nothing."""
    monkeypatch.setattr(
        os,
        "environ",
        {"PATH": "synthetic-path", "USAJOBS_USER_AGENT": USER_AGENT},
    )
    reader = Mock(
        side_effect=windows_credentials.WindowsCredentialError(
            "No Windows Generic credential named '" + APPROVED_TARGET + "' was found."
        )
    )
    monkeypatch.setattr(
        windows_credentials, "read_generic_credential", reader, raising=False
    )
    monkeypatch.setattr(
        subprocess,
        "run",
        Mock(side_effect=AssertionError("Unexpected application start")),
    )
    exited = _run_as_main_script(
        monkeypatch, [str(launch_windows._app_path())]
    )
    assert exited.code == 2
    captured = capsys.readouterr()
    assert "Local launch unavailable" in captured.err
    assert APPROVED_TARGET in captured.err
    assert SYNTHETIC_KEY not in captured.out + captured.err


def test_module_import_alone_executes_nothing(monkeypatch: pytest.MonkeyPatch):
    """Importing or running the module under another name starts nothing."""
    monkeypatch.setattr(
        subprocess,
        "run",
        Mock(side_effect=AssertionError("Unexpected application start")),
    )
    runpy.run_module("job_hunt_assistant.launch_windows", run_name="imported_module")


def test_documented_command_help_runs_in_a_child_process():
    """The documented entry point answers --help in a separate interpreter."""
    completed = subprocess.run(
        [sys.executable, "-m", "job_hunt_assistant.launch_windows", "--help"],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
    )
    assert completed.returncode == 0
    assert APPROVED_TARGET in completed.stdout
    assert "no secret is printed" in completed.stdout
    assert SYNTHETIC_KEY not in completed.stdout + completed.stderr
    assert "streamlit" not in completed.stdout.lower().replace(
        "streamlit run streamlit_app.py", ""
    )


def test_control_character_user_agent_fails_closed_through_the_contract(
    boundary, monkeypatch: pytest.MonkeyPatch
):
    """A user agent with control characters is rejected before any launch."""
    recorder = Mock(side_effect=AssertionError("Unexpected application start"))
    monkeypatch.setattr(subprocess, "run", recorder)
    environment = {
        **BASE_ENVIRONMENT,
        "USAJOBS_USER_AGENT": "agent\nwith-newline",
    }
    with pytest.raises(launch_windows.LaunchError) as caught:
        launch_windows.launch(environ=environment)
    message = str(caught.value)
    assert "Remove control characters from USAJOBS_USER_AGENT" in message
    assert SYNTHETIC_KEY not in message
    recorder.assert_not_called()


@pytest.mark.parametrize("credential", ["", "   ", "key\nwith-newline"])
def test_blank_or_invalid_credential_fails_closed_through_the_contract(
    monkeypatch: pytest.MonkeyPatch, credential
):
    """An unusable retrieved key is rejected before any launch.

    A non-text credential cannot reach this boundary at all, because the
    credential adapter's return type is ``str``.
    """
    reader = Mock(return_value=credential)
    monkeypatch.setattr(
        windows_credentials, "read_generic_credential", reader, raising=False
    )
    recorder = Mock(side_effect=AssertionError("Unexpected application start"))
    monkeypatch.setattr(subprocess, "run", recorder)
    with pytest.raises(launch_windows.LaunchError) as caught:
        launch_windows.launch(environ=dict(BASE_ENVIRONMENT))
    message = str(caught.value)
    assert "USAJOBS_API_KEY" in message
    assert "Set USAJOBS_API_KEY" in message or (
        "Remove control characters from USAJOBS_API_KEY" in message
    )
    recorder.assert_not_called()


def test_validation_failures_never_start_the_application(
    boundary, monkeypatch: pytest.MonkeyPatch
):
    """A validation failure leaves the process seam untouched."""
    recorder = Mock(return_value=0)
    monkeypatch.setattr(subprocess, "run", recorder)
    environment = {**BASE_ENVIRONMENT, "USAJOBS_USER_AGENT": "agent\ttab"}
    with pytest.raises(launch_windows.LaunchError):
        launch_windows.launch(environ=environment)
    recorder.assert_not_called()


def test_fresh_runpy_instance_cannot_start_real_streamlit(
    boundary, monkeypatch: pytest.MonkeyPatch
):
    """A runpy-executed copy is refused even with no explicit spawn fake.

    Fresh module instances define their own process seam, so the process-level
    boundary is the protection that a forgotten fake cannot skip. The observer
    records the command and then hands it to the installed guard, so the launch
    that would have started real Streamlit is proven and then refused.
    """
    before = dict(os.environ)
    executed: dict[str, Any] = {}
    guarded = subprocess.run

    def observing_run(command, *args: Any, **kwargs: Any):
        executed["command"] = list(command)
        return guarded(command, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", observing_run)
    with pytest.raises(pytest.fail.Exception, match="real Streamlit"):
        _run_as_main_script(
            monkeypatch, [str(launch_windows._app_path())]
        )
    assert "streamlit" in executed["command"]
    assert dict(os.environ) == before
