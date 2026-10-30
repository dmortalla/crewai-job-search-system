"""Deterministic offline tests for application-preparation persistence.

Every test writes only inside a pytest temporary directory. No network,
provider, credential, or external action is involved.
"""

import shutil
import subprocess
from pathlib import Path
from unittest.mock import Mock

import pytest
from langchain_core.messages import AIMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from job_hunt_assistant import orchestrator
from job_hunt_assistant.agents.jd_analyst import REPORT_SECTIONS
from job_hunt_assistant.agents.messaging_agent import validate_messaging_output
from job_hunt_assistant.agents.resume_cl_agent import (
    COVER_LETTER_MARKER,
    RESUME_MARKER,
    parse_resume_cl_output,
)
from job_hunt_assistant.utils import tracking

REPO_ROOT = Path(__file__).resolve().parents[1]
HEADER_LINE = ",".join(tracking.HISTORY_COLUMNS)
ANALYSIS = "\n".join(
    f"## {heading}\nSynthetic job signal." for heading in REPORT_SECTIONS
)
DRAFTS = (
    f"{RESUME_MARKER}\nDRAFT FOR HUMAN REVIEW: maintained CSV scripts.\n"
    f"{COVER_LETTER_MARKER}\nDRAFT FOR HUMAN REVIEW: interested in analyst work."
)
MESSAGE = "DRAFT FOR HUMAN REVIEW: I use Python and am interested in this analyst role."
ORCHESTRATOR_INPUTS = dict(
    job_description="Synthetic analyst role: Python; clearance required.",
    resume_text="Resume-only fact: maintained CSV scripts.",
    user_bio="Bio-only fact: uses Python.",
    agency_name="Synthetic Agency",
)


def _snapshot(directory: Path) -> dict[str, int]:
    """Return a comparable map of the files inside a directory."""
    if not directory.exists():
        return {}
    return {
        str(path.relative_to(directory)): path.stat().st_size
        for path in sorted(directory.rglob("*"))
        if path.is_file()
    }


def _fake_chat() -> Mock:
    """Return a deterministic stand-in for the Gemini chat model."""
    model = Mock(spec=ChatGoogleGenerativeAI)
    model.invoke.side_effect = [
        AIMessage(content="Final Answer:\n" + value)
        for value in (ANALYSIS, DRAFTS, MESSAGE)
    ]
    return model


class _FailingHandle:
    """Wrap a real file handle and fail every write it receives."""

    def __init__(self, handle) -> None:
        """Store the wrapped handle.

        Args:
            handle: Real file handle to wrap.
        """
        self._handle = handle

    def write(self, data: bytes) -> int:
        """Fail the write to simulate a storage error.

        Args:
            data: Bytes the caller intended to write.

        Raises:
            OSError: Always, to model an unwritable artifact.
        """
        raise OSError("simulated write failure")

    def __enter__(self) -> "_FailingHandle":
        """Enter the wrapped handle's context.

        Returns:
            This wrapper.
        """
        self._handle.__enter__()
        return self

    def __exit__(self, *args) -> bool:
        """Close the wrapped handle.

        Args:
            *args: Exception information from the managed block.

        Returns:
            Whatever the wrapped handle reports.
        """
        return self._handle.__exit__(*args)


def test_first_record_creates_the_expected_csv_schema(tmp_path):
    tracking.log_application("Data Analyst", "Agency", "Summary", data_dir=tmp_path)
    path = tmp_path / tracking.HISTORY_FILENAME
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[0] == HEADER_LINE
    assert len(lines) == 2


def test_second_record_appends_without_replacing_the_first(tmp_path):
    path = tmp_path / tracking.HISTORY_FILENAME
    tracking.log_application("First Job", "Agency", "First summary", data_dir=tmp_path)
    original = path.read_bytes()
    tracking.log_application(
        "Second Job", "Agency", "Second summary", data_dir=tmp_path
    )
    updated = path.read_bytes()
    assert updated.startswith(original)
    assert original in updated
    records = tracking.read_application_history(data_dir=tmp_path)
    assert [record.job_title for record in records] == ["First Job", "Second Job"]


def test_header_appears_exactly_once(tmp_path):
    for index in range(4):
        tracking.log_application(
            f"Job number {index}", "Agency", f"Summary {index}", data_dir=tmp_path
        )
    text = (tmp_path / tracking.HISTORY_FILENAME).read_text(encoding="utf-8")
    assert text.count(HEADER_LINE) == 1
    assert len(tracking.read_application_history(data_dir=tmp_path)) == 4


