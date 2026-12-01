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

    def __init__(self, jobs: Any, total_matching: int = 12) -> None:
        """Start recording and store the synthetic jobs to return.

        Args:
            jobs: Records the mock retrieval returns.
            total_matching: Provider-reported total the mock result carries.
        """
        self.jobs = list(jobs)
        self.total_matching = total_matching
        self.search_calls: list[dict[str, Any]] = []
        self.workflow_calls: list[dict[str, Any]] = []

    def search(self, *args: Any, **kwargs: Any) -> usajobs_api.USAJobsSearchResult:
        """Record the accepted retrieval arguments and return the result.

        Args:
            *args: Positional arguments from the interface.
            **kwargs: Keyword arguments from the interface.

        Returns:
            The stored synthetic search result with its provider total.
        """
        self.search_calls.append(dict(kwargs))
        return usajobs_api.USAJobsSearchResult(
            jobs=tuple(self.jobs), total_matching=self.total_matching
        )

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


def test_approved_branding_elements_render(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """The approved branding hierarchy renders exactly as specified.

    Args:
        tmp_path: pytest's per-test temporary directory.
        monkeypatch: Fixture used for the redirections and seam guards.
    """
    _redirect(tmp_path, monkeypatch)
    _guard_live(monkeypatch)
    at = _app_run()
    assert [str(element.value) for element in at.title] == [
        "Federal Job Search & Application Assistant"
    ]
    merged_subtitle = (
        "A Grounded Multi-Agent AI System for Federal Job Discovery and "
        "Application Preparation — Powered by CrewAI, Gemini, and USAJOBS"
    )
    assert merged_subtitle in [str(element.value) for element in at.subheader]
    rendered = _page_text(at)
    assert (
        "A Grounded Multi-Agent AI System Powered by CrewAI, Gemini, "
        "and USAJOBS"
    ) not in rendered
    assert (
        "AI-powered federal job discovery and grounded application "
        "preparation."
    ) not in rendered
    captions = "\n".join(str(element.value) for element in at.caption)
    assert (
        "Search federal job openings through USAJOBS, analyze your "
        "qualifications, generate tailored application materials, and "
        "manage your application preparation history."
    ) in captions
    assert (
        "An independent application. Not affiliated with or endorsed by "
        "the U.S. government."
    ) in captions
    import job_hunt_assistant.streamlit_app as module

    assert module.APP_TITLE == "Federal Job Search & Application Assistant"
    assert module.APP_SUBTITLE == merged_subtitle


def test_candidate_text_area_instruction_suppression_is_scoped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """The Ctrl+Enter hint suppression targets only candidate text areas.

    Args:
        tmp_path: pytest's per-test temporary directory.
        monkeypatch: Fixture used for the redirections and seam guards.
    """
    _redirect(tmp_path, monkeypatch)
    guard = _guard_live(monkeypatch)
    at = _app_run()
    styles = [
        str(element.value)
        for element in at.markdown
        if "InputInstructions" in str(element.value)
    ]
    assert len(styles) == 1
    style = styles[0]
    assert "display:none" in style
    for key in ("resume_text", "candidate_bio", "keyword", "location"):
        assert f'.st-key-{key} [data-testid="InputInstructions"]' in style
    assert "stTextInput" not in style
    assert "stTextArea" not in style
    assert style.count("InputInstructions") == 4
    assert {element.label for element in at.text_area} >= {
        "Resume text",
        "Professional bio",
    }
    # Candidate input behavior is unchanged: entered values remain
    # available to the explicit generation control without any keyboard
    # submission step, and candidate text entry starts no provider work.
    at = _search(at)
    at = _select(at, count=1)
    at.text_area(key="resume_text").set_value("Resume-only fact.").run(
        timeout=TIMEOUT
    )
    at.text_area(key="candidate_bio").set_value("Bio-only fact.").run(
        timeout=TIMEOUT
    )
    at = _generate(at)
    assert at.session_state["generated_results"]
    draft = list(at.session_state["generated_results"].values())[0]
    assert draft.demo is True
    assert draft.result.resume_summary.startswith(
        "DETERMINISTIC REVIEWER DEMO:"
    )
    guard.assert_never_called()
    # Render placement: the style block precedes every affected input.
    source = (
        Path(__file__).parents[1] / "job_hunt_assistant" / "streamlit_app.py"
    ).read_text(encoding="utf-8")
    main_body = source[source.index("def main()"):]
    style_call = main_body.index("INPUT_INSTRUCTION_STYLE")
    assert style_call < main_body.index("_job_search_block(mode)")
    assert style_call < main_body.index("key=RESUME_KEY")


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
    recorded = _RecordLive([], total_matching=0)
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
    message = at.session_state["search_message"]
    assert "Retrieved 5 announcement(s) from USAJobs." in message
    assert "USAJOBS reports 12 total matching announcements." in message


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
    assert records[0].execution_mode == tracking.EXECUTION_MODE_DETERMINISTIC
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
        "Stored Job",
        "Stored Agency",
        "Stored summary",
        execution_mode=tracking.EXECUTION_MODE_DETERMINISTIC,
        data_dir=session_dir,
    )
    at.run(timeout=TIMEOUT)
    body = _page_text(at)
    assert "Application Preparation History" in body
    assert "Stored Job" in body
    assert "Stored Agency" in body
    assert "materials_generated" in body
    assert "not saved" in body
    assert "Execution mode: deterministic." in body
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


