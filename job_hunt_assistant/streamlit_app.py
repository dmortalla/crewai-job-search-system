"""Reviewer-facing Streamlit application for the job-search assistant.

This module owns presentation, inputs, job selection, review display,
downloads, branding, and reviewer guidance only. Retrieval, orchestration,
validation, grounding, and persistence remain the accepted business modules
in this package; the interface calls them rather than reimplementing them.
Accepted functions are reached through their owning modules so tests can
prove exactly which production seam is used.

Rendering and importing require no credentials and perform no external action.
Live USAJobs retrieval and live model execution happen only when a reviewer
selects the live mode and initiates the matching action. Generated material is
an untrusted draft that requires human review; nothing here is automatically
submitted, sent, or contacted. Course-required preparation outputs
(report.md, resume_agent_output.txt, the timestamped cover-letter artifact,
and one applications_log.csv record) are written automatically into one
private, ephemeral storage directory per reviewer session immediately after a
successful generation - disclosed here and never containing the raw resume or
bio inputs; Streamlit session teardown provides no automatic cleanup, so the
directory lives until the process or its temporary storage is recycled.
"""

import base64
import io
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path

import streamlit as st
from PIL import Image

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
    "qualifications, generate tailored application materials, and download "
    "your application preparation materials."
)
NON_AFFILIATION_DISCLAIMER = (
    "An independent application. Not affiliated with or endorsed by the "
    "U.S. government."
)
# Operational statement shown directly beneath the Execution Mode radio in the
# main content column (relocated from the sidebar at Step 244, text verbatim).
MODE_OPERATIONAL_STATEMENT = (
    "Job search and draft generation each need an explicit action from "
    "you. After each successful generation the course-required "
    "preparation outputs are written automatically to this session's "
    "own temporary storage - never your raw resume or bio, and never "
    "a submitted application or a sent message."
)
TOP_RESULTS = 5
REVIEW_REQUIRED = "DRAFT FOR HUMAN REVIEW"
DEMO_MODE = "Deterministic demo (no credentials, synthetic data)"
LIVE_MODE = "Live (credentials required)"
DEMO_NOTICE = (
    "DETERMINISTIC REVIEWER DEMO: synthetic sample prose, not produced by "
    "Gemini or CrewAI live inference."
)
SEARCH_LABEL = "Search jobs"
GENERATE_LABEL = "Generate Draft Materials"
DOWNLOAD_SECTION_HEADING = "Download preparation materials"
DOWNLOAD_ALL_LABEL = "Download All Preparation Materials"
DOWNLOAD_SECTION_NOTE = (
    "Each button downloads one preparation material. Download All Preparation "
    "Materials packages all four preparation materials — the job description "
    "analysis, the resume summary, the cover letter, and the outreach draft — "
    "into one ZIP archive."
)
MODE_KEY = "execution_mode"
SEARCH_RESULTS_KEY = "search_results"
SEARCH_MESSAGE_KEY = "search_message"
GENERATED_KEY = "generated_results"
GENERATION_FAILURE_KEY = "generation_failures"
PERSIST_FAILURE_KEY = "persistence_failures"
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
BRAND_ASSETS_DIR = Path(__file__).resolve().parent / "assets" / "branding"
HEADER_CROP_BOX = (0, 199, 699, 354)
BRAND_HEADER_ALT = (
    "Darrell Mortalla — DM AI Engineering: Enterprise AI/ML, Agentic "
    "Systems, Reliability, Safety, Observability."
)
BRAND_FOOTER_ALT = (
    "Darrell Mortalla, Independent AI Engineering. Links to GitHub, "
    "LinkedIn, and the Portfolio site."
)
# Inline style shared by both banner images. Streamlit 1.68.0 styles every
# markdown image with ``object-fit: scale-down``, which stretches the element
# box to the column but never paints the artwork larger than its intrinsic
# size. ``object-fit: contain`` overrides that so the painted artwork fills the
# box; ``height:auto`` keeps the box at the artwork's own aspect ratio.
BRAND_IMAGE_STYLE = "width:100%;height:auto;display:block;object-fit:contain;"
FOOTER_LINKS: tuple[tuple[str, str, float, float], ...] = (
    ("GitHub", "https://github.com/dmortalla", 42.96, 16.62),
    (
        "LinkedIn",
        "https://www.linkedin.com/in/darrell-mortalla-77857012a",
        59.72,
        18.45,
    ),
    ("Portfolio", "https://dmortalla.dev", 78.31, 21.69),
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
    selections, generated drafts, failure and completion markers) and
    restores the working inputs to their accepted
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
    action, and the automatic session storage and its records are never
    touched by the mode reset.

    Returns:
        None.
    """
    st.session_state[SEARCH_RESULTS_KEY] = []
    st.session_state[SEARCH_MESSAGE_KEY] = ""
    st.session_state[SEARCH_ERROR_KEY] = ""
    st.session_state[GENERATED_KEY] = {}
    st.session_state[GENERATION_FAILURE_KEY] = {}
    st.session_state[PERSIST_FAILURE_KEY] = {}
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
            "\n1. Generate draft materials, read every draft, then use the "
            "download controls to keep any or all of the four preparation "
            "materials."
        )
        st.markdown(
            "**Workflow:** JD Analyst → Resume/Cover Letter Agent → Messaging "
            "Agent → human review.\n\n"
            "**Boundaries:** this application never submits an application, "
            "never sends a message, and never contacts an employer or agency. "
            "Every generated block is a draft that a human must review before "
            "any external use, and the automatic temporary record describes "
            "preparation only."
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
        None. Per-job drafts, failure notes, and automatic-persistence notes
        are stored for display. An already-generated job is never generated
        again, so repeated actions neither repeat live model work nor create
        duplicate preparation records.
    """
    failures: dict[str, str] = {}
    persistence_notes: dict[str, str] = {}
    for job in selected:
        if job.job_id in st.session_state[GENERATED_KEY]:
            continue
        if mode == DEMO_MODE:
            draft = GeneratedDraft(
                job_id=job.job_id,
                job_title=job.title,
                agency=job.agency,
                result=_demo_result(job),
                demo=True,
            )
            st.session_state[GENERATED_KEY][job.job_id] = draft
            _persist_draft(draft, mode, persistence_notes)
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
            _persist_draft(
                st.session_state[GENERATED_KEY][job.job_id],
                mode,
                persistence_notes,
            )
    st.session_state[GENERATION_FAILURE_KEY] = failures
    st.session_state[PERSIST_FAILURE_KEY] = persistence_notes


