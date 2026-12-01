"""Reviewer-facing Streamlit application for the job-search assistant.

This module owns presentation, inputs, job selection, review display, explicit
persistence controls, downloads, history display, and reviewer guidance only.
Retrieval, orchestration, validation, grounding, and persistence remain the
accepted business modules in this package; the interface calls them rather
than reimplementing them. Accepted functions are reached through their owning
modules so tests can prove exactly which production seam is used.

Rendering and importing require no credentials and perform no external action.
Live USAJobs retrieval, live model execution, and persistence happen only when
a reviewer selects the live mode and initiates the matching action. Generated
material is an untrusted draft that requires human review; nothing here is
automatically submitted, sent, or contacted. Saved artifacts and history
records live in one private, ephemeral storage directory per reviewer
session, created on demand; Streamlit session teardown provides no automatic
cleanup, so a directory lives until the process or its temporary storage is
recycled.
"""

import tempfile
from dataclasses import dataclass
from pathlib import Path

import streamlit as st

from job_hunt_assistant import orchestrator
from job_hunt_assistant.agents.jd_analyst import REPORT_SECTIONS
from job_hunt_assistant.utils import tracking, usajobs_api
from job_hunt_assistant.utils.config import ConfigurationError
from job_hunt_assistant.utils.gemini import GeminiBoundaryError
from job_hunt_assistant.utils.usajobs_api import USAJobsJob

APP_TITLE = "Federal Job Search & Application Assistant"
APP_SUBTITLE = (
    "A Grounded Multi-Agent AI System for Federal Job Discovery and "
    "Application Preparation — Powered by CrewAI, Gemini, and USAJOBS"
)
BRAND_DESCRIPTION = (
    "Search federal job openings through USAJOBS, analyze your "
    "qualifications, generate tailored application materials, and manage "
    "your application preparation history."
)
NON_AFFILIATION_DISCLAIMER = (
    "An independent application. Not affiliated with or endorsed by the "
    "U.S. government."
)
TOP_RESULTS = 5
REVIEW_REQUIRED = "DRAFT FOR HUMAN REVIEW"
HISTORY_HEADING = "Application Preparation History"
DEMO_MODE = "Deterministic demo (no credentials, synthetic data)"
LIVE_MODE = "Live (credentials required)"
DEMO_NOTICE = (
    "DETERMINISTIC REVIEWER DEMO: synthetic sample prose, not produced by "
    "Gemini or CrewAI live inference."
)
SEARCH_LABEL = "Search jobs"
GENERATE_LABEL = "Generate Draft Materials"
SAVE_LABEL = "Save Preparation Materials"
MODE_KEY = "execution_mode"
SEARCH_RESULTS_KEY = "search_results"
SEARCH_MESSAGE_KEY = "search_message"
GENERATED_KEY = "generated_results"
GENERATION_FAILURE_KEY = "generation_failures"
PERSISTED_KEY = "persisted_artifacts"
STORAGE_DIR_KEY = "session_storage_dir"
SELECTED_KEY = "selected_jobs"
SEARCH_ERROR_KEY = "search_error"
KEYWORD_KEY = "keyword"
LOCATION_KEY = "location"
RESUME_KEY = "resume_text"
BIO_KEY = "candidate_bio"
# Accepted starting values of the four working inputs. They live in session
# state (not in a widget ``value=`` default) so a mode change can restore them
# through the Session State API, which is the only path that makes Streamlit
# overwrite the value the browser is still holding for the same widget.
WORKING_INPUT_DEFAULTS: dict[str, str] = {
    KEYWORD_KEY: "analyst",
    LOCATION_KEY: "remote",
    RESUME_KEY: "",
    BIO_KEY: "",
}
PREVIEW_MISSING = "Not listed"
# Scoped suppression of the native Streamlit 1.65.0 InputInstructions hint
# ("Press Enter to apply" on single-line inputs, "Press Ctrl+Enter to apply"
# on text areas). Use the four keyed containers to leave other widgets'
# hints and help available. Re-verify the installed frontend's data-testid
# and st-key class names after a Streamlit upgrade.
INPUT_INSTRUCTION_STYLE = (
    "<style>"
    f'.st-key-{RESUME_KEY} [data-testid="InputInstructions"],'
    f'.st-key-{BIO_KEY} [data-testid="InputInstructions"],'
    f'.st-key-{KEYWORD_KEY} [data-testid="InputInstructions"],'
    f'.st-key-{LOCATION_KEY} [data-testid="InputInstructions"]'
    "{display:none;}"
    "</style>"
)
LIVE_FAILURES: tuple[type[BaseException], ...] = (
    ConfigurationError,
    GeminiBoundaryError,
    orchestrator.WorkflowError,
    usajobs_api.USAJobsError,
)
SAVE_FAILURES: tuple[type[BaseException], ...] = (
    tracking.TrackingError,
    tracking.TrackingInputError,
)


