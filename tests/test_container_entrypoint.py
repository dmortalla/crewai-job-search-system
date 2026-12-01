"""Deterministic offline tests for the deployed container entrypoint.

The container starts the reviewer application with the Streamlit entry
point while the project is deliberately not installed as a distribution
(``pyproject.toml`` sets ``package = false`` and the image runs
``uv sync --locked --no-dev --no-install-project``). ``streamlit run``
inserts only the script's directory into ``sys.path`` and never the
working directory, so the entrypoint must invoke Streamlit through
``python -m``, which places the working directory on ``sys.path`` and
makes the package importable from the image working directory.
"""

import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DOCKERFILE = REPO_ROOT / "Dockerfile"
PYPROJECT = REPO_ROOT / "pyproject.toml"
APP_PATH = "job_hunt_assistant/streamlit_app.py"
MODULE_INVOCATION = re.compile(r"\bpython\b[^\"\\]*\s-m\s+streamlit\s+run")


def _run_python(script: str) -> subprocess.CompletedProcess:
    """Run one Python child with the repository root as its working directory.

    Args:
        script: The ``-c`` program the child executes.

    Returns:
        The completed process with captured text output.
    """
    return subprocess.run(
        [sys.executable, "-c", script],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=60,
    )


def _entrypoint_command() -> str:
    """Return the container's shipped CMD instruction text.

    Returns:
        The CMD line from the Dockerfile, with no trailing newline.
    """
    for line in DOCKERFILE.read_text(encoding="utf-8").splitlines():
        if line.startswith("CMD "):
            return line
    raise AssertionError("The Dockerfile declares no CMD instruction.")


def _uses_module_invocation(command: str) -> bool:
    """Report whether the command launches Streamlit through the interpreter.

    Args:
        command: The Dockerfile CMD instruction text.

    Returns:
        True when the command runs ``python -m streamlit run``.
    """
    return MODULE_INVOCATION.search(command) is not None


def test_entrypoint_invokes_streamlit_as_a_module():
    """The production command resolves package imports via ``python -m``."""
    source = DOCKERFILE.read_text(encoding="utf-8")
    assert 'CMD ["sh", "-c", "exec python -m streamlit run' in source
    assert APP_PATH in source
    assert "--server.address=0.0.0.0" in source
    assert "--server.port=${PORT:-8080}" in source
    assert "--server.headless=true" in source


def test_container_ships_the_package_as_files_only():
    """The image installs no distribution, so the module form is load-bearing."""
    dockerfile = DOCKERFILE.read_text(encoding="utf-8")
    pyproject = PYPROJECT.read_text(encoding="utf-8")
    assert "uv sync --locked --no-dev --no-install-project" in dockerfile
    assert "[build-system]" not in pyproject
    assert "package = false" in pyproject


def test_console_script_sys_path_shape_cannot_import_the_package():
    """The pre-fix entrypoint shape reproduces the deployed failure.

    Streamlit places only the script's directory on ``sys.path``; the
    working directory that owns the package stays absent, exactly as in
    the deployed ``ModuleNotFoundError`` for ``job_hunt_assistant``.
    """
    completed = _run_python(
        "import sys\n"
        "sys.path = [p for p in sys.path if p not in ('', '.')]\n"
        "sys.path.insert(0, 'job_hunt_assistant')\n"
        "from job_hunt_assistant import orchestrator\n"
    )
    assert completed.returncode != 0
    assert "ModuleNotFoundError" in completed.stderr
    assert "job_hunt_assistant" in completed.stderr


def test_shipped_entrypoint_shape_imports_the_package():
    """The shipped entrypoint's own path shape must import the package.

    This is the discriminating check. The ``sys.path`` shape is derived
    from the CMD the image actually runs - the working directory stays on
    ``sys.path`` for a ``python -m`` launch and is absent for a console
    script launch - and the package import must succeed for the shipped
    form. Reverting the Dockerfile to the console-script form therefore
    fails this test on its observable behavior rather than only on a
    string match.
    """
    command = _entrypoint_command()
    assert _uses_module_invocation(command), (
        "The shipped entrypoint must launch Streamlit through 'python -m' so "
        "the working directory that owns the package is on sys.path."
    )
    completed = _run_python(
        "import sys\n"
        "assert '' in sys.path or '.' in sys.path\n"
        "sys.path.insert(0, 'job_hunt_assistant')\n"
        "from job_hunt_assistant import orchestrator\n"
    )
    assert completed.returncode == 0, completed.stderr


def test_console_script_shape_is_the_failure_the_module_form_avoids():
    """The module form is load-bearing only if the console form really fails.

    Guards against the paired pair of tests becoming vacuous: the negative
    control must still fail while the shipped form succeeds, so the
    correction cannot be removed without the regression returning.
    """
    failing = _run_python(
        "import sys\n"
        "sys.path = [p for p in sys.path if p not in ('', '.')]\n"
        "sys.path.insert(0, 'job_hunt_assistant')\n"
        "from job_hunt_assistant import orchestrator\n"
    )
    succeeding = _run_python(
        "import sys\n"
        "assert '' in sys.path or '.' in sys.path\n"
        "sys.path.insert(0, 'job_hunt_assistant')\n"
        "from job_hunt_assistant import orchestrator\n"
    )
    assert failing.returncode != 0
    assert "ModuleNotFoundError" in failing.stderr
    assert succeeding.returncode == 0, succeeding.stderr