def _persist_draft(
    draft: GeneratedDraft, mode: str, notes: dict[str, str]
) -> None:
    """Run the course-required automatic persistence for one generated draft.

    Called exactly once per freshly generated draft, immediately after the
    validated result is stored, so Streamlit reruns and download actions can
    never create duplicate records. The underlying helper writes the
    course-required report.md and resume_agent_output.txt files, stores the
    timestamped cover-letter artifact, and appends one preparation record -
    all inside this session's isolated ephemeral directory, without the raw
    resume or bio inputs.

    Args:
        draft: The newly generated, fully validated draft.
        mode: Execution mode the draft was generated in.
        notes: Persistence-failure notes keyed by job identifier.

    Returns:
        None. Either the record is stored or one sanitized note is added;
        the draft itself always remains available for review and download.
    """
    mode_token = (
        tracking.EXECUTION_MODE_DETERMINISTIC if mode == DEMO_MODE
        else tracking.EXECUTION_MODE_LIVE
    )
    try:
        orchestrator.persist_preparation(
            draft.result,
            draft.job_title,
            draft.agency,
            execution_mode=mode_token,
            data_dir=_session_data_dir(),
        )
    except SAVE_FAILURES as error:
        notes[draft.job_id] = (
            "The draft was generated, but its automatic preparation record "
            f"could not be stored: {error}"
        )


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
        state, so every rerun, mode switch, and automatic preparation record
        within the session uses the same storage identity while independent
        sessions never share one.

    Raises:
        TrackingStorageError: The directory could not be created.
    """
    if STORAGE_DIR_KEY not in st.session_state:
        st.session_state[STORAGE_DIR_KEY] = _new_session_data_dir()
    directory: Path = st.session_state[STORAGE_DIR_KEY]
    return directory


def _archive_name(job_id: str) -> str:
    """Build a safe ZIP download name for one draft's preparation materials.

    Args:
        job_id: Untrusted job identifier reduced to a safe fragment.

    Returns:
        A file name made of a fixed prefix, a restricted fragment, and a
        zip extension. No candidate, agency, or model text reaches the name.
    """
    return f"preparation_materials_{_safe_fragment(job_id) or 'draft'}.zip"


def _zip_all_draft(draft: GeneratedDraft) -> bytes:
    """Package all four preparation materials of one draft into a ZIP.

    Args:
        draft: The generated result to package.

    Returns:
        The in-memory ZIP archive bytes containing exactly the four
        preparation materials with the same safe file names the individual
        downloads use. Nothing is written to disk and no content from any
        other job, session, or mode can enter the archive.
    """
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(
            _download_name("cover_letter", draft.job_id),
            draft.result.cover_letter,
        )
        archive.writestr(
            _download_name("resume_summary", draft.job_id),
            draft.result.resume_summary,
        )
        archive.writestr(
            _download_name("jd_analysis", draft.job_id),
            draft.result.jd_analysis,
        )
        archive.writestr(
            _download_name("outreach_draft", draft.job_id),
            draft.result.outreach_message,
        )
    return buffer.getvalue()


def _show_generated(draft: GeneratedDraft, index: int) -> None:
    """Display one generated result with review and download controls.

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
        st.markdown(f"**{DOWNLOAD_SECTION_HEADING}**")
        st.caption(DOWNLOAD_SECTION_NOTE)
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
        st.download_button(
            DOWNLOAD_ALL_LABEL,
            data=_zip_all_draft(draft),
            file_name=_archive_name(draft.job_id),
            mime="application/zip",
            key=f"download_all::{draft.job_id}",
            type="primary",
            help=(
                "Packages all four preparation materials for this job into "
                "one ZIP archive. It does not apply, submit, or send anything."
            ),
        )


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