@dataclass(frozen=True)
class GeneratedDraft:
    """Hold one reviewer-visible generated result for a selected job.

    Attributes:
        job_id: Identifier of the selected job.
        job_title: Job title the materials were prepared for.
        agency: Hiring organization the materials were prepared for.
        result: Validated workflow outputs awaiting human review.
        demo: True when the prose is deterministic demo text.
    """

    job_id: str
    job_title: str
    agency: str
    result: orchestrator.WorkflowResult
    demo: bool


def _job_source_text(job: USAJobsJob) -> str:
    """Compose analyst-facing job text from the accepted typed job record.

    Args:
        job: One accepted USAJobs announcement, treated as untrusted data.

    Returns:
        Plain text built only from the accepted announcement fields. The
        external URL stays out because this text is analysis input, and the
        accepted agent instructions already forbid following URLs.
    """
    sections = (
        ("Position title", job.title),
        ("Agency", job.agency),
        ("Location", job.location),
        ("Major duties", job.duties),
        ("Qualification summary", job.qualifications),
        ("Job summary", job.summary),
        ("Requirements", job.requirements),
    )
    return "\n\n".join(f"{heading}: {body}" for heading, body in sections if body)


def _safe_fragment(value: str) -> str:
    """Return a short ASCII download-name fragment that cannot traverse.

    Args:
        value: Untrusted identifier text, typically a job identifier.

    Returns:
        An ASCII fragment of letters, digits, and single hyphens, or an empty
        string when the value holds no usable characters.
    """
    parts: list[str] = []
    for char in value:
        if char.isascii() and char.isalnum():
            parts.append(char)
        elif parts and parts[-1] != "-":
            parts.append("-")
    return "".join(parts).strip("-")[:24].strip("-")


def _download_name(prefix: str, job_id: str) -> str:
    """Build a safe download file name for one generated material.

    Args:
        prefix: Fixed fragment naming the material kind.
        job_id: Untrusted job identifier reduced to a safe fragment.

    Returns:
        A file name made of the fixed prefix, a restricted fragment, and a
        text extension. No candidate, agency, or model text reaches the name.
    """
    return f"{prefix}_{_safe_fragment(job_id) or 'draft'}.txt"


def _demo_jobs() -> tuple[USAJobsJob, ...]:
    """Return five clearly synthetic announcements for the no-key review path.

    Returns:
        Synthetic announcements with empty URLs, so deterministic mode offers
        no external navigation and never resembles a live USAJobs response.
    """
    titles = (
        "Data Analyst",
        "Scripting Analyst",
        "Reporting Analyst",
        "Systems Analyst",
        "Program Analyst",
    )

    def _demo(index: int, title: str) -> USAJobsJob:
        return USAJobsJob(
            job_id=f"DEMO-JOB-{index:04d}",
            title=f"{title} (Demo)",
            url="",
            agency="Synthetic Demo Agency (Demo)",
            location="Remote (Demo)",
            qualifications="Synthetic qualification text for the reviewer demo.",
            summary="Synthetic job summary for the reviewer demo.",
            duties="Synthetic duty text for the reviewer demo.",
            requirements="Synthetic requirement text for the reviewer demo.",
        )

    return tuple(
        _demo(index, title) for index, title in enumerate(titles, start=1)
    )


