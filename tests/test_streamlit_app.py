"""Deterministic offline tests for the reviewer-facing Streamlit application.

Tests drive the real presentation module through Streamlit's AppTest harness
and prove that accepted Story 1-7 seams are used rather than reimplemented.
Every test keeps runtime artifacts inside pytest temporary directories and
never reaches the network, a provider, or a credential store.
"""

import subprocess
import tempfile
from pathlib import Path
from typing import Any

import pytest
from streamlit.testing.v1 import AppTest

from job_hunt_assistant import orchestrator
from job_hunt_assistant.agents.jd_analyst import REPORT_SECTIONS
from job_hunt_assistant.agents.messaging_agent import validate_messaging_output
from job_hunt_assistant.agents.resume_cl_agent import (
    COVER_LETTER_MARKER,
    RESUME_MARKER,
    parse_resume_cl_output,
)
from job_hunt_assistant.utils import tracking, usajobs_api
from job_hunt_assistant.utils.usajobs_api import USAJobsJob

REPO_ROOT = Path(__file__).resolve().parents[1]
APP_PATH = REPO_ROOT / "job_hunt_assistant" / "streamlit_app.py"
TIMEOUT = 90.0
DEMO_MODE = "Deterministic demo (no credentials, synthetic data)"
LIVE_MODE = "Live (credentials required)"
KEYWORD = "Synthetic Analyst"
LOCATION = "remote"
FIRST_JOB = "DEMO-JOB-0001"
SECOND_JOB = "DEMO-JOB-0002"
CREDENTIAL_ENV = (
    "GEMINI_API_KEY",
    "USAJOBS_API_KEY",
    "GOOGLE_API_KEY",
    "GOOGLE_APPLICATION_CREDENTIALS",
)


def _demo_jobs() -> tuple[USAJobsJob, ...]:
    """Return synthetic jobs for mocks that drive the live-mode path."""

    def _synthetic(index: int) -> USAJobsJob:
        return USAJobsJob(
            job_id=f"DEMO-JOB-{index:04d}",
            title=f"Synthetic Analyst {index} (Mock)",
            url="",
            agency="Synthetic Sample Agency (Mock)",
            location="Remote (Mock)",
            qualifications="Synthetic qualification text.",
            summary="Synthetic job summary text.",
            duties="Synthetic duty text.",
            requirements="Synthetic requirement text.",
        )

    return tuple(_synthetic(index) for index in range(1, 6))