def _brand_header() -> None:
    """Render the approved personal branding banner above the title.

    Loads the owner-supplied original header asset and presents only the
    branding region established by the Step 235.1 assessment: the source
    canvas is 699x354 and its top band (rows 0-198, transparent, plus a
    stray black-dot artifact) carries no branding content, so the image is
    cropped in memory at presentation time with the fixed box
    (0, 199, 699, 354) -> 699x155. The original file is never modified and
    no substitute asset is used. Rendering is width-based, so proportions
    are preserved on desktop and mobile, and the banner spans the full
    main application content width responsively (no fixed pixel cap).

    Returns:
        None.
    """
    with Image.open(BRAND_ASSETS_DIR / "header.webp") as source:
        banner = source.crop(HEADER_CROP_BOX)
    buffer = io.BytesIO()
    banner.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    st.markdown(
        '<div style="width:100%;">'
        f'<img src="data:image/png;base64,{encoded}" '
        f'alt="{BRAND_HEADER_ALT}" '
        f'style="{BRAND_IMAGE_STYLE}"></div>',
        unsafe_allow_html=True,
    )


def _brand_footer() -> None:
    """Render the approved footer banner with its three functional links.

    The owner-supplied footer asset is embedded verbatim as a data URI
    (710x102, unmodified) and the three link tiles established by the Step
    235.1 assessment become individually clickable, keyboard-focusable
    anchors positioned by percentage over the image, so the click targets
    stay aligned with the artwork at every viewport width. The banner
    spans the full main application content width responsively (no fixed
    pixel cap).

    Returns:
        None.
    """
    encoded = base64.b64encode(
        (BRAND_ASSETS_DIR / "footer.webp").read_bytes()
    ).decode("ascii")
    overlays = "".join(
        f'<a href="{url}" target="_blank" rel="noopener noreferrer" '
        f'aria-label="{name} (opens in a new tab)" '
        f'style="position:absolute;top:0;left:{left:.2f}%;'
        f'width:{width:.2f}%;height:100%;display:block;"></a>'
        for name, url, left, width in FOOTER_LINKS
    )
    st.markdown(
        '<div style="position:relative;width:100%;">'
        f'<img src="data:image/webp;base64,{encoded}" '
        f'alt="{BRAND_FOOTER_ALT}" '
        f'style="{BRAND_IMAGE_STYLE}">'
        f"{overlays}</div>",
        unsafe_allow_html=True,
    )


def main() -> None:
    """Render the reviewer-facing application."""
    st.set_page_config(page_title=APP_TITLE, page_icon=":mag_right:", layout="wide")
    _brand_header()
    st.title(APP_TITLE)
    st.subheader(APP_SUBTITLE)
    st.caption(BRAND_DESCRIPTION)
    _reviewer_guidance()

    if GENERATED_KEY not in st.session_state:
        st.session_state[GENERATED_KEY] = {}
    if GENERATION_FAILURE_KEY not in st.session_state:
        st.session_state[GENERATION_FAILURE_KEY] = {}
    if PERSIST_FAILURE_KEY not in st.session_state:
        st.session_state[PERSIST_FAILURE_KEY] = {}
    if SEARCH_MESSAGE_KEY not in st.session_state:
        st.session_state[SEARCH_MESSAGE_KEY] = ""
    if SEARCH_ERROR_KEY not in st.session_state:
        st.session_state[SEARCH_ERROR_KEY] = ""
    for widget_key, default in WORKING_INPUT_DEFAULTS.items():
        if widget_key not in st.session_state:
            st.session_state[widget_key] = default

    mode = st.radio(
        "Execution mode",
        (DEMO_MODE, LIVE_MODE),
        index=0,
        key=MODE_KEY,
        on_change=_clear_mode_results,
        help="Deterministic demo mode shows synthetic results only.",
    )
    if SEARCH_RESULTS_KEY not in st.session_state:
        st.session_state[SEARCH_RESULTS_KEY] = []
    st.caption(MODE_OPERATIONAL_STATEMENT)
    _present_mode(mode)

    # Emitted before every affected input (document order matters).
    st.markdown(INPUT_INSTRUCTION_STYLE, unsafe_allow_html=True)
    st.subheader("1. Job search")
    _job_search_block(mode)

    st.subheader("2. Candidate inputs")
    st.caption(
        "The resume and bio are the grounding evidence the agents read. They "
        "are never stored; after each successful generation the four prepared "
        "documents are written automatically to this session's own temporary "
        "storage for download during this session."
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

    persistence_notes = st.session_state[PERSIST_FAILURE_KEY]
    for job_id, note in persistence_notes.items():
        st.warning(f"{job_id}: {note}")

    st.caption(NON_AFFILIATION_DISCLAIMER)
    _brand_footer()


if __name__ == "__main__":
    main()