def _demo_result(job: USAJobsJob) -> orchestrator.WorkflowResult:
    """Return synthetic draft materials for the deterministic review path.

    Args:
        job: The selected synthetic announcement.

    Returns:
        A WorkflowResult whose prose states that it is deterministic demo
        text, so it can never be mistaken for live provider inference.
    """
    analysis = DEMO_NOTICE + "\n\n" + "\n\n".join(
        f"## {section}\nSynthetic demo analysis for {job.title}."
        for section in REPORT_SECTIONS
    )
    summary = (
        f"{DEMO_NOTICE}\n{REVIEW_REQUIRED}: synthetic tailored resume summary "
        f"prepared for the {job.title} opportunity."
    )
    cover = (
        f"{REVIEW_REQUIRED}: synthetic cover letter drafted for the "
        f"{job.title} opportunity at {job.agency}. {DEMO_NOTICE}"
    )
    outreach = (
        f"{REVIEW_REQUIRED}: synthetic professional interest message for the "
        f"{job.title} opportunity at {job.agency}. {DEMO_NOTICE}"
    )
    return orchestrator.WorkflowResult(analysis, summary, cover, outreach)


def _clear_mode_results() -> None:
    """Establish a fresh working context when the execution mode changes.

    Drops every transient artifact of the previous mode (search results,
    selections, generated drafts, failure and completion markers, stale
    persist markers) and restores the working inputs to their accepted
    starting point: keyword and location return to the accepted defaults and
    candidate resume and bio text are cleared, so no candidate input silently
    carries over into the other mode's workflows. The working inputs are
    ASSIGNED their defaults rather than deleted: in Streamlit 1.65.0 only a
    Session State API write marks the widget value as changed, which makes the
    server send it with ``set_value`` so the browser replaces the text it is
    still displaying. Deleting the key resets only the server copy; the
    browser keeps the stale text and sends it back on the next rerun. The
    callback runs only when the radio value actually changes, so ordinary
    same-mode reruns preserve valid state. Nothing here initiates a provider
    action, and persisted history and artifacts are never touched.

    Returns:
        None.
    """
    st.session_state[SEARCH_RESULTS_KEY] = []
    st.session_state[SEARCH_MESSAGE_KEY] = ""
    st.session_state[SEARCH_ERROR_KEY] = ""
    st.session_state[GENERATED_KEY] = {}
    st.session_state[GENERATION_FAILURE_KEY] = {}
    st.session_state[PERSISTED_KEY] = {}
    if SELECTED_KEY in st.session_state:
        del st.session_state[SELECTED_KEY]
    for widget_key, default in WORKING_INPUT_DEFAULTS.items():
        st.session_state[widget_key] = default


def _reviewer_guidance() -> None:
    """Render concise guidance that a first-time reviewer can follow."""
    with st.expander("How to review this application"):
        st.markdown(
            "1. Pick an execution mode. Deterministic demo mode needs no "
            "credentials and shows synthetic results; live mode uses the real "
            "USAJobs and Gemini paths and needs them."
            "\n1. Search for jobs, then select one or more of the top five."
            "\n1. Add your resume text and professional bio. They are grounding "
            "evidence for the agents, so read them before anything else uses "
            "them."
            "\n1. Generate draft materials, read every draft, then use Save "
            "Preparation Materials for the ones you want to keep."
        )
        st.markdown(
            "**Workflow:** JD Analyst → Resume/Cover Letter Agent → Messaging "
            "Agent → human review.\n\n"
            "**Boundaries:** this application never submits an application, "
            "never sends a message, and never contacts an employer or agency. "
            "Every generated block is a draft that a human must review before "
            "any external use, and saved records describe preparation only."
        )


def _present_mode(mode: str) -> None:
    """Show the visible banner that identifies the active execution mode."""
    if mode == DEMO_MODE:
        st.info(
            "**Deterministic demo mode.** No credentials required. No USAJobs, "
            "Gemini, or other network request is made, and every shown job, "
            f"analysis, and draft is synthetic: {DEMO_NOTICE}"
        )
    else:
        st.warning(
            "**Live mode.** Retrieval and generation use the real USAJobs and "
            "Gemini paths and require the credentials already configured in "
            "this environment. Nothing runs until you press the matching "
            "button."
        )