def test_multiple_preparation_records_remain_readable(tmp_path):
    for index in range(5):
        tracking.log_application(
            f"Job {index}", f"Agency {index}", f"Summary {index}", data_dir=tmp_path
        )
    records = tracking.read_application_history(data_dir=tmp_path)
    assert len(records) == 5
    assert records[0].job_title == "Job 0"
    assert records[-1].agency == "Agency 4"
    assert all(record.status == tracking.PREPARATION_STATUS for record in records)


@pytest.mark.parametrize(
    "title,agency,summary",
    [
        ("Analyst, Data", "Agency, Inc.", "Summary, with a comma"),
        ('Analyst "Senior"', 'Agency "Official"', 'Summary with "quotes" inside'),
        ("Line one\nLine two", "Agency\nAcross lines", "Summary\nAcross lines"),
        ("Analyste，带着逗号", "Agence, Générale", "Résumé — déjà vu ✅"),
    ],
)
def test_field_content_round_trips_exactly(tmp_path, title, agency, summary):
    tracking.log_application(title, agency, summary, data_dir=tmp_path)
    record = tracking.read_application_history(data_dir=tmp_path)[0]
    assert record.job_title == title
    assert record.agency == agency
    assert record.resume_summary == summary


@pytest.mark.parametrize(
    "field,value",
    [
        ("job_title", None),
        ("job_title", ""),
        ("job_title", "   "),
        ("job_title", 7),
        ("job_title", "Bad\x00Title"),
        ("agency", None),
        ("agency", ""),
        ("agency", "  \t "),
        ("agency", ["Agency"]),
        ("agency", "Bad\x07Agency"),
        ("resume_summary", None),
        ("resume_summary", ""),
        ("resume_summary", "\n\n"),
        ("resume_summary", 42),
        ("resume_summary", "Bad\x1bSummary"),
    ],
)
def test_invalid_history_inputs_are_rejected(tmp_path, field, value):
    arguments = {"job_title": "Title", "agency": "Agency", "resume_summary": "Summary"}
    arguments[field] = value
    with pytest.raises(tracking.TrackingInputError):
        tracking.log_application(**arguments, data_dir=tmp_path)
    assert not (tmp_path / tracking.HISTORY_FILENAME).exists()


@pytest.mark.parametrize(
    "value", [None, "", "   ", 7, ["body"], "Bad\x00Body"]
)
def test_invalid_cover_letter_is_rejected(tmp_path, value):
    with pytest.raises(tracking.TrackingInputError):
        tracking.save_cover_letter_file(value, data_dir=tmp_path)
    assert not (tmp_path / tracking.COVER_LETTER_DIRNAME).exists()


def test_cover_letter_filenames_are_unique(tmp_path):
    names = {
        tracking.save_cover_letter_file("body", data_dir=tmp_path).filename
        for _ in range(8)
    }
    assert len(names) == 8
    assert len(list((tmp_path / tracking.COVER_LETTER_DIRNAME).glob("*.txt"))) == 8


def test_existing_artifact_is_never_overwritten(tmp_path, monkeypatch):
    monkeypatch.setattr(
        tracking, "_artifact_filename", lambda created: "cover_letter_fixed.txt"
    )
    first = tracking.save_cover_letter_file("first body", data_dir=tmp_path)
    assert first.read_text() == "first body"
    with pytest.raises(tracking.TrackingStorageError) as caught:
        tracking.save_cover_letter_file("second body", data_dir=tmp_path)
    assert first.read_text() == "first body"
    assert "second body" not in str(caught.value)


@pytest.mark.parametrize(
    "hostile",
    [
        "../../etc/passwd",
        "..\\..\\windows\\system32",
        "/absolute/path",
        "C:\\Windows\\evil.txt",
        "....//....//escape.txt",
    ],
)
def test_path_traversal_attempts_cannot_escape_the_artifact_directory(
    tmp_path, hostile
):
    artifact = tracking.save_cover_letter_file("DRAFT body", hostile, data_dir=tmp_path)
    directory = (tmp_path / tracking.COVER_LETTER_DIRNAME).resolve()
    assert artifact.path.parent.resolve() == directory
    assert artifact.path.resolve().is_relative_to(directory)
    assert "/" not in artifact.filename
    assert "\\" not in artifact.filename
    assert ".." not in artifact.filename


