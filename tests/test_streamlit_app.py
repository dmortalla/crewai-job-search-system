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
from job_hunt_assistant.streamlit_app import GeneratedDraft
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
        "download your application preparation materials."
    ) in captions
    assert (
        "An independent application. Not affiliated with or endorsed by "
        "the U.S. government."
    ) in captions
    import job_hunt_assistant.streamlit_app as module

    assert module.APP_TITLE == "Federal Job Search & Application Assistant"
    assert module.APP_SUBTITLE == merged_subtitle
    # Approved personal branding: the original header and footer assets
    # render from the owner-supplied files, with the footer's three link
    # tiles wired to their verified destinations.
    header_blocks = [
        str(element.value)
        for element in at.markdown
        if "data:image/png;base64," in str(element.value)
    ]
    assert len(header_blocks) == 1
    assert "Darrell Mortalla" in header_blocks[0]
    footer_blocks = [
        str(element.value)
        for element in at.markdown
        if "data:image/webp;base64," in str(element.value)
    ]
    assert len(footer_blocks) == 1
    for url in (
        "https://github.com/dmortalla",
        "https://www.linkedin.com/in/darrell-mortalla-77857012a",
        "https://dmortalla.dev",
    ):
        assert url in footer_blocks[0]
    assert footer_blocks[0].count('target="_blank"') == 3
    assert footer_blocks[0].count("noopener noreferrer") == 3
    # Step 239/242 refinement: both banners span the full main application
    # content width continuously - the artwork element itself carries the
    # percentage sizing (so it scales proportionally, enlarging beyond its
    # intrinsic dimensions without distortion), and neither the wrapper nor
    # the artwork carries any pixel-based width constraint, so the original
    # limitation (banners stopping at a maximum width while the content
    # column keeps growing) cannot reappear.
    for block in (header_blocks[0], footer_blocks[0]):
        assert "width:100%;" in block
        assert "max-width:" not in block
        assert '<img src="data:image/' in block
        # Step 247: a full-width <img> box is not full-width artwork.
        # Streamlit's markdown CSS applies object-fit: scale-down to images,
        # which paints the artwork no larger than its intrinsic size, so the
        # artwork element must override object-fit itself.
        image_tag = block[block.index("<img") :].split(">", 1)[0]
        image_style = dict(
            declaration.split(":", 1)
            for declaration in image_tag.split('style="', 1)[1]
            .split('"', 1)[0]
            .split(";")
            if declaration
        )
        assert image_style["width"] == "100%"
        assert image_style["height"] == "auto"
        assert image_style.get("object-fit") == "contain"
        wrapper_style = block.split("<img", 1)[0]
        assert "width:100%" in wrapper_style
        assert "px" not in wrapper_style
    assert 'style="width:100%;"' in header_blocks[0]
    assert 'style="position:relative;width:100%;"' in footer_blocks[0]
    assert "position:relative" in footer_blocks[0]
    assert module.FOOTER_LINKS == (
        ("GitHub", "https://github.com/dmortalla", 42.96, 16.62),
        (
            "LinkedIn",
            "https://www.linkedin.com/in/darrell-mortalla-77857012a",
            59.72,
            18.45,
        ),
        ("Portfolio", "https://dmortalla.dev", 78.31, 21.69),
    )
    assert module.HEADER_CROP_BOX == (0, 199, 699, 354)