def _search(mode: str, keyword: str, location: str) -> None:
    """Run the explicit search action for the selected mode.

    Args:
        mode: Currently selected execution mode.
        keyword: Keyword text supplied by the reviewer.
        location: Location text supplied by the reviewer.

    Returns:
        None. The result list, the failure message, and a status note are
        stored for display.
    """
    if mode == DEMO_MODE:
        st.session_state[SEARCH_RESULTS_KEY] = list(_demo_jobs())
        st.session_state[SEARCH_MESSAGE_KEY] = (
            f"Loaded {TOP_RESULTS} synthetic demo announcements; no USAJobs "
            "request was made."
        )
        return
    if not keyword.strip() or not location.strip():
        st.session_state[SEARCH_MESSAGE_KEY] = ""
        st.session_state[SEARCH_ERROR_KEY] = (
            "Provide non-blank keyword and location text to search."
        )
        return
    try:
        found = usajobs_api.fetch_usajobs(
            keyword=keyword, location=location, results_per_page=TOP_RESULTS
        )
    except LIVE_FAILURES as error:
        st.session_state[SEARCH_MESSAGE_KEY] = ""
        st.session_state[SEARCH_ERROR_KEY] = f"Job search failed: {error}"
        st.session_state[SEARCH_RESULTS_KEY] = []
    except Exception:
        st.session_state[SEARCH_MESSAGE_KEY] = ""
        st.session_state[SEARCH_ERROR_KEY] = (
            "Job search failed unexpectedly. Please try again later."
        )
        st.session_state[SEARCH_RESULTS_KEY] = []
    else:
        st.session_state[SEARCH_RESULTS_KEY] = list(found.jobs)
        st.session_state[SEARCH_ERROR_KEY] = ""
        message = (
            f"Retrieved {len(found.jobs)} announcement(s) from USAJobs. "
            f"USAJOBS reports {found.total_matching} total matching announcements."
        )
        if not found.jobs:
            if found.total_matching:
                message += " No announcements were returned in this page."
            else:
                message += (
                    " No matching announcements were returned. Try different text."
                )
        st.session_state[SEARCH_MESSAGE_KEY] = message


def _generate(
    mode: str, selected: list[USAJobsJob], resume_text: str, bio_text: str
) -> None:
    """Generate draft materials for every selected job, isolating failures.

    Args:
        mode: Currently selected execution mode.
        selected: Jobs the reviewer selected for preparation.
        resume_text: Authoritative resume text supplied by the reviewer.
        bio_text: Authoritative professional bio supplied by the reviewer.

    Returns:
        None. Per-job drafts or failure notes are stored for display. An
        already-generated job is never generated again, so repeated actions do
        not repeat live model work.
    """
    failures: dict[str, str] = {}
    for job in selected:
        if job.job_id in st.session_state[GENERATED_KEY]:
            continue
        if mode == DEMO_MODE:
            st.session_state[GENERATED_KEY][job.job_id] = GeneratedDraft(
                job_id=job.job_id,
                job_title=job.title,
                agency=job.agency,
                result=_demo_result(job),
                demo=True,
            )
            continue
        if not resume_text.strip() or not bio_text.strip():
            failures[job.job_id] = (
                "Provide non-blank resume text and professional bio before "
                "generating draft materials."
            )
            continue
        try:
            result = orchestrator.run_job_search(
                job_description=_job_source_text(job),
                resume_text=resume_text,
                user_bio=bio_text,
                agency_name=job.agency,
            )
        except LIVE_FAILURES as error:
            failures[job.job_id] = f"Failed to generate drafts: {error}"
        except Exception:
            failures[job.job_id] = (
                "Draft generation failed unexpectedly and no draft was "
                "produced."
            )
        else:
            st.session_state[GENERATED_KEY][job.job_id] = GeneratedDraft(
                job_id=job.job_id,
                job_title=job.title,
                agency=job.agency,
                result=result,
                demo=False,
            )
    st.session_state[GENERATION_FAILURE_KEY] = failures


def _new_session_data_dir() -> Path:
    """Create one private, ephemeral storage directory for one session.

    Returns:
        A freshly created directory that no other session has ever used. The
        platform temporary directory supplies the location (in the approved
        Cloud Run container that is the ephemeral /tmp),
        ``tempfile.mkdtemp`` guarantees a unique race-safe path, and the
        creation mode keeps the directory private to the application process
        owner. Streamlit provides no reliable per-session teardown hook, so
        the directory is not removed automatically when a session ends; it
        lives until the process or its temporary storage is recycled, and its
        contents stay invisible to every other session because the path is
        never shared.

    Raises:
        TrackingStorageError: The directory could not be created.
    """
    try:
        return Path(tempfile.mkdtemp(prefix="jobsearch-session-"))
    except OSError:
        raise tracking.TrackingStorageError(
            "The session storage directory could not be created; check "
            "permissions."
        ) from tracking.TrackingError("Sanitized session storage failure.")