def test_mode_change_establishes_a_fresh_working_context(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Both mode transitions clear transient state and reset working inputs.

    Args:
        tmp_path: pytest's per-test temporary directory.
        monkeypatch: Fixture used for the redirections and seam guards.
    """
    _redirect(tmp_path, monkeypatch)
    guard = _guard_live(monkeypatch)
    at = _generate(_select(_search(_app_run()), count=1))
    at.text_input(key="keyword").set_value("custom keyword").run(timeout=TIMEOUT)
    at.text_input(key="location").set_value("custom location").run(timeout=TIMEOUT)
    at.text_area(key="resume_text").set_value("Resume-only fact.").run(
        timeout=TIMEOUT
    )
    at.text_area(key="candidate_bio").set_value("Bio-only fact.").run(
        timeout=TIMEOUT
    )
    at.sidebar.radio[0].set_value(LIVE_MODE).run(timeout=TIMEOUT)
    assert at.session_state["search_results"] == []
    assert at.session_state["search_message"] == ""
    assert at.session_state["search_error"] == ""
    assert at.session_state["generated_results"] == {}
    assert at.session_state["generation_failures"] == {}
    assert at.session_state["persisted_artifacts"] == {}
    assert at.text_input(key="keyword").value == "analyst"
    assert at.text_input(key="location").value == "remote"
    assert at.text_area(key="resume_text").value == ""
    assert at.text_area(key="candidate_bio").value == ""
    assert at.multiselect == []
    guard.assert_never_called()
    at.sidebar.radio[0].set_value(DEMO_MODE).run(timeout=TIMEOUT)
    assert at.session_state["search_results"] == []
    assert at.session_state["generated_results"] == {}
    assert at.text_input(key="keyword").value == "analyst"
    assert at.text_input(key="location").value == "remote"
    assert at.text_area(key="resume_text").value == ""
    assert at.text_area(key="candidate_bio").value == ""
    at = _search(at)
    assert len(at.session_state["search_results"]) == 5
    guard.assert_never_called()


def test_same_mode_reruns_preserve_valid_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Ordinary reruns without a mode change keep valid working state.

    Args:
        tmp_path: pytest's per-test temporary directory.
        monkeypatch: Fixture used for the redirections and seam guards.
    """
    _redirect(tmp_path, monkeypatch)
    guard = _guard_live(monkeypatch)
    at = _generate(_select(_search(_app_run()), count=1))
    at.text_input(key="keyword").set_value("custom keyword").run(timeout=TIMEOUT)
    at.text_area(key="resume_text").set_value("Resume-only fact.").run(
        timeout=TIMEOUT
    )
    expected_results = list(at.session_state["search_results"])
    at.run(timeout=TIMEOUT)
    at.run(timeout=TIMEOUT)
    assert at.session_state["search_results"] == expected_results
    assert at.session_state["generated_results"]
    assert at.session_state["persisted_artifacts"] == {}
    assert at.text_input(key="keyword").value == "custom keyword"
    assert at.text_area(key="resume_text").value == "Resume-only fact."
    guard.assert_never_called()


def test_live_results_never_enter_the_deterministic_mode(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Live-mode results and drafts are dropped when the mode changes back.

    Args:
        tmp_path: pytest's per-test temporary directory.
        monkeypatch: Fixture used for the redirections and the live seams.
    """
    _redirect(tmp_path, monkeypatch)
    recorded = _RecordLive(_demo_jobs())
    monkeypatch.setattr(usajobs_api, "fetch_usajobs", recorded.search)
    monkeypatch.setattr(orchestrator, "run_job_search", recorded.generate)
    at = _app_run()
    at.sidebar.radio[0].set_value(LIVE_MODE).run(timeout=TIMEOUT)
    at = _search(at)
    assert len(at.session_state["search_results"]) == 5
    at = _select(at, count=1)
    at.text_area(key="resume_text").set_value("Resume-only fact.").run(
        timeout=TIMEOUT
    )
    at.text_area(key="candidate_bio").set_value("Bio-only fact.").run(
        timeout=TIMEOUT
    )
    at = _generate(at)
    assert at.session_state["generated_results"]
    assert len(recorded.search_calls) == 1
    assert len(recorded.workflow_calls) == 1
    at.sidebar.radio[0].set_value(DEMO_MODE).run(timeout=TIMEOUT)
    assert at.session_state["search_results"] == []
    assert at.session_state["search_message"] == ""
    assert at.session_state["search_error"] == ""
    assert at.session_state["generated_results"] == {}
    assert at.session_state["generation_failures"] == {}
    assert at.session_state["persisted_artifacts"] == {}
    assert at.multiselect == []
    assert "Synthetic Analyst 1 (Mock)" not in _page_text(at)
    assert at.text_area(key="resume_text").value == ""
    assert at.text_area(key="candidate_bio").value == ""
    # The mode change itself started no provider work of its own.
    assert len(recorded.search_calls) == 1
    assert len(recorded.workflow_calls) == 1


def test_history_presentation_is_mode_specific_and_preserved(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """History rows group by provenance and survive both mode transitions.

    Args:
        tmp_path: pytest's per-test temporary directory.
        monkeypatch: Fixture used for the redirections and seam guards.
    """
    _redirect(tmp_path, monkeypatch)
    _guard_live(monkeypatch)
    at = _app_run()
    session_dir = at.session_state["session_storage_dir"]
    path = session_dir / tracking.HISTORY_FILENAME
    legacy_row = (
        "2026-01-01T00:00:00+00:00,Legacy Job,Legacy Agency,Legacy summary,,"
        "materials_generated"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        ",".join(tracking.HISTORY_COLUMNS) + "\n" + legacy_row + "\n",
        encoding="utf-8",
    )
    tracking.log_application(
        "Demo Job",
        "Demo Agency",
        "Demo summary",
        execution_mode=tracking.EXECUTION_MODE_DETERMINISTIC,
        data_dir=session_dir,
    )
    tracking.log_application(
        "Live Job",
        "Live Agency",
        "Live summary",
        execution_mode=tracking.EXECUTION_MODE_LIVE,
        data_dir=session_dir,
    )
    at.run(timeout=TIMEOUT)
    body = _page_text(at)
    assert "Demo Job" in body
    assert "Live Job" not in body
    assert "Legacy Job" in body
    assert "1 saved record(s) belong to the other execution mode" in body
    assert "Unclassified history: 1 earlier record(s)" in body
    assert "never classified as live" in body
    at.sidebar.radio[0].set_value(LIVE_MODE).run(timeout=TIMEOUT)
    body = _page_text(at)
    assert "Live Job" in body
    assert "Demo Job" not in body
    assert "Legacy Job" in body
    records = tracking.read_application_history(data_dir=session_dir)
    assert [record.execution_mode for record in records] == [
        tracking.EXECUTION_MODE_UNKNOWN,
        tracking.EXECUTION_MODE_DETERMINISTIC,
        tracking.EXECUTION_MODE_LIVE,
    ]
    assert "Legacy Job" in path.read_text(encoding="utf-8")
    at.sidebar.radio[0].set_value(DEMO_MODE).run(timeout=TIMEOUT)
    body = _page_text(at)
    assert "Demo Job" in body
    assert "Live Job" not in body
    assert "Legacy Job" in body
    assert len(tracking.read_application_history(data_dir=session_dir)) == 3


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


_WORKING_INPUTS = (
    ("text_input", "keyword", "analyst"),
    ("text_input", "location", "remote"),
    ("text_area", "resume_text", ""),
    ("text_area", "candidate_bio", ""),
)


def _fill_working_inputs(at: AppTest, marker: str) -> AppTest:
    """Enter distinctive synthetic values into all four working inputs.

    Args:
        at: The running application instance.
        marker: Distinctive synthetic text embedded in every value.

    Returns:
        The running instance after the input reruns.
    """
    for kind, key, _ in _WORKING_INPUTS:
        getattr(at, kind)(key=key).set_value(f"{marker} {key}").run(
            timeout=TIMEOUT
        )
    return at


def _assert_inputs_reset_and_pushed_to_browser(at: AppTest) -> None:
    """Require server values AND the browser-bound protos to hold defaults.

    The rendered widget proto is what the server sends to the browser. Its
    ``set_value`` flag is the Streamlit 1.65.0 instruction that makes the
    frontend replace the text it is displaying; without it the browser keeps
    the stale text and sends it back on the next rerun.

    Args:
        at: The running instance right after a mode change.
    """
    for kind, key, default in _WORKING_INPUTS:
        widget = getattr(at, kind)(key=key)
        assert at.session_state[key] == default
        assert widget.value == default
        assert widget.proto.set_value is True
        assert widget.proto.value == default


def test_mode_reset_overrides_the_browser_held_values_in_both_directions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """A mode change pushes the reset defaults to the browser, both ways.

    Args:
        tmp_path: pytest's per-test temporary directory.
        monkeypatch: Fixture used for the redirections and the live seams.
    """
    _redirect(tmp_path, monkeypatch)
    recorded = _RecordLive(_demo_jobs())
    monkeypatch.setattr(usajobs_api, "fetch_usajobs", recorded.search)
    monkeypatch.setattr(orchestrator, "run_job_search", recorded.generate)
    at = _fill_working_inputs(_app_run(), "STALE-DEMO")
    at.sidebar.radio[0].set_value(LIVE_MODE).run(timeout=TIMEOUT)
    _assert_inputs_reset_and_pushed_to_browser(at)
    # A later roundtrip and search cannot restore the stale values.
    at.run(timeout=TIMEOUT)
    at.button(key="search::run").click().run(timeout=TIMEOUT)
    for kind, key, default in _WORKING_INPUTS:
        assert getattr(at, kind)(key=key).value == default
    assert recorded.search_calls == [
        {"keyword": "analyst", "location": "remote", "results_per_page": 5}
    ]
    # Generation consumes only the values entered after the mode change.
    at = _select(at, count=1)
    at.text_area(key="resume_text").set_value("FRESH-LIVE resume").run(
        timeout=TIMEOUT
    )
    at.text_area(key="candidate_bio").set_value("FRESH-LIVE bio").run(
        timeout=TIMEOUT
    )
    at = _generate(at)
    assert len(recorded.workflow_calls) == 1
    call = recorded.workflow_calls[0]
    assert call["resume_text"] == "FRESH-LIVE resume"
    assert call["user_bio"] == "FRESH-LIVE bio"
    assert "STALE" not in repr(recorded.workflow_calls)
    # Reverse direction, populated, back to deterministic mode.
    at = _fill_working_inputs(at, "STALE-LIVE")
    at.sidebar.radio[0].set_value(DEMO_MODE).run(timeout=TIMEOUT)
    _assert_inputs_reset_and_pushed_to_browser(at)
    assert at.session_state["generated_results"] == {}
    assert at.session_state["search_results"] == []
    # The mode changes themselves started no provider work.
    assert len(recorded.search_calls) == 1
    assert len(recorded.workflow_calls) == 1


def test_same_mode_reruns_never_override_browser_input(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Without a mode change the server never forces values onto the browser.

    Args:
        tmp_path: pytest's per-test temporary directory.
        monkeypatch: Fixture used for the redirections and seam guards.
    """
    _redirect(tmp_path, monkeypatch)
    guard = _guard_live(monkeypatch)
    at = _fill_working_inputs(_app_run(), "KEEP")
    at.run(timeout=TIMEOUT)
    for kind, key, _ in _WORKING_INPUTS:
        widget = getattr(at, kind)(key=key)
        assert widget.value == f"KEEP {key}"
        assert widget.proto.set_value is False
    guard.assert_never_called()


def _preview_rows(at: AppTest) -> list[dict[str, str]]:
    """Return the retrieved-vacancy preview rows, or an empty list.

    Args:
        at: The running application instance.

    Returns:
        One dictionary per preview row, keyed by column name.
    """
    for table in at.table:
        frame = table.value
        if "Announcement" in frame.columns:
            return [
                {column: str(frame.at[index, column]) for column in frame.columns}
                for index in frame.index
            ]
    return []


def test_retrieved_vacancy_preview_matches_the_selectable_results(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """The preview lists exactly the validated, selectable announcements.

    Args:
        tmp_path: pytest's per-test temporary directory.
        monkeypatch: Fixture used for the redirections and the live seams.
    """
    _redirect(tmp_path, monkeypatch)
    jobs = [
        *_demo_jobs()[:2],
        USAJobsJob(
            job_id="LIVE-NO-META",
            title="Synthetic Untagged Role (Mock)",
            url="",
            agency="",
            location="",
        ),
    ]
    recorded = _RecordLive(jobs, total_matching=42)
    monkeypatch.setattr(usajobs_api, "fetch_usajobs", recorded.search)
    monkeypatch.setattr(orchestrator, "run_job_search", recorded.generate)
    at = _app_run()
    at.sidebar.radio[0].set_value(LIVE_MODE).run(timeout=TIMEOUT)
    assert _preview_rows(at) == []
    at = _search(at)
    assert len(recorded.search_calls) == 1
    rows = _preview_rows(at)
    assert rows == [
        {
            "Announcement": job.job_id,
            "Job title": job.title,
            "Agency": job.agency or "Not listed",
            "Location": job.location or "Not listed",
        }
        for job in jobs
    ]
    assert list(at.multiselect[0].options) == [
        f"{row['Announcement']} | {row['Job title']}" for row in rows
    ]
    body = _page_text(at)
    assert "Retrieved 3 announcement(s)" in body
    assert "42 total matching" in body
    # Reruns and selection reuse the stored results: no further retrieval.
    at = _select(at, count=1)
    at.run(timeout=TIMEOUT)
    assert _preview_rows(at) == rows
    assert len(recorded.search_calls) == 1
    # The preview clears with the mode change.
    at.sidebar.radio[0].set_value(DEMO_MODE).run(timeout=TIMEOUT)
    assert _preview_rows(at) == []
    # Deterministic mode previews its synthetic announcements too.
    at.button(key="search::run").click().run(timeout=TIMEOUT)
    assert [row["Announcement"] for row in _preview_rows(at)] == [
        f"DEMO-JOB-{index:04d}" for index in range(1, 6)
    ]
    assert len(recorded.search_calls) == 1


@pytest.mark.parametrize(
    ("total_matching", "notice"),
    [
        (0, "No matching announcements were returned"),
        (37, "No announcements were returned in this page"),
    ],
)
def test_empty_live_search_shows_no_preview(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, total_matching: int, notice: str
):
    """An empty page preserves the validated total and omits the preview.

    Args:
        tmp_path: pytest's per-test temporary directory.
        monkeypatch: Fixture used for the redirections and the live seams.
        total_matching: Number of matches reported by USAJOBS.
        notice: Expected explanation of the empty page.
    """
    _redirect(tmp_path, monkeypatch)
    recorded = _RecordLive([], total_matching=total_matching)
    monkeypatch.setattr(usajobs_api, "fetch_usajobs", recorded.search)
    monkeypatch.setattr(orchestrator, "run_job_search", recorded.generate)
    at = _app_run()
    at.sidebar.radio[0].set_value(LIVE_MODE).run(timeout=TIMEOUT)
    at = _search(at)
    body = _page_text(at)
    assert notice in body
    assert "Retrieved 0 announcement(s)" in body
    assert f"USAJOBS reports {total_matching} total matching announcements." in body
    assert _preview_rows(at) == []
    assert at.multiselect == []
    assert len(recorded.search_calls) == 1