def test_execution_mode_renders_in_single_column_main_content(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Execution Mode lives in the main column in the approved order.

    The sidebar carries no content at all (so Streamlit renders neither
    the sidebar nor its toggle), and the main-content sequence is:
    reviewer guidance expander, Execution Mode radio, the verbatim
    operational statement, then the mode-specific information box.

    Args:
        tmp_path: pytest's per-test temporary directory.
        monkeypatch: Fixture used for the redirections and seam guards.
    """
    _redirect(tmp_path, monkeypatch)
    guard = _guard_live(monkeypatch)
    at = _app_run()
    import job_hunt_assistant.streamlit_app as module

    assert at.sidebar.children == {}
    assert module.MODE_OPERATIONAL_STATEMENT == (
        "Job search and draft generation each need an explicit action from "
        "you. After each successful generation the course-required "
        "preparation outputs are written automatically to this session's "
        "own temporary storage - never your raw resume or bio, and never "
        "a submitted application or a sent message."
    )
    children = list(at.main.children.values())
    guidance_index = next(
        index for index, child in enumerate(children) if child.type == "expander"
    )
    radio_index = next(
        index for index, child in enumerate(children) if child.type == "radio"
    )
    statement_index = next(
        index
        for index, child in enumerate(children)
        if child.type == "caption"
        and str(child.value) == module.MODE_OPERATIONAL_STATEMENT
    )
    mode_box_index = next(
        index for index, child in enumerate(children) if child.type == "info"
    )
    assert guidance_index < radio_index < statement_index < mode_box_index
    assert len(at.radio) == 1
    radio = at.radio[0]
    assert radio.label == "Execution mode"
    assert list(radio.options) == [DEMO_MODE, LIVE_MODE]
    assert radio.value == DEMO_MODE
    guard.assert_never_called()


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
    _redirect(tmp_path, monkeypatch)
    for name in CREDENTIAL_ENV:
        monkeypatch.delenv(name, raising=False)
    guard = _guard_live(monkeypatch)
    at = _search(_app_run())
    at = _select(at)
    at = _generate(at)
    guard.assert_never_called()
    assert at.session_state["generated_results"]
    # Automatic course-required persistence is local and credential-free:
    # every generated draft produced exactly one deterministic record.
    session_dir = at.session_state["session_storage_dir"]
    records = tracking.read_application_history(data_dir=session_dir)
    assert len(records) == len(at.session_state["generated_results"])
    assert {r.execution_mode for r in records} == {
        tracking.EXECUTION_MODE_DETERMINISTIC
    }


def test_deterministic_mode_makes_no_network_or_provider_call(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """No live call, no exception, and all four draft blocks are present."""
    _redirect(tmp_path, monkeypatch)
    guard = _guard_live(monkeypatch)
    at = _search(_app_run())
    at = _select(at)
    at = _generate(at)
    guard.assert_never_called()
    assert at.exception == []
    assert len(at.download_button) >= 5
    # The automatic course-required persistence stayed local to the
    # redirected session storage: no network or provider call happened.
    session_dir = at.session_state["session_storage_dir"]
    assert (session_dir / "report.md").exists()
    assert (session_dir / "resume_agent_output.txt").exists()
    assert list((session_dir / "cover_letters").glob("*.txt"))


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
    radios = at.radio[0]
    assert DEMO_MODE in radios.options
    assert LIVE_MODE in radios.options
    assert radios.value == DEMO_MODE
    guard.assert_never_called()
    at.radio[0].set_value(LIVE_MODE).run(timeout=TIMEOUT)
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
    at.radio[0].set_value(LIVE_MODE).run(timeout=TIMEOUT)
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
    at.radio[0].set_value(LIVE_MODE).run(timeout=TIMEOUT)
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
    at.radio[0].set_value(LIVE_MODE).run(timeout=TIMEOUT)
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
    at.radio[0].set_value(LIVE_MODE).run(timeout=TIMEOUT)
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
    assert "download preparation materials" in body
    assert "download all preparation materials" in body
    assert "save preparation materials" not in body
    for phrase in (
        "submit application",
        "send application",
        "send message",
        "message recruiter",
        "apply now",
    ):
        assert phrase not in body


def test_automatic_persistence_writes_course_outputs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """One successful generation writes the course-required outputs once.

    The course (Task 12) requires the post-crew outputs to be written
    automatically, so generation alone records the preparation: report.md,
    resume_agent_output.txt, one timestamped cover-letter artifact, and one
    applications_log.csv record with deterministic provenance. Reruns and
    download actions never duplicate the record.
    """
    directory = _redirect(tmp_path, monkeypatch)
    guard = _guard_live(monkeypatch)

    at = _search(_app_run())
    at = _select(at, count=1)
    at = _generate(at)
    at.run(timeout=TIMEOUT)
    at.run(timeout=TIMEOUT)
    session_dir = at.session_state["session_storage_dir"]

    guard.assert_never_called()
    assert (session_dir / "report.md").exists()
    assert (session_dir / "resume_agent_output.txt").exists()
    letters = list((session_dir / "cover_letters").glob("*.txt"))
    assert len(letters) == 1
    records = tracking.read_application_history(data_dir=session_dir)
    assert len(records) == 1
    assert records[0].execution_mode == tracking.EXECUTION_MODE_DETERMINISTIC
    assert records[0].status == tracking.PREPARATION_STATUS
    assert records[0].cover_letter_artifact == letters[0].name
    raw = (session_dir / "resume_agent_output.txt").read_text(encoding="utf-8")
    assert "RESUME_SUMMARY" in raw and "COVER_LETTER" in raw
    after = _runtime_snap(directory)
    for _ in range(3):
        at.run(timeout=TIMEOUT)
    assert _runtime_snap(directory) == after
    assert tracking.read_application_history(data_dir=session_dir) == records


def test_no_save_button_remains_and_downloads_are_complete(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """The manual save control is gone; every draft offers five downloads."""
    directory = _redirect(tmp_path, monkeypatch)
    _guard_live(monkeypatch)
    at = _generate(_select(_search(_app_run()), count=1))
    session_dir = at.session_state["session_storage_dir"]
    records = tracking.read_application_history(data_dir=session_dir)
    assert len(records) == 1
    letters = list((session_dir / "cover_letters").glob("*.txt"))
    assert len(letters) == 1
    assert records[0].cover_letter_artifact == letters[0].name
    assert records[0].status == tracking.PREPARATION_STATUS
    assert not [element for element in at.button if "save" in str(element.key)]
    labels = {element.label for element in at.download_button}
    assert "Download All Preparation Materials" in labels
    all_button = at.download_button(key=f"download_all::{FIRST_JOB}")
    assert all_button.proto.url.endswith(".zip")
    assert tracking.read_application_history() == []
    assert _runtime_snap(directory)


def test_repeated_reruns_do_not_duplicate_a_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Ordinary reruns neither repeat generation nor duplicate a record."""
    _redirect(tmp_path, monkeypatch)
    _guard_live(monkeypatch)
    at = _app_run()
    at = _search(at)
    at = _select(at, count=1)
    at = _generate(at)
    session_dir = at.session_state["session_storage_dir"]
    records = tracking.read_application_history(data_dir=session_dir)
    assert len(records) == 1
    for _ in range(3):
        at.run(timeout=TIMEOUT)
        assert tracking.read_application_history(data_dir=session_dir) == records
        assert len(list((session_dir / "cover_letters").glob("*.txt"))) == 1
        assert (session_dir / "report.md").exists()
        assert at.session_state["session_storage_dir"] == session_dir
        assert at.session_state["persistence_failures"] == {}
        assert not [
            element for element in at.button if "save" in str(element.key)
        ]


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


def test_archive_name_is_safe_for_hostile_identifiers():
    """The combined-download name keeps the same fixed safe shape."""
    from job_hunt_assistant.streamlit_app import _archive_name

    for hostile in (
        "1,2,3/x y",
        "DEMO-JOB-0001\nnewline",
        "path/../../outer",
        "back\\slash",
        "...",
        " ",
        "SECRET-RESUME-DETAIL",
    ):
        name = _archive_name(hostile)
        assert "/" not in name
        assert "\\" not in name
        assert ".." not in name
        assert name.endswith(".zip")
        assert name.startswith("preparation_materials_")
    assert _archive_name("").endswith("_draft.zip")


def test_combined_download_contains_exactly_the_four_materials():
    """The in-memory ZIP carries the four documents with the safe names."""
    import io
    import zipfile

    from job_hunt_assistant.streamlit_app import (
        _archive_name,
        _demo_result,
        _download_name,
        _zip_all_draft,
    )

    job = _demo_jobs()[0]
    draft = GeneratedDraft(
        job_id=job.job_id,
        job_title=job.title,
        agency=job.agency,
        result=_demo_result(job),
        demo=True,
    )
    payload = _zip_all_draft(draft)
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        names = set(archive.namelist())
        assert names == {
            _download_name("cover_letter", job.job_id),
            _download_name("resume_summary", job.job_id),
            _download_name("jd_analysis", job.job_id),
            _download_name("outreach_draft", job.job_id),
        }
        for entry in archive.filelist:
            assert not entry.is_dir()
            assert ".." not in entry.filename
        cover = archive.read(_download_name("cover_letter", job.job_id)).decode(
            "utf-8"
        )
        assert cover == draft.result.cover_letter
        summary = archive.read(
            _download_name("resume_summary", job.job_id)
        ).decode("utf-8")
        assert summary == draft.result.resume_summary
        analysis = archive.read(
            _download_name("jd_analysis", job.job_id)
        ).decode("utf-8")
        assert analysis == draft.result.jd_analysis
        outreach = archive.read(
            _download_name("outreach_draft", job.job_id)
        ).decode("utf-8")
        assert outreach == draft.result.outreach_message
    assert _archive_name(job.job_id) == "preparation_materials_DEMO-JOB-0001.zip"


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

    storage_a = session_a.session_state["session_storage_dir"]
    assert storage_a.is_relative_to(directory)
    records = tracking.read_application_history(data_dir=storage_a)
    assert len(records) == 1
    assert records[0].execution_mode == tracking.EXECUTION_MODE_DETERMINISTIC
    saved_title = records[0].job_title
    letters_a = list((storage_a / "cover_letters").glob("*.txt"))
    assert len(letters_a) == 1
    assert records[0].cover_letter_artifact == letters_a[0].name
    assert tracking.read_application_history() == []

    session_b = _app_run()
    # A fresh session has touched no storage at all until it generates.
    assert "session_storage_dir" not in session_b.session_state
    assert session_b.session_state["search_results"] == []
    assert session_b.session_state["generated_results"] == {}
    assert session_b.session_state["persistence_failures"] == {}
    assert saved_title not in _page_text(session_b), (
        "Independent session exposed another session's saved history."
    )
    session_b = _search(session_b)
    options_b = list(session_b.multiselect[0].options)
    session_b.multiselect[0].set_value(options_b[1:2]).run(timeout=TIMEOUT)
    session_b = _generate(session_b)
    storage_b = session_b.session_state["session_storage_dir"]
    assert storage_b != storage_a
    assert storage_b.is_relative_to(directory)
    records_b = tracking.read_application_history(data_dir=storage_b)
    assert len(records_b) == 1
    assert records_b[0].job_title != saved_title
    # Session B's own generation must not have added to or altered session
    # A's records: the snapshot taken before session B ran must still be
    # the complete content of session A's history.
    assert tracking.read_application_history(data_dir=storage_a) == records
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


def test_session_directory_failure_is_reported_sanitized(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """A storage-directory failure stays sanitized for the reviewer.

    The draft itself was generated and stays reviewable; only the automatic
    preparation record fails, and the note names no path or internal text.
    """
    directory = _redirect(tmp_path, monkeypatch)
    guard = _guard_live(monkeypatch)
    monkeypatch.setattr(tempfile, "mkdtemp", _raise_mkdtemp_failure)
    import job_hunt_assistant.streamlit_app as module

    with pytest.raises(tracking.TrackingStorageError):
        module._new_session_data_dir()

    at = _generate(_select(_search(_app_run()), count=1))
    assert at.exception == []
    assert at.session_state["generated_results"], "draft must stay available"
    warnings = "\n".join(str(element.value) for element in at.warning)
    assert "automatic preparation record could not be stored" in warnings
    assert "synthetic mkdtemp failure" not in warnings
    assert str(directory) not in warnings
    assert at.session_state["persistence_failures"] == {FIRST_JOB: (
        warnings.split(": ", 1)[-1] if ": " in warnings else warnings
    )}
    assert tracking.read_application_history() == []
    assert _runtime_snap(directory) == []
    guard.assert_never_called()


def test_course_log_remains_readable_without_a_history_ui(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """The course-required CSV stays written; no history UI renders it."""
    directory = _redirect(tmp_path, monkeypatch)
    _guard_live(monkeypatch)
    at = _generate(_select(_search(_app_run()), count=1))
    session_dir = at.session_state["session_storage_dir"]
    assert (session_dir / "applications_log.csv").exists()
    records = tracking.read_application_history(data_dir=session_dir)
    assert len(records) == 1
    assert records[0].job_title == "Data Analyst (Demo)"
    assert records[0].status == tracking.PREPARATION_STATUS
    assert tracking.HISTORY_COLUMNS[4] == "cover_letter_artifact"
    body = _page_text(at)
    assert "Application Preparation History" not in body
    assert "Stored Job" not in body
    assert tracking.read_application_history() == []
    assert _runtime_snap(directory)


def test_record_wording_never_claims_a_submission(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """The automatic record and the page stay at preparation wording only."""
    _redirect(tmp_path, monkeypatch)
    _guard_live(monkeypatch)
    at = _generate(_select(_search(_app_run()), count=1))
    session_dir = at.session_state["session_storage_dir"]
    records = tracking.read_application_history(data_dir=session_dir)
    assert len(records) == 1
    assert records[0].status == "materials_generated"
    body = _page_text(at).lower()
    assert "application preparation history" not in body
    for phrase in ("proof of contact", "apply now", "submit application"):
        assert phrase not in body
    captions = "\n".join(str(element.value) for element in at.caption).lower()
    assert "preparation record describes" in captions or (
        "preparation outputs" in captions
    )
    assert "never" in captions


def test_no_filesystem_path_is_displayed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Reviewer output shows only file names, never a server path."""
    directory = _redirect(tmp_path, monkeypatch)
    _guard_live(monkeypatch)
    at = _generate(_select(_search(_app_run()), count=1))
    session_dir = at.session_state["session_storage_dir"]
    body = _page_text(at)
    assert str(directory) not in body
    assert str(session_dir) not in body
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
    at.radio[0].set_value(LIVE_MODE).run(timeout=TIMEOUT)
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
    at = _generate(_select(_search(_app_run()), count=1))
    assert at.session_state["generated_results"]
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
    at.radio[0].set_value(LIVE_MODE).run(timeout=TIMEOUT)
    assert at.session_state["search_results"] == []
    assert at.session_state["generated_results"] == {}
    assert at.session_state["persistence_failures"] == {}
    # The automatic session storage and its records are not touched by a
    # mode reset: the course-required outputs remain in place.
    session_dir = at.session_state["session_storage_dir"]
    assert len(list((session_dir / "cover_letters").glob("*.txt"))) == 2
    assert (session_dir / "report.md").exists()
    assert len(tracking.read_application_history(data_dir=session_dir)) == 2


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
    at.radio[0].set_value(LIVE_MODE).run(timeout=TIMEOUT)
    assert at.session_state["search_results"] == []
    assert at.session_state["search_message"] == ""
    assert at.session_state["search_error"] == ""
    assert at.session_state["generated_results"] == {}
    assert at.session_state["generation_failures"] == {}
    assert at.session_state["persistence_failures"] == {}
    assert at.text_input(key="keyword").value == "analyst"
    assert at.text_input(key="location").value == "remote"
    assert at.text_area(key="resume_text").value == ""
    assert at.text_area(key="candidate_bio").value == ""
    assert at.multiselect == []
    guard.assert_never_called()
    at.radio[0].set_value(DEMO_MODE).run(timeout=TIMEOUT)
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
    assert at.session_state["persistence_failures"] == {}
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
    at.radio[0].set_value(LIVE_MODE).run(timeout=TIMEOUT)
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
    at.radio[0].set_value(DEMO_MODE).run(timeout=TIMEOUT)
    assert at.session_state["search_results"] == []
    assert at.session_state["search_message"] == ""
    assert at.session_state["search_error"] == ""
    assert at.session_state["generated_results"] == {}
    assert at.session_state["generation_failures"] == {}
    assert at.session_state["persistence_failures"] == {}
    assert at.multiselect == []
    assert "Synthetic Analyst 1 (Mock)" not in _page_text(at)
    assert at.text_area(key="resume_text").value == ""
    assert at.text_area(key="candidate_bio").value == ""
    # The mode change itself started no provider work of its own.
    assert len(recorded.search_calls) == 1
    assert len(recorded.workflow_calls) == 1


def test_mode_isolated_records_survive_mode_transitions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Automatic records keep their provenance across mode transitions.

    The records themselves (course-required CSV) are never displayed; the
    storage keeps every mode's rows intact while the interface shows none.
    """
    _redirect(tmp_path, monkeypatch)
    _guard_live(monkeypatch)
    at = _generate(_select(_search(_app_run()), count=1))
    session_dir = at.session_state["session_storage_dir"]
    path = session_dir / tracking.HISTORY_FILENAME
    legacy_line = (
        "2026-01-01T00:00:00+00:00,Legacy Job,Legacy Agency,Legacy summary,,"
        "materials_generated,"
        + tracking.EXECUTION_MODE_UNKNOWN
    )
    lines = path.read_text(encoding="utf-8").splitlines()
    path.write_text(
        "\n".join([lines[0], legacy_line, *lines[1:]]) + "\n",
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
    at.radio[0].set_value(LIVE_MODE).run(timeout=TIMEOUT)
    at.radio[0].set_value(DEMO_MODE).run(timeout=TIMEOUT)
    body = _page_text(at)
    assert "Application Preparation History" not in body
    assert "Demo Job" not in body
    assert "Live Job" not in body
    assert "Legacy Job" not in body
    records = tracking.read_application_history(data_dir=session_dir)
    assert [record.execution_mode for record in records] == [
        tracking.EXECUTION_MODE_UNKNOWN,
        tracking.EXECUTION_MODE_DETERMINISTIC,
        tracking.EXECUTION_MODE_DETERMINISTIC,
        tracking.EXECUTION_MODE_LIVE,
    ]
    assert "Legacy Job" in path.read_text(encoding="utf-8")
    assert len(tracking.read_application_history(data_dir=session_dir)) == 4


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
    at.radio[0].set_value(LIVE_MODE).run(timeout=TIMEOUT)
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
    at.radio[0].set_value(DEMO_MODE).run(timeout=TIMEOUT)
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
    at.radio[0].set_value(LIVE_MODE).run(timeout=TIMEOUT)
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
    at.radio[0].set_value(DEMO_MODE).run(timeout=TIMEOUT)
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
    at.radio[0].set_value(LIVE_MODE).run(timeout=TIMEOUT)
    at = _search(at)
    body = _page_text(at)
    assert notice in body
    assert "Retrieved 0 announcement(s)" in body
    assert f"USAJOBS reports {total_matching} total matching announcements." in body
    assert _preview_rows(at) == []
    assert at.multiselect == []
    assert len(recorded.search_calls) == 1
