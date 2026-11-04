"""Launch the reviewer application on Windows with Credential Manager data.

This is a local developer launch boundary only. It exists so one developer
can run the live reviewer path without placing a real secret in this
repository, in ordinary environment files, or in Windows persistent
environment storage.

The launcher reads the USAJobs API key from Windows Credential Manager, reads
USAJOBS_USER_AGENT from the existing process configuration boundary, validates
both with the accepted configuration contract, and starts the reviewer
application in a child process that receives the values. The parent process
environment, project files, and Windows persistent user or machine environment
are never modified, and the secret never reaches an exception, a log line, or
a displayed message.

Portable live configuration through environment variables continues to work
without this launcher, and deterministic reviewer mode never requires a
credential. The launcher grants no authority and performs no external action.
"""

import os
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path

from job_hunt_assistant.utils import windows_credentials
from job_hunt_assistant.utils.config import Configuration, ConfigurationError
from job_hunt_assistant.utils.windows_credentials import WindowsCredentialError

APP_MODULE = "streamlit_app.py"
USER_AGENT_ENV = "USAJOBS_USER_AGENT"
API_KEY_ENV = "USAJOBS_API_KEY"


class LaunchError(RuntimeError):
    """Report a local launch failure without exposing credential material."""


def _app_path() -> Path:
    """Return the reviewer application module this launcher starts.

    Returns:
        Absolute location of ``job_hunt_assistant/streamlit_app.py``.
    """
    return Path(__file__).resolve().parents[0] / APP_MODULE


def _application_command() -> list[str]:
    """Return the command that runs the accepted reviewer application.

    Returns:
        The child argv, using the current interpreter and the installed
        Streamlit entry point. No credential material belongs in the argv.
    """
    return [sys.executable, "-m", "streamlit", "run", str(_app_path())]


def _user_agent(environ: Mapping[str, str]) -> str:
    """Return the user agent configured in the process boundary.

    Args:
        environ: Caller-supplied process environment for isolated callers.

    Returns:
        The configured user-agent value, unchanged.

    Raises:
        ConfigurationError: The value is absent, blank, or not text. The
            message names the variable and never echoes caller data.
    """
    value = environ.get(USER_AGENT_ENV)
    if not isinstance(value, str) or not value.strip():
        raise ConfigurationError(
            f"{USER_AGENT_ENV} is not configured in this environment. Set it "
            "as a Windows user environment variable before launching."
        )
    return value


def _validated_configuration(environ: Mapping[str, str]) -> Configuration:
    """Assemble and validate the local credential boundary.

    Args:
        environ: Caller-supplied process environment for isolated callers.

    Returns:
        A configuration snapshot holding the Credential Manager key and the
        configured user agent, validated by the accepted contract.

    Raises:
        ConfigurationError: Either required value is missing, blank, or holds
            control characters unsafe for a request header.
        WindowsCredentialError: The credential target cannot be read.
    """
    user_agent = _user_agent(environ)
    api_key = windows_credentials.read_generic_credential()
    configuration = Configuration(
        usajobs_api_key=api_key,
        usajobs_user_agent=user_agent,
    )
    configuration.validate_usajobs()
    return configuration


def child_environment(
    api_key: str,
    user_agent: str,
    environ: Mapping[str, str] | None = None,
) -> dict[str, str]:
    """Return the environment for the launched process only.

    Args:
        api_key: Secret retrieved by this boundary.
        user_agent: User-agent value the accepted contract validated.
        environ: Base environment to copy, or None for the process environment.

    Returns:
        A copy of the base environment whose only overrides are the two
        accepted USAJobs values. Nothing is written to the caller's
        environment or to persistent Windows environment storage.

    Raises:
        LaunchError: A supplied value is empty or not text.
    """
    for name, value in (
        (API_KEY_ENV, api_key),
        (USER_AGENT_ENV, user_agent),
    ):
        if not isinstance(value, str) or not value.strip():
            raise LaunchError(f"Provide non-blank text for {name}.")
    base = dict(os.environ if environ is None else environ)
    base[API_KEY_ENV] = api_key
    base[USER_AGENT_ENV] = user_agent
    return base


def _spawn(command: list[str], environment: Mapping[str, str]) -> int:
    """Start the application process and wait for it to finish.

    Args:
        command: Child argv, free of credential material.
        environment: Child-only environment containing the credentials.

    Returns:
        The child process exit code, or 130 when the operator interrupted the
        launch.

    Raises:
        LaunchError: The child process could not be started. No credential
            value is carried in the exception.
    """
    try:
        return subprocess.run(command, env=dict(environment), check=False).returncode
    except KeyboardInterrupt:
        print("Launched application stopped by the operator.", file=sys.stderr)
        return 130
    except subprocess.SubprocessError:
        raise LaunchError(
            "The reviewer application could not be started; it may not be "
            "installed in this interpreter."
        ) from LaunchError("Sanitized local launch failure.")


def launch(environ: Mapping[str, str] | None = None) -> int:
    """Start the reviewer application with Credential Manager data.

    Args:
        environ: Optional process environment for isolated callers and tests.
            Defaults to the process environment. It is never modified.

    Returns:
        The child process exit code.

    Raises:
        LaunchError: The credential boundary is unusable or the child process
            could not be started. Messages never contain secret material.
    """
    base = os.environ if environ is None else environ
    try:
        configuration = _validated_configuration(base)
    except (WindowsCredentialError, ConfigurationError) as error:
        # Re-raised outside the handler so no credential material is chained.
        raise LaunchError(str(error)) from error
    environment = child_environment(
        api_key=configuration.usajobs_api_key or "",
        user_agent=configuration.usajobs_user_agent or "",
        environ=base,
    )
    return _spawn(_application_command(), environment)


def main() -> int:
    """Run the local Windows launcher.

    Returns:
        Zero for the inspection path or a clean application run, two when the
        local credential boundary is unusable, the child process exit code for
        a launched run, and 130 when the operator interrupts the launch.
    """
    if sys.argv[1:] == ["--help"]:
        print(
            "python -m job_hunt_assistant.launch_windows\n"
            f"Reads the Generic credential named "
            f"'{windows_credentials.CREDENTIAL_TARGET}' from Windows "
            "Credential Manager\n"
            f"and takes {USER_AGENT_ENV} from this environment.\n"
            "Starts the reviewer application in a child process; no secret is "
            "printed or stored."
        )
        return 0
    try:
        if sys.argv[1:]:
            raise ConfigurationError("Unsupported arguments: use --help.")
        return launch()
    except (WindowsCredentialError, ConfigurationError, LaunchError) as error:
        print(f"Local launch unavailable: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