def _session_data_dir() -> Path:
    """Return this reviewer session's stable storage directory.

    Returns:
        The directory created once for this session and cached in the session
        state, so every rerun, mode switch, save, and history view within the
        session uses the same storage identity while independent sessions
        never share one.

    Raises:
        TrackingStorageError: The directory could not be created.
    """
    if STORAGE_DIR_KEY not in st.session_state:
        st.session_state[STORAGE_DIR_KEY] = _new_session_data_dir()
    directory: Path = st.session_state[STORAGE_DIR_KEY]
    return directory


def _save(draft: GeneratedDraft) -> None:
    """Persist one reviewed draft using the accepted tracking layer.

    Args:
        draft: The generated result the reviewer chose to keep.

    Returns:
        None. Either the saved artifact name or a failure note is stored and
        shown, so repeated reruns cannot duplicate a preparation record. The
        artifact and the history record are written into the session's own
        storage directory, never into storage shared with other sessions.
    """
    try:
        data_dir = _session_data_dir()
        artifact = tracking.save_cover_letter_file(
            draft.result.cover_letter, draft.job_title, data_dir=data_dir
        )
        tracking.log_application(
            draft.job_title,
            draft.agency,
            draft.result.resume_summary,
            cover_letter_artifact=artifact.filename,
            execution_mode=(
                tracking.EXECUTION_MODE_DETERMINISTIC if draft.demo
                else tracking.EXECUTION_MODE_LIVE
            ),
            data_dir=data_dir,
        )
    except SAVE_FAILURES as error:
        st.error(f"The preparation record was not saved: {error}")
    except Exception:
        st.error("The preparation record was not saved. Please try again later.")
    else:
        st.session_state[PERSISTED_KEY][draft.job_id] = artifact.filename
        st.success(
            "Preparation materials saved. The history record describes "
            "generated materials awaiting review, not a submitted application."
        )


def _show_generated(draft: GeneratedDraft, index: int) -> None:
    """Display one generated result with review and persistence controls.

    Args:
        draft: The generated result to present.
        index: One-based position used for stable visible ordering.
    """
    label = "deterministic demo" if draft.demo else "live generation"
    with st.expander(
        f"Review draft materials for job {index} ({label})", expanded=True
    ):
        st.text(draft.job_title)
        st.caption(f"Hiring organization: {draft.agency}")
        st.markdown("**Job description analysis**")
        st.markdown(draft.result.jd_analysis)
        st.markdown("**Tailored resume summary**")
        st.text(draft.result.resume_summary)
        st.markdown("**Cover letter**")
        st.text(draft.result.cover_letter)
        st.markdown("**Professional outreach draft**")
        st.text(draft.result.outreach_message)
        st.warning(
            f"{REVIEW_REQUIRED}. This material is not submitted, sent, or "
            "approved by this application. A human must review it before any "
            "external use."
        )
        failure = st.session_state[GENERATION_FAILURE_KEY].get(draft.job_id, "")
        if failure:
            st.error(failure)
        saved = st.session_state[PERSISTED_KEY].get(draft.job_id, "")
        if saved:
            st.info(
                f"Preparation materials saved as {saved}. The record is "
                "labeled as materials generated, not as an application."
            )
        else:
            if st.button(
                SAVE_LABEL,
                key=f"save::{draft.job_id}",
                type="primary",
                help=(
                    "Persists the cover letter and adds one "
                    "application-preparation record. It does not apply, "
                    "submit, or send anything."
                ),
            ):
                _save(draft)
        first, second, third, fourth = st.columns(4)
        with first:
            st.download_button(
                "Cover letter",
                data=draft.result.cover_letter,
                file_name=_download_name("cover_letter", draft.job_id),
                mime="text/plain",
                key=f"download_cover::{draft.job_id}",
                type="primary",
            )
        with second:
            st.download_button(
                "Resume summary",
                data=draft.result.resume_summary,
                file_name=_download_name("resume_summary", draft.job_id),
                mime="text/plain",
                key=f"download_summary::{draft.job_id}",
                type="primary",
            )
        with third:
            st.download_button(
                "Job analysis",
                data=draft.result.jd_analysis,
                file_name=_download_name("jd_analysis", draft.job_id),
                mime="text/plain",
                key=f"download_analysis::{draft.job_id}",
                type="primary",
            )
        with fourth:
            st.download_button(
                "Outreach draft",
                data=draft.result.outreach_message,
                file_name=_download_name("outreach_draft", draft.job_id),
                mime="text/plain",
                key=f"download_outreach::{draft.job_id}",
                type="primary",
            )