def test_artifact_name_that_would_escape_the_directory_is_refused(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(
        tracking, "_artifact_filename", lambda created: "../../escape.txt"
    )
    with pytest.raises(tracking.TrackingPathError):
        tracking.save_cover_letter_file("body", data_dir=tmp_path)
    assert not (tmp_path.parent / "escape.txt").exists()


def test_generated_filename_does_not_expose_candidate_or_model_content(tmp_path):
    private_title = "Confidential Role for Jane Doe"
    private_body = "DRAFT FOR HUMAN REVIEW: Jane Doe, PhD, clearance SECRET-42"
    artifact = tracking.save_cover_letter_file(
        private_body, private_title, data_dir=tmp_path
    )
    for fragment in ("Jane", "Doe", "Confidential", "PhD", "SECRET-42", "clearance"):
        assert fragment not in artifact.filename
    assert artifact.filename.startswith("cover_letter_")
    assert artifact.filename.endswith(".txt")
    assert artifact.job_title == private_title


def test_missing_directories_are_created_safely(tmp_path):
    target = tmp_path / "deep" / "nested" / "data"
    artifact = tracking.save_cover_letter_file("body", data_dir=target)
    assert artifact.path.exists()
    tracking.log_application("Title", "Agency", "Summary", data_dir=target)
    assert (target / tracking.HISTORY_FILENAME).exists()


def test_caller_controlled_data_directory_is_used(tmp_path, monkeypatch):
    default = tmp_path / "default"
    monkeypatch.setattr(tracking, "DEFAULT_DATA_DIR", default)
    custom = tmp_path / "custom"
    artifact = tracking.save_cover_letter_file("body", data_dir=custom)
    tracking.log_application("Title", "Agency", "Summary", data_dir=custom)
    assert artifact.path.is_relative_to(custom)
    assert (custom / tracking.HISTORY_FILENAME).exists()
    assert not default.exists()


def test_cover_letter_content_is_stored_verbatim(tmp_path):
    body = 'DRAFT FOR HUMAN REVIEW: "quoted", comma\nsecond line\ttabbed\r\nCRLF'
    artifact = tracking.save_cover_letter_file(body, data_dir=tmp_path)
    assert artifact.read_text() == body
    assert artifact.path.read_bytes().decode("utf-8") == body


def test_history_records_never_claim_an_application_was_submitted(tmp_path):
    record = tracking.log_application("Title", "Agency", "Summary", data_dir=tmp_path)
    assert record.status == tracking.PREPARATION_STATUS
    assert "applied" not in record.status.casefold()
    assert "submitted" not in record.status.casefold()
    text = (tmp_path / tracking.HISTORY_FILENAME).read_text(encoding="utf-8")
    assert "applied" not in text.casefold()
    assert "submitted" not in text.casefold()


def test_persistence_errors_are_content_safe(tmp_path):
    private_summary = "SECRET_RESUME_SUMMARY_CONTENT"
    with pytest.raises(tracking.TrackingInputError) as caught:
        tracking.log_application(
            "Title\x00", "Agency", private_summary, data_dir=tmp_path
        )
    assert private_summary not in str(caught.value)
    assert "Title" not in str(caught.value)
    assert caught.value.__context__ is None

    (tmp_path / tracking.HISTORY_FILENAME).mkdir()
    with pytest.raises(tracking.TrackingStorageError) as caught:
        tracking.log_application("Title", "Agency", private_summary, data_dir=tmp_path)
    assert private_summary not in str(caught.value)
    assert caught.value.__cause__ is not None


def test_failed_append_leaves_the_existing_history_intact(tmp_path, monkeypatch):
    tracking.log_application("First Job", "Agency", "First summary", data_dir=tmp_path)
    path = tmp_path / tracking.HISTORY_FILENAME
    original = path.read_bytes()
    real_open = Path.open

    def failing_open(self, *args, **kwargs):
        handle = real_open(self, *args, **kwargs)
        if self == path:
            return _FailingHandle(handle)
        return handle

    monkeypatch.setattr(Path, "open", failing_open)
    with pytest.raises(tracking.TrackingStorageError):
        tracking.log_application(
            "Second Job", "Agency", "Second summary", data_dir=tmp_path
        )
    monkeypatch.undo()
    assert path.read_bytes() == original
    assert len(tracking.read_application_history(data_dir=tmp_path)) == 1


def test_artifact_reference_must_be_a_plain_file_name(tmp_path):
    for hostile in ("../escape.txt", "sub/dir.txt", "..", ".", "back\\slash.txt"):
        with pytest.raises(tracking.TrackingInputError):
            tracking.log_application(
                "Title",
                "Agency",
                "Summary",
                cover_letter_artifact=hostile,
                data_dir=tmp_path,
            )
    assert not (tmp_path / tracking.HISTORY_FILENAME).exists()


def test_missing_history_file_reads_as_an_empty_history(tmp_path):
    assert tracking.read_application_history(data_dir=tmp_path) == []


def test_unexpected_history_schema_is_reported(tmp_path):
    path = tmp_path / tracking.HISTORY_FILENAME
    path.write_text("wrong,header\nvalue\n", encoding="utf-8")
    with pytest.raises(tracking.TrackingError):
        tracking.read_application_history(data_dir=tmp_path)


def test_malformed_history_record_is_reported(tmp_path):
    path = tmp_path / tracking.HISTORY_FILENAME
    path.write_text(f"{HEADER_LINE}\nonly,two\n", encoding="utf-8")
    with pytest.raises(tracking.TrackingError):
        tracking.read_application_history(data_dir=tmp_path)


def test_no_credentials_are_read_or_required(tmp_path, monkeypatch):
    for name in (
        "GEMINI_API_KEY",
        "USAJOBS_API_KEY",
        "GOOGLE_API_KEY",
        "GOOGLE_APPLICATION_CREDENTIALS",
    ):
        monkeypatch.delenv(name, raising=False)
    assert not hasattr(tracking, "load_config")
    assert not hasattr(tracking, "Configuration")
    artifact = tracking.save_cover_letter_file("body", data_dir=tmp_path)
    record = tracking.log_application("Title", "Agency", "Summary", data_dir=tmp_path)
    assert artifact.path.exists()
    assert record.status == tracking.PREPARATION_STATUS


def test_no_network_or_provider_capability_is_present():
    forbidden = {
        "requests",
        "httpx",
        "httpx2",
        "socket",
        "urllib",
        "http",
        "crewai",
        "langchain_google_genai",
    }
    assert not forbidden & set(dir(tracking))


def test_no_submission_or_messaging_capability_exists():
    forbidden = {
        "send",
        "send_message",
        "submit",
        "submit_application",
        "email",
        "apply",
        "post",
        "contact_agency",
    }
    assert not forbidden & set(dir(tracking))
    assert not hasattr(tracking, "submissions")
    assert not hasattr(tracking, "outbox")


def test_run_job_search_remains_free_of_implicit_persistence(tmp_path, monkeypatch):
    runtime = tracking.DEFAULT_DATA_DIR
    before = _snapshot(runtime)
    monkeypatch.setattr(tracking, "DEFAULT_DATA_DIR", tmp_path / "unused")
    result = orchestrator.run_job_search(**ORCHESTRATOR_INPUTS, chat_model=_fake_chat())
    assert result.outreach_message == MESSAGE
    assert _snapshot(runtime) == before
    assert list(tmp_path.iterdir()) == []
    assert not hasattr(orchestrator, "save_cover_letter_file")
    assert not hasattr(orchestrator, "log_application")


def test_accepted_story_contracts_remain_unchanged():
    summary, letter = parse_resume_cl_output(DRAFTS)
    assert summary == "DRAFT FOR HUMAN REVIEW: maintained CSV scripts."
    assert letter == "DRAFT FOR HUMAN REVIEW: interested in analyst work."
    assert validate_messaging_output(MESSAGE) == MESSAGE
    assert REPORT_SECTIONS[0] == "Role Summary"
    assert RESUME_MARKER in DRAFTS and COVER_LETTER_MARKER in DRAFTS


def test_generated_test_artifacts_stay_inside_the_temporary_directory(tmp_path):
    artifact = tracking.save_cover_letter_file("body", data_dir=tmp_path)
    tracking.log_application("Title", "Agency", "Summary", data_dir=tmp_path)
    assert artifact.path.is_relative_to(tmp_path)
    assert (tmp_path / tracking.HISTORY_FILENAME).is_relative_to(tmp_path)
    assert sorted(path.name for path in tmp_path.iterdir()) == sorted(
        [tracking.COVER_LETTER_DIRNAME, tracking.HISTORY_FILENAME]
    )


def test_runtime_artifact_locations_are_git_ignored():
    git = shutil.which("git")
    if git is None:
        pytest.skip("git is not available")
    for relative in (
        "job_hunt_assistant/data/applications_log.csv",
        "job_hunt_assistant/data/cover_letters/cover_letter_example.txt",
        "job_hunt_assistant/data/sample_resume.txt",
        "job_hunt_assistant/data/candidate_profile.json",
    ):
        completed = subprocess.run(
            [git, "check-ignore", "-q", relative], cwd=REPO_ROOT
        )
        assert completed.returncode == 0, relative


def test_no_runtime_artifacts_are_tracked_in_version_control():
    git = shutil.which("git")
    if git is None:
        pytest.skip("git is not available")
    completed = subprocess.run(
        [git, "ls-files", "job_hunt_assistant/data"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    tracked = [line for line in completed.stdout.splitlines() if line]
    assert tracked == ["job_hunt_assistant/data/cover_letters/.gitkeep"]