def _redirect(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Send private runtime artifacts to pytest storage.

    The application creates its per-session directory through the imported
    ``tempfile`` module, whose attributes are shared with the executed script,
    so redirecting ``tempfile.mkdtemp`` reaches every session the harness
    runs. The tracking default stays redirected for tests that call the
    tracking layer directly.

    Args:
        tmp_path: pytest's per-test temporary directory.
        monkeypatch: Fixture used for the redirections.

    Returns:
        The redirected parent directory that now owns session storage.
    """
    directory = tmp_path / "runtime"
    real_mkdtemp = tempfile.mkdtemp

    def _factory(*args: Any, **kwargs: Any) -> str:
        directory.mkdir(parents=True, exist_ok=True)
        return real_mkdtemp(prefix="jobsearch-session-test-", dir=str(directory))

    monkeypatch.setattr(tempfile, "mkdtemp", _factory)
    monkeypatch.setattr(tracking, "DEFAULT_DATA_DIR", directory)
    return directory


def _runtime_snap(directory: Path) -> list[tuple[str, int]]:
    """Return a stable file listing for a runtime directory.

    Args:
        directory: Directory to inspect.

    Returns:
        Relative names with sizes, in stable order.
    """
    if not directory.exists():
        return []
    return [
        (str(path.relative_to(directory)), path.stat().st_size)
        for path in sorted(directory.rglob("*"))
        if path.is_file()
    ]


class _RejectLive:
    """Reject any accepted live retrieval or generation attempt."""

    def __init__(self) -> None:
        """Start with an empty call record."""
        self.calls = 0

    def search(self, *args: Any, **kwargs: Any) -> Any:
        """Record, then reject an attempted live retrieval.

        Args:
            *args: Forwarded positional arguments.
            **kwargs: Forwarded keyword arguments.

        Raises:
            AssertionError: Always, because no live call is authorized.
        """
        self.calls += 1
        raise AssertionError("Live USAJobs retrieval must not run.")

    def generate(self, **kwargs: Any) -> Any:
        """Record, then reject an attempted live model generation.

        Args:
            **kwargs: Forwarded keyword arguments.

        Raises:
            AssertionError: Always, because no live call is authorized.
        """
        self.calls += 1
        raise AssertionError("Live model generation must not run.")

    def assert_never_called(self) -> None:
        """Require that no live call was attempted.

        Raises:
            AssertionError: When a live call was attempted.
        """
        assert self.calls == 0


class _RecordLive:
    """Record accepted live calls and return controlled synthetic output."""

    def __init__(self, jobs: Any) -> None:
        """Start recording and store the synthetic jobs to return.

        Args:
            jobs: Records the mock retrieval returns.
        """
        self.jobs = list(jobs)
        self.search_calls: list[dict[str, Any]] = []
        self.workflow_calls: list[dict[str, Any]] = []

    def search(self, *args: Any, **kwargs: Any) -> list[USAJobsJob]:
        """Record the accepted retrieval arguments and return the jobs.

        Args:
            *args: Positional arguments from the interface.
            **kwargs: Keyword arguments from the interface.

        Returns:
            The stored synthetic announcement records.
        """
        self.search_calls.append(dict(kwargs))
        return list(self.jobs)

    def generate(self, **kwargs: Any) -> orchestrator.WorkflowResult:
        """Record the accepted workflow arguments and return mock material.

        Args:
            **kwargs: Keyword arguments from the interface.

        Returns:
            A WorkflowResult whose prose labels itself as a mock.
        """
        self.workflow_calls.append(dict(kwargs))
        banner = "SYNTHETIC MOCK PROSE: not a live provider result."
        return orchestrator.WorkflowResult(
            banner,
            f"{banner}\nMock summary",
            f"{banner}\nMock cover letter",
            f"{banner}\nMock message",
        )


def _app_run() -> AppTest:
    """Launch one fresh application run against the real module file.

    Returns:
        The running application instance.
    """
    return AppTest.from_file(APP_PATH, default_timeout=TIMEOUT).run(timeout=TIMEOUT)


def _guard_live(monkeypatch: pytest.MonkeyPatch) -> _RejectLive:
    """Reject every accepted live retrieval and generation seam.

    Args:
        monkeypatch: Fixture used to install the seam guards.

    Returns:
        The guard used to assert that no live call was attempted.
    """
    guard = _RejectLive()
    monkeypatch.setattr(usajobs_api, "fetch_usajobs", guard.search)
    monkeypatch.setattr(orchestrator, "run_job_search", guard.generate)
    return guard


def _search(
    at: AppTest, keyword: str = KEYWORD, location: str = LOCATION
) -> AppTest:
    """Enter the search text and press the search control.

    Args:
        at: The running application instance.
        keyword: Keyword text to enter.
        location: Location text to enter.

    Returns:
        The running instance after the search rerun.
    """
    at.text_input(key="keyword").set_value(keyword).run(timeout=TIMEOUT)
    at.text_input(key="location").set_value(location).run(timeout=TIMEOUT)
    at.button(key="search::run").click().run(timeout=TIMEOUT)
    return at


def _select(at: AppTest, count: int | None = None) -> AppTest:
    """Select the offered jobs, or the first ``count`` of them.

    Args:
        at: The running application instance.
        count: Optional maximum number of jobs to select for a test.

    Returns:
        The running instance after the selection rerun.
    """
    options = list(at.multiselect[0].options)
    if count is not None:
        options = options[:count]
    at.multiselect[0].set_value(options).run(timeout=TIMEOUT)
    return at


def _generate(at: AppTest) -> AppTest:
    """Press the explicit generate control.

    Args:
        at: The running application instance.

    Returns:
        The running instance after the generation rerun.
    """
    at.button(key="generate::run").click().run(timeout=TIMEOUT)
    return at


def _save(at: AppTest, job_id: str = FIRST_JOB) -> AppTest:
    """Press one explicit preparation-save control.

    Args:
        at: The running application instance with a generated draft.
        job_id: Identifier of the job whose draft is saved.

    Returns:
        The running instance after the save rerun.
    """
    at.button(key=f"save::{job_id}").click().run(timeout=TIMEOUT)
    return at


def _page_text(at: AppTest) -> str:
    """Return every text body and label the interface rendered.

    Args:
        at: The running application instance.

    Returns:
        One joined string used for wording and boundary assertions. Rendered
        tables contribute every cell, so history rows are verifiable by word.
    """
    lines: list[str] = []
    for group in (
        at.markdown,
        at.caption,
        at.title,
        at.subheader,
        at.text,
        at.info,
        at.warning,
        at.error,
        at.success,
    ):
        lines.extend(str(element.value) for element in group)
    for table in at.table:
        frame = table.value
        for position in frame.index:
            for column in frame.columns:
                lines.append(f"{column}: {frame.at[position, column]}")
    for widgets in (
        at.text_input,
        at.text_area,
        at.button,
        at.download_button,
    ):
        lines.extend(str(widget.label) for widget in widgets)
    return "\n".join(lines)


def test_app_module_imports_without_external_side_effects(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Importing the module may not search, generate, or write artifacts."""
    directory = _redirect(tmp_path, monkeypatch)
    guard = _guard_live(monkeypatch)
    before = _runtime_snap(directory)

    import job_hunt_assistant.streamlit_app as module

    assert callable(module.main)
    guard.assert_never_called()
    assert _runtime_snap(directory) == before
    assert len(module._demo_jobs()) == 5


def test_deterministic_mode_needs_no_credentials(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Mode selection, search, and generation all run with no credentials."""
    directory = _redirect(tmp_path, monkeypatch)
    for name in CREDENTIAL_ENV:
        monkeypatch.delenv(name, raising=False)
    guard = _guard_live(monkeypatch)
    at = _search(_app_run())
    at = _select(at)
    at = _generate(at)
    guard.assert_never_called()
    assert at.session_state["generated_results"]
    assert not any(
        path.suffix == ".txt" for path in directory.rglob("*.txt")
    )


def test_deterministic_mode_makes_no_network_or_provider_call(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """No live call, no exception, and all four draft blocks are present."""
    directory = _redirect(tmp_path, monkeypatch)
    guard = _guard_live(monkeypatch)
    monkeypatch.setattr(tracking, "save_cover_letter_file", guard.search)
    monkeypatch.setattr(tracking, "log_application", guard.generate)
    before = _runtime_snap(directory)
    at = _search(_app_run())
    at = _select(at)
    at = _generate(at)
    guard.assert_never_called()
    assert at.exception == []
    assert len(at.download_button) >= 4
    assert _runtime_snap(directory) == before


def test_deterministic_prose_is_labeled_as_synthetic_not_live(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Deterministic output states its own demo provenance clearly."""
    _redirect(tmp_path, monkeypatch)
    _guard_live(monkeypatch)
    banner = "\n".join(str(element.value) for element in _app_run().info)
    assert "Deterministic demo mode" in banner
    assert "No USAJobs, Gemini, or other network request is made" in banner
    at = _generate(_select(_search(_app_run())))
    body = "\n".join(str(element.value) for element in at.markdown)
    assert "DETERMINISTIC REVIEWER DEMO" in body
    assert "not produced by Gemini or CrewAI live inference" in body
    assert at.warning


def test_live_mode_is_visibly_distinct_and_opt_in(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Live mode is labelled, distinct, and starts nothing by itself."""
    directory = _redirect(tmp_path, monkeypatch)
    guard = _guard_live(monkeypatch)
    before = _runtime_snap(directory)
    at = _app_run()
    radios = at.sidebar.radio[0]
    assert DEMO_MODE in radios.options
    assert LIVE_MODE in radios.options
    assert radios.value == DEMO_MODE
    guard.assert_never_called()
    at.sidebar.radio[0].set_value(LIVE_MODE).run(timeout=TIMEOUT)
    guard.assert_never_called()
    warning = "\n".join(str(element.value) for element in at.warning)
    assert "Live mode" in warning
    assert "Nothing runs until you press the matching button" in warning
    assert at.session_state["search_results"] == []
    assert at.session_state["generated_results"] == {}
    assert _runtime_snap(directory) == before


def test_search_and_generation_inputs_exist_and_are_explicit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Keyword, location, resume, and bio inputs exist but act on demand."""
    _redirect(tmp_path, monkeypatch)
    guard = _guard_live(monkeypatch)
    at = _app_run()
    assert {element.label for element in at.text_input} >= {"Keyword", "Location"}
    assert {element.label for element in at.text_area} >= {
        "Resume text",
        "Professional bio",
    }
    caption = "\n".join(str(element.value) for element in at.caption)
    assert "grounding evidence" in caption
    at.text_input(key="keyword").set_value(KEYWORD).run(timeout=TIMEOUT)
    at.text_input(key="location").set_value(LOCATION).run(timeout=TIMEOUT)
    assert at.multiselect == []
    guard.assert_never_called()
    at = _search(at)
    at = _select(at, count=2)
    assert at.session_state["generated_results"] == {}
    guard.assert_never_called()
    at = _generate(at)
    assert len(at.session_state["generated_results"]) == 2
    guard.assert_never_called()


def test_search_offers_five_results_and_one_or_many_select(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """The search offers five synthetic jobs and supports any selection."""
    _redirect(tmp_path, monkeypatch)
    _guard_live(monkeypatch)
    at = _app_run()
    assert at.multiselect == []
    at = _search(at)
    assert len(at.multiselect[0].options) == 5
    at = _select(at, count=1)
    assert len(at.session_state["selected_jobs"]) == 1
    at = _select(at)
    assert len(at.session_state["selected_jobs"]) == 5


def test_empty_search_result_is_explained(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """An empty retrieval result is explained, never silently ignored."""
    _redirect(tmp_path, monkeypatch)
    recorded = _RecordLive([])
    monkeypatch.setattr(usajobs_api, "fetch_usajobs", recorded.search)
    at = _app_run()
    at.sidebar.radio[0].set_value(LIVE_MODE).run(timeout=TIMEOUT)
    at = _search(at)
    rendered = [str(element.value) for element in at.info]
    assert any("No matching announcements" in value for value in rendered)
    assert at.session_state["search_results"] == []


def test_usajobs_failure_is_content_safe(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """A retrieval failure renders an accepted, content-safe message."""
    _redirect(tmp_path, monkeypatch)
    failure = usajobs_api.USAJobsError("USAJobs returned HTTP 503; wait.")
    monkeypatch.setattr(usajobs_api, "fetch_usajobs", _RejectError(failure).search)
    at = _app_run()
    at.sidebar.radio[0].set_value(LIVE_MODE).run(timeout=TIMEOUT)
    at = _search(at)
    rendered = "\n".join(str(element.value) for element in at.error)
    assert "HTTP 503" in rendered
    assert "synthetic-gemini-credential" not in rendered


class _RejectError:
    """Return the stored exception for a mocked live retrieval attempt."""

    def __init__(self, error: Exception) -> None:
        """Store the exception to raise.

        Args:
            error: Exception the interface must observe.
        """
        self.error = error

    def search(self, *args: Any, **kwargs: Any) -> Any:
        """Raise the stored exception instead of performing retrieval.

        Args:
            *args: Forwarded positional arguments.
            **kwargs: Forwarded keyword arguments.

        Raises:
            Exception: Always, the stored error.
        """
        raise self.error


def test_live_search_uses_the_accepted_usajobs_function(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """The accepted retrieval seam, not UI logic, performs the live search."""
    _redirect(tmp_path, monkeypatch)
    recorded = _RecordLive(_demo_jobs())
    monkeypatch.setattr(usajobs_api, "fetch_usajobs", recorded.search)
    at = _app_run()
    at.sidebar.radio[0].set_value(LIVE_MODE).run(timeout=TIMEOUT)
    at = _search(at)
    assert recorded.search_calls
    arguments = recorded.search_calls[-1]
    assert arguments["keyword"] == KEYWORD
    assert arguments["location"] == LOCATION
    assert arguments["results_per_page"] == 5
    assert at.session_state["search_results"]


def test_live_generation_uses_the_accepted_orchestrator_function(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """The accepted orchestration seam, not UI logic, builds every draft."""
    _redirect(tmp_path, monkeypatch)
    recorded = _RecordLive(_demo_jobs())
    monkeypatch.setattr(orchestrator, "run_job_search", recorded.generate)
    monkeypatch.setattr(usajobs_api, "fetch_usajobs", recorded.search)
    at = _app_run()
    at.sidebar.radio[0].set_value(LIVE_MODE).run(timeout=TIMEOUT)
    at = _search(at)
    selected = at.session_state["search_results"][0]
    at = _select(at, count=1)
    at.text_area(key="resume_text").set_value("Resume-only fact.").run(
        timeout=TIMEOUT
    )
    at.text_area(key="candidate_bio").set_value("Bio-only fact.").run(
        timeout=TIMEOUT
    )
    at = _generate(at)
    assert recorded.workflow_calls
    arguments = recorded.workflow_calls[-1]
    assert "Position title" in arguments["job_description"]
    assert arguments["resume_text"] == "Resume-only fact."
    assert arguments["user_bio"] == "Bio-only fact."
    assert arguments["agency_name"] == selected.agency
    assert selected.qualifications in arguments["job_description"]
    assert "Demo" not in arguments["job_description"]


def test_generation_exposes_all_four_accepted_outputs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Every retained block carries the four accepted WorkflowResult bodies."""
    _redirect(tmp_path, monkeypatch)
    _guard_live(monkeypatch)
    at = _generate(_select(_search(_app_run()), count=2))
    drafts = list(at.session_state["generated_results"].values())
    assert len(drafts) == 2
    record = drafts[-1]
    assert record.result.jd_analysis
    assert record.result.resume_summary
    assert record.result.cover_letter
    assert record.result.outreach_message
    body = "\n".join(str(element.value) for element in at.markdown)
    for heading in (
        "Job description analysis",
        "Tailored resume summary",
        "Cover letter",
        "Professional outreach draft",
    ):
        assert heading in body


def test_review_boundary_is_visible_and_no_send_control_exists(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Human review is required and no send, submit, or apply control exists."""
    _redirect(tmp_path, monkeypatch)
    _guard_live(monkeypatch)
    at = _generate(_select(_search(_app_run()), count=1))
    body = _page_text(at).lower()
    assert "draft for human review" in body
    assert "not submitted, sent, or approved" in body
    assert "save preparation materials" in body
    for phrase in (
        "submit application",
        "send application",
        "send message",
        "message recruiter",
        "apply now",
    ):
        assert phrase not in body


def test_generation_does_not_persist_implicitly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Generation and every rerun call no persistence seam and write nothing."""
    directory = _redirect(tmp_path, monkeypatch)
    guard = _guard_live(monkeypatch)
    monkeypatch.setattr(tracking, "save_cover_letter_file", guard.search)
    monkeypatch.setattr(tracking, "log_application", guard.generate)
    before = _runtime_snap(directory)

    at = _search(_app_run())
    at = _select(at, count=1)
    at = _generate(at)
    at.run(timeout=TIMEOUT)
    at.run(timeout=TIMEOUT)
    session_dir = at.session_state["session_storage_dir"]

    guard.assert_never_called()
    assert _runtime_snap(directory) == before
    assert not list((session_dir / "cover_letters").glob("*.txt"))
    assert tracking.read_application_history(data_dir=session_dir) == []
    assert tracking.read_application_history() == []


def test_one_explicit_save_writes_one_record_and_one_artifact(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """An explicit save calls the accepted tracking layer exactly once."""
    directory = _redirect(tmp_path, monkeypatch)
    _guard_live(monkeypatch)
    at = _search(_app_run())
    at = _select(at, count=1)
    at = _generate(at)
    session_dir = at.session_state["session_storage_dir"]
    assert tracking.read_application_history(data_dir=session_dir) == []
    at = _save(at)
    records = tracking.read_application_history(data_dir=session_dir)
    assert len(records) == 1
    letters = list((session_dir / "cover_letters").glob("*.txt"))
    assert len(letters) == 1
    assert records[0].cover_letter_artifact == letters[0].name
    assert records[0].status == tracking.PREPARATION_STATUS
    flag = at.session_state["persisted_artifacts"]
    assert list(flag) == [FIRST_JOB]
    assert tracking.read_application_history() == []
    assert _runtime_snap(directory)


def test_repeated_reruns_do_not_duplicate_a_saved_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Ordinary reruns neither repeat a search, nor rerun, nor duplicate."""
    directory = _redirect(tmp_path, monkeypatch)
    _guard_live(monkeypatch)
    at = _app_run()
    at = _search(at)
    at = _select(at, count=1)
    at = _generate(at)
    session_dir = at.session_state["session_storage_dir"]
    before = _runtime_snap(directory)
    at = _save(at)
    records = tracking.read_application_history(data_dir=session_dir)
    at.run(timeout=TIMEOUT)
    assert at.session_state["session_storage_dir"] == session_dir
    flag = dict(at.session_state["persisted_artifacts"])
    assert list(flag) == [FIRST_JOB]
    save_keys = [
        element.key
        for element in at.button
        if element.key and element.key.startswith("save::")
    ]
    assert f"save::{FIRST_JOB}" not in save_keys
    confirmation = "\n".join(str(element.value) for element in at.info)
    assert "Preparation materials saved" in confirmation
    for _ in range(3):
        at.run(timeout=TIMEOUT)
        assert tracking.read_application_history(data_dir=session_dir) == records
        assert dict(at.session_state["persisted_artifacts"]) == flag
        assert len(list((session_dir / "cover_letters").glob("*.txt"))) == 1
        assert at.session_state["session_storage_dir"] == session_dir
        assert f"save::{FIRST_JOB}" not in [
            element.key for element in at.button if element.key
        ]
    assert _runtime_snap(directory) != before


def test_cover_letter_download_is_offered(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """The generated cover letter and its companions are downloadable."""
    _redirect(tmp_path, monkeypatch)
    _guard_live(monkeypatch)
    at = _generate(_select(_search(_app_run()), count=1))
    labels = {element.label for element in at.download_button}
    assert "Cover letter" in labels
    assert "Resume summary" in labels
    assert "Job analysis" in labels
    assert "Outreach draft" in labels
    assert len(at.download_button) >= 4
    cover = at.download_button(key=f"download_cover::{FIRST_JOB}")
    assert cover.label == "Cover letter"
    assert cover.proto.url.endswith(".txt")
    assert not cover.proto.disabled


def test_download_names_are_safe_for_hostile_identifiers():
    """Download names keep a fixed shape with no traversal-capable fragment."""
    from job_hunt_assistant.streamlit_app import _download_name

    for hostile in (
        "1,2,3/x y",
        "DEMO-JOB-0001\nnewline",
        "path/../../outer",
        "back\\slash",
        "...",
        " ",
        "SECRET-RESUME-DETAIL",
    ):
        name = _download_name("cover_letter", hostile)
        assert "/" not in name
        assert "\\" not in name
        assert ".." not in name
        assert name.endswith(".txt")
        assert name.startswith("cover_letter_")
    assert _download_name("cover_letter", "").endswith("_draft.txt")


def test_independent_sessions_do_not_expose_saved_history(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Independent reviewer sessions must not expose saved history.

    Args:
        tmp_path: Isolated temporary storage for this test.
        monkeypatch: Fixture for storage redirection and live-call guards.
    """
    directory = _redirect(tmp_path, monkeypatch)
    guard = _guard_live(monkeypatch)

    session_a = _app_run()
    session_a = _search(session_a)
    session_a = _select(session_a, count=1)
    session_a = _generate(session_a)
    session_a = _save(session_a)

    storage_a = session_a.session_state["session_storage_dir"]
    assert storage_a.is_relative_to(directory)
    records = tracking.read_application_history(data_dir=storage_a)
    assert len(records) == 1
    saved_title = records[0].job_title
    assert saved_title in _page_text(session_a)
    letters_a = list((storage_a / "cover_letters").glob("*.txt"))
    assert len(letters_a) == 1
    assert records[0].cover_letter_artifact == letters_a[0].name
    assert tracking.read_application_history() == []

    session_b = _app_run()
    storage_b = session_b.session_state["session_storage_dir"]
    assert storage_b != storage_a
    assert storage_b.is_relative_to(directory)
    assert session_b.session_state["search_results"] == []
    assert session_b.session_state["generated_results"] == {}
    assert session_b.session_state["persisted_artifacts"] == {}
    assert tracking.read_application_history(data_dir=storage_b) == []
    assert not list((storage_b / "cover_letters").glob("*.txt"))
    assert saved_title not in _page_text(session_b), (
        "Independent session exposed another session's saved history."
    )
    guard.assert_never_called()


def _raise_mkdtemp_failure(*args: Any, **kwargs: Any) -> str:
    """Simulate an operating-system failure of the directory creation call.

    Args:
        *args: Forwarded positional arguments.
        **kwargs: Forwarded keyword arguments.

    Raises:
        OSError: Always, with a synthetic diagnostic that must never reach
            the reviewer-visible error text.
    """
    raise OSError("synthetic mkdtemp failure")


def test_session_directory_failure_renders_sanitized_history_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """A storage-directory failure stays sanitized in the history surface.

    Args:
        tmp_path: pytest's per-test temporary directory.
        monkeypatch: Fixture used for the redirections and seam guards.
    """
    directory = _redirect(tmp_path, monkeypatch)
    guard = _guard_live(monkeypatch)
    monkeypatch.setattr(tempfile, "mkdtemp", _raise_mkdtemp_failure)
    import job_hunt_assistant.streamlit_app as module

    with pytest.raises(tracking.TrackingStorageError):
        module._new_session_data_dir()

    at = _app_run()
    assert at.exception == []
    rendered = "\n".join(str(element.value) for element in at.error)
    assert "The preparation history could not be read" in rendered
    assert "check permissions" in rendered
    assert "synthetic mkdtemp failure" not in rendered
    assert str(directory) not in rendered
    assert tracking.read_application_history() == []
    assert _runtime_snap(directory) == []
    guard.assert_never_called()


def test_session_directory_failure_keeps_safe_save_behavior(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """The save path keeps its sanitized failure UX when storage fails.

    Args:
        tmp_path: pytest's per-test temporary directory.
        monkeypatch: Fixture used for the redirections and seam guards.
    """
    directory = _redirect(tmp_path, monkeypatch)
    guard = _guard_live(monkeypatch)
    monkeypatch.setattr(tempfile, "mkdtemp", _raise_mkdtemp_failure)
    at = _save(_generate(_select(_search(_app_run()), count=1)))
    assert at.exception == []
    rendered = "\n".join(str(element.value) for element in at.error)
    assert "The preparation record was not saved" in rendered
    assert "synthetic mkdtemp failure" not in rendered
    assert str(directory) not in rendered
    assert at.session_state["persisted_artifacts"] == {}
    assert tracking.read_application_history() == []
    assert _runtime_snap(directory) == []
    guard.assert_never_called()


def test_history_reads_accepted_story_records(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """The history surface reads and displays the accepted Story 7 rows."""
    directory = _redirect(tmp_path, monkeypatch)
    at = _app_run()
    session_dir = at.session_state["session_storage_dir"]
    tracking.log_application(
        "Stored Job", "Stored Agency", "Stored summary", data_dir=session_dir
    )
    at.run(timeout=TIMEOUT)
    body = _page_text(at)
    assert "Application Preparation History" in body
    assert "Stored Job" in body
    assert "Stored Agency" in body
    assert "materials_generated" in body
    assert "not saved" in body
    assert tracking.HISTORY_COLUMNS[4] == "cover_letter_artifact"
    assert (session_dir / "applications_log.csv").exists()
    assert tracking.read_application_history() == []
    assert _runtime_snap(directory)


def test_history_wording_never_claims_a_submission(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """History wording stays at preparation and never claims a submission."""
    _redirect(tmp_path, monkeypatch)
    _guard_live(monkeypatch)
    at = _save(_generate(_select(_search(_app_run()), count=1)))
    session_dir = at.session_state["session_storage_dir"]
    assert tracking.read_application_history(data_dir=session_dir)
    cells = []
    for table in at.table:
        frame = table.value
        for position in frame.index:
            for column in frame.columns:
                cells.append(f"{column}: {frame.at[position, column]}")
    table_text = "\n".join(cells).lower()
    assert "application preparation history" in _page_text(at).lower()
    assert "status: materials_generated" in table_text
    for phrase in ("applied", "submitted", "proof of contact"):
        assert phrase not in table_text
    caption = "\n".join(str(element.value) for element in at.caption).lower()
    for phrase in ("not applications, submissions", "proof of contact"):
        assert phrase in caption


def test_no_filesystem_path_is_displayed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Reviewer output shows only file names, never a server path."""
    directory = _redirect(tmp_path, monkeypatch)
    _guard_live(monkeypatch)
    at = _save(_generate(_select(_search(_app_run()), count=1)))
    session_dir = at.session_state["session_storage_dir"]
    body = _page_text(at)
    assert str(directory) not in body
    assert str(session_dir) not in body
    assert "cover_letter_" in body
    assert "cover_letters/" not in body
    assert str(REPO_ROOT) not in body


def test_candidate_inputs_are_never_persisted_implicitly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Resume and bio text are never written by generation or a rerun."""
    directory = _redirect(tmp_path, monkeypatch)
    _guard_live(monkeypatch)
    at = _app_run()
    at.text_area(key="resume_text").set_value("Resume-only fact.").run(
        timeout=TIMEOUT
    )
    at.text_area(key="candidate_bio").set_value("Bio-only fact.").run(
        timeout=TIMEOUT
    )
    at = _search(at)
    at = _select(at, count=1)
    at = _generate(at)
    at.run(timeout=TIMEOUT)
    written = "\n".join(
        path.read_text(encoding="utf-8", errors="ignore")
        for path in directory.rglob("*")
        if path.is_file()
    )
    assert "Resume-only fact." not in written
    assert "Bio-only fact." not in written


def test_no_secret_is_displayed_or_requested(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """The interface never shows, stores, or asks for a credential."""
    _redirect(tmp_path, monkeypatch)
    _guard_live(monkeypatch)
    at = _app_run()
    assert at.secrets == {}
    for name in CREDENTIAL_ENV:
        monkeypatch.delenv(name, raising=False)
    at = _generate(_select(_search(_app_run()), count=1))
    body = _page_text(at).lower()
    assert "api_key" not in body
    assert "gemini_api" not in body
    assert "byok" not in body
    assert "credential" not in {element.label.lower() for element in at.text_input}


def test_mocked_live_prose_cannot_be_read_as_live_evidence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Mocked output is clearly labeled, so it never reads as live evidence."""
    _redirect(tmp_path, monkeypatch)
    recorded = _RecordLive(_demo_jobs())
    monkeypatch.setattr(orchestrator, "run_job_search", recorded.generate)
    monkeypatch.setattr(usajobs_api, "fetch_usajobs", recorded.search)
    at = _app_run()
    at.sidebar.radio[0].set_value(LIVE_MODE).run(timeout=TIMEOUT)
    at = _select(_search(at), count=1)
    at.text_area(key="resume_text").set_value("Resume-only fact.").run(
        timeout=TIMEOUT
    )
    at.text_area(key="candidate_bio").set_value("Bio-only fact.").run(
        timeout=TIMEOUT
    )
    at = _generate(at)
    body = "\n".join(str(element.value) for element in at.markdown)
    assert "SYNTHETIC MOCK PROSE" in body
    assert "not a live provider result" in body


def test_accepted_story_contracts_remain_unchanged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Story 8 changes no accepted Story 1-7 contract surface."""
    _redirect(tmp_path, monkeypatch)
    _guard_live(monkeypatch)
    assert usajobs_api.MAX_RESULTS_PER_PAGE == 500
    assert tracking.PREPARATION_STATUS == "materials_generated"
    assert len(REPORT_SECTIONS) == 6
    assert isinstance(_demo_jobs(), tuple)
    assert parse_resume_cl_output(
        f"{RESUME_MARKER}\nS\n{COVER_LETTER_MARKER}\nL"
    ) == ("S", "L")
    assert validate_messaging_output("A short draft") == "A short draft"


def test_reviewer_tests_leave_no_tracked_runtime_artifacts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """No test artifact lands inside the tracked repository layout."""
    _redirect(tmp_path, monkeypatch)
    _guard_live(monkeypatch)
    tracked = REPO_ROOT / "job_hunt_assistant" / "data"
    at = _save(_generate(_select(_search(_app_run()), count=1)))
    assert at.session_state["persisted_artifacts"]
    tracked_paths = sorted(
        path.relative_to(tracked).as_posix()
        for path in tracked.rglob("*")
        if path.is_file()
    )
    assert tracked_paths == ["cover_letters/.gitkeep"]
    completed = subprocess.run(
        ["git", "ls-files", "job_hunt_assistant/data"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        pytest.skip("git is not available")
    assert completed.stdout.strip() == (
        "job_hunt_assistant/data/cover_letters/.gitkeep"
    )


def test_mode_switch_clears_previous_mode_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Switching modes drops results so no mode-foreign output remains."""
    _redirect(tmp_path, monkeypatch)
    _guard_live(monkeypatch)
    at = _generate(_select(_search(_app_run()), count=2))
    assert at.session_state["generated_results"]
    at.sidebar.radio[0].set_value(LIVE_MODE).run(timeout=TIMEOUT)
    assert at.session_state["search_results"] == []
    assert at.session_state["generated_results"] == {}
    assert at.session_state["persisted_artifacts"] == {}
    assert not list(
        (at.session_state["session_storage_dir"] / "cover_letters").glob("*.txt")
    )

def test_all_reviewer_actions_use_native_primary_button_type() -> None:
    """Keep the approved blue action hierarchy on native Streamlit controls."""
    source_path = (
        Path(__file__).parents[1]
        / "job_hunt_assistant"
        / "streamlit_app.py"
    )
    source = source_path.read_text(encoding="utf-8")

    assert source.count('type="primary"') == 7
    for key in (
        'download_cover::',
        'download_summary::',
        'download_analysis::',
        'download_outreach::',
    ):
        key_position = source.index(key)
        primary_position = source.index('type="primary"', key_position)
        assert primary_position - key_position < 100

def test_search_inputs_expose_real_editable_defaults(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Expose genuine search defaults instead of misleading placeholders."""
    _redirect(tmp_path, monkeypatch)
    at = _app_run()

    assert at.text_input(key="keyword").value == "analyst"
    assert at.text_input(key="location").value == "remote"