def _history_table(records: list[tracking.ApplicationRecord]) -> None:
    """Render one preparation-history table for the supplied records.

    Args:
        records: Records to display, in file order.
    """
    st.table(
        {
            "Prepared at": [record.prepared_at for record in records],
            "Job title": [record.job_title for record in records],
            "Agency": [record.agency for record in records],
            "Cover letter file": [
                record.cover_letter_artifact or "not saved" for record in records
            ],
            "Status": [record.status for record in records],
            "Execution mode": [record.execution_mode for record in records],
        }
    )
    st.caption(
        "Rows record that materials were generated for a selection. They are "
        "not applications, submissions, or proof of contact."
    )


def _show_history(mode: str) -> None:
    """Render the retained application-preparation history by provenance.

    Reads only this session's own storage directory, so no reviewer ever sees
    another session's saved records. Records generated in the current
    execution mode are shown first; records without execution-mode
    provenance (earlier records) are shown in both modes under an explicit
    unclassified label and are never silently classified as live; records
    generated in the other mode remain preserved and are reported as a count
    without being displayed here. A storage failure renders one sanitized
    error through the accepted tracking contract instead of an unhandled
    exception, and never exposes a filesystem path or an internal detail.

    Args:
        mode: Currently selected execution mode display value.
    """
    st.subheader(HISTORY_HEADING)
    try:
        records = tracking.read_application_history(data_dir=_session_data_dir())
    except SAVE_FAILURES as error:
        st.error(f"The preparation history could not be read: {error}")
        return
    mode_token = (
        tracking.EXECUTION_MODE_DETERMINISTIC if mode == DEMO_MODE
        else tracking.EXECUTION_MODE_LIVE
    )
    other_token = (
        tracking.EXECUTION_MODE_LIVE if mode == DEMO_MODE
        else tracking.EXECUTION_MODE_DETERMINISTIC
    )
    own = [record for record in records if record.execution_mode == mode_token]
    unclassified = [
        record for record in records if record.execution_mode not in
        (tracking.EXECUTION_MODE_DETERMINISTIC, tracking.EXECUTION_MODE_LIVE)
    ]
    other = [record for record in records if record.execution_mode == other_token]
    if other:
        st.caption(
            f"{len(other)} saved record(s) belong to the other execution mode; "
            "they remain preserved and are shown only in that mode."
        )
    if not own and not unclassified:
        st.info(
            "No application-preparation records for this execution mode yet. "
            "Save a reviewed draft to create one."
        )
        return
    if own:
        st.caption(
            f"Execution mode: {mode_token}. These records were generated in "
            "the currently selected execution mode."
        )
        _history_table(own)
    if unclassified:
        st.caption(
            f"Unclassified history: {len(unclassified)} earlier record(s) "
            "without execution-mode provenance. Their original values are "
            "preserved and they are never classified as live."
        )
        _history_table(unclassified)


def _job_search_block(mode: str) -> None:
    """Render the keyword, location, search action, and its status note.

    Args:
        mode: Currently selected execution mode, used by the search action.
    """
    keyword, location = st.columns(2)
    with keyword:
        phrase = st.text_input("Keyword", key=KEYWORD_KEY)
    with location:
        place = st.text_input("Location", key=LOCATION_KEY)
    if st.button(
        SEARCH_LABEL,
        key="search::run",
        type="primary",
        help="Retrieves up to five announcements for the selected mode.",
    ):
        _search(mode=mode, keyword=phrase, location=place)
    failure = st.session_state[SEARCH_ERROR_KEY]
    message = st.session_state[SEARCH_MESSAGE_KEY]
    if failure:
        st.error(failure)
    elif message:
        st.info(message)
        _retrieved_preview(st.session_state[SEARCH_RESULTS_KEY])


def _retrieved_preview(jobs: list[USAJobsJob]) -> None:
    """Render a compact preview of the retrieved announcements.

    The rows come from the same validated result list that feeds the job
    selector, in the same order, so every row is exactly one selectable
    vacancy. No request is made here and no metadata is invented: an empty
    agency or location is shown as an explicit "Not listed" marker.

    Args:
        jobs: The validated announcements stored by the last search.
    """
    if not jobs:
        return
    st.table(
        {
            "Announcement": [job.job_id for job in jobs],
            "Job title": [job.title for job in jobs],
            "Agency": [job.agency or PREVIEW_MISSING for job in jobs],
            "Location": [job.location or PREVIEW_MISSING for job in jobs],
        }
    )


def main() -> None:
    """Render the reviewer-facing application."""
    st.set_page_config(page_title=APP_TITLE, page_icon=":mag_right:", layout="wide")
    st.title(APP_TITLE)
    st.subheader(APP_SUBTITLE)
    st.caption(BRAND_DESCRIPTION)
    _reviewer_guidance()

    if GENERATED_KEY not in st.session_state:
        st.session_state[GENERATED_KEY] = {}
    if GENERATION_FAILURE_KEY not in st.session_state:
        st.session_state[GENERATION_FAILURE_KEY] = {}
    if PERSISTED_KEY not in st.session_state:
        st.session_state[PERSISTED_KEY] = {}
    if SEARCH_MESSAGE_KEY not in st.session_state:
        st.session_state[SEARCH_MESSAGE_KEY] = ""
    if SEARCH_ERROR_KEY not in st.session_state:
        st.session_state[SEARCH_ERROR_KEY] = ""
    for widget_key, default in WORKING_INPUT_DEFAULTS.items():
        if widget_key not in st.session_state:
            st.session_state[widget_key] = default

    mode = st.sidebar.radio(
        "Execution mode",
        (DEMO_MODE, LIVE_MODE),
        index=0,
        key=MODE_KEY,
        on_change=_clear_mode_results,
        help="Deterministic demo mode shows synthetic results only.",
    )
    if SEARCH_RESULTS_KEY not in st.session_state:
        st.session_state[SEARCH_RESULTS_KEY] = []
    _present_mode(mode)
    with st.sidebar:
        st.caption(
            "Job search and draft generation each need an explicit action from "
            "you. Saved records describe generated materials, never a "
            "submitted application or a sent message."
        )

    # Emitted before every affected input (document order matters).
    st.markdown(INPUT_INSTRUCTION_STYLE, unsafe_allow_html=True)
    st.subheader("1. Job search")
    _job_search_block(mode)

    st.subheader("2. Candidate inputs")
    st.caption(
        "The resume and bio are the grounding evidence the agents read. They "
        "are not saved unless you press a save control, and only the generated "
        "summary is stored with a preparation record."
    )
    resume_text = st.text_area(
        "Resume text",
        key=RESUME_KEY,
        placeholder="Paste the resume text for this preparation.",
    )
    bio_text = st.text_area(
        "Professional bio",
        key=BIO_KEY,
        placeholder="Paste the short professional bio for this preparation.",
    )

    st.subheader("3. Select jobs and generate draft materials")
    results = st.session_state[SEARCH_RESULTS_KEY]
    if results:
        st.multiselect(
            "Select jobs to prepare",
            options=results,
            format_func=lambda job: f"{job.job_id} | {job.title}",
            key=SELECTED_KEY,
            help="Selecting a job does not start generation.",
        )
        selected = st.session_state[SELECTED_KEY]
        count = len(selected)
        if st.button(
            GENERATE_LABEL,
            key="generate::run",
            type="primary",
            disabled=not selected,
            help=(
                "Builds the accepted three-agent workflow for each selected "
                "job. In live mode this calls Gemini, so it is never automatic."
            ),
        ):
            _generate(
                mode=mode,
                selected=selected,
                resume_text=resume_text,
                bio_text=bio_text,
            )
        if selected:
            st.caption(
                f"Generate draft materials for {count} selected job(s). "
                "Already generated selections are not generated again."
            )
    else:
        st.caption("Search first, then select the jobs to prepare.")
    for job_id, failure in st.session_state[GENERATION_FAILURE_KEY].items():
        st.error(f"{job_id}: {failure}")

    st.subheader("4. Review generated materials")
    drafts = list(st.session_state[GENERATED_KEY].values())
    if not drafts:
        st.info(
            "No draft materials yet. Select jobs and use Generate Draft "
            "Materials."
        )
    for index, draft in enumerate(drafts, start=1):
        _show_generated(draft, index)

    _show_history(mode)
    st.caption(NON_AFFILIATION_DISCLAIMER)


if __name__ == "__main__":
    main()
