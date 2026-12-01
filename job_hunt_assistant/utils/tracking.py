"""Persist application-preparation history and cover-letter draft artifacts.

Records and artifacts describe preparation only: generated materials that are
waiting for a human to review them. Nothing here submits an application, sends
a message, contacts an agency, or updates an external system. Persisted content
is untrusted draft material; it grants no authority and never becomes an
approved or submitted application.

Artifacts are written under a caller-selected directory so tests and later
UIs never place private runtime content in tracked repository locations.
"""

import csv
import io
import os
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[1] / "data"
COVER_LETTER_DIRNAME = "cover_letters"
HISTORY_FILENAME = "applications_log.csv"
HISTORY_COLUMNS = (
    "prepared_at",
    "job_title",
    "agency",
    "resume_summary",
    "cover_letter_artifact",
    "status",
)
EXECUTION_MODE_DETERMINISTIC = "deterministic"
EXECUTION_MODE_LIVE = "live"
EXECUTION_MODE_UNKNOWN = "unknown"
_EXECUTION_MODE_TOKENS = (EXECUTION_MODE_DETERMINISTIC, EXECUTION_MODE_LIVE)
HISTORY_COLUMNS_V2 = HISTORY_COLUMNS + ("execution_mode",)
PREPARATION_STATUS = "materials_generated"
_TOKEN_LENGTH = 16


class TrackingError(RuntimeError):
    """Base class for safe application-preparation persistence errors."""


class TrackingInputError(ValueError):
    """Indicate malformed caller input without echoing caller values."""


class TrackingStorageError(TrackingError):
    """Indicate that a persistence operation could not be completed safely."""


class TrackingPathError(TrackingError):
    """Indicate a write target outside the authorized artifact directory."""


@dataclass(frozen=True)
class CoverLetterArtifact:
    """Describe one stored cover-letter draft for later human review.

    Attributes:
        path: Location of the stored artifact.
        filename: File name of the stored artifact.
        created_at: ISO 8601 UTC timestamp of the artifact creation.
        job_title: Optional job title the draft was prepared for. It is kept
            as metadata and never becomes part of the file name.
    """

    path: Path
    filename: str
    created_at: str
    job_title: str = ""

    def read_text(self) -> str:
        """Return the stored draft exactly as it was persisted.

        Returns:
            The artifact content, including any line breaks it contained.

        Raises:
            TrackingStorageError: The artifact could not be read safely.
        """
        try:
            with self.path.open("r", encoding="utf-8", newline="") as handle:
                return handle.read()
        except (OSError, UnicodeError):
            raise TrackingStorageError(
                "The cover-letter artifact could not be read; check its location."
            ) from TrackingError("Sanitized cover-letter read failure.")


@dataclass(frozen=True)
class ApplicationRecord:
    """Describe one application-preparation record.

    A record documents generated materials awaiting human review. It is never
    evidence that an application was submitted, sent, or approved.

    Attributes:
        prepared_at: ISO 8601 UTC timestamp of the preparation record.
        job_title: Job title the materials were prepared for.
        agency: Hiring organization the materials were prepared for.
        resume_summary: Generated resume summary retained for later review.
        cover_letter_artifact: File name of the stored cover-letter artifact.
        status: Preparation status; never an application-submission status.
        execution_mode: Workflow provenance of the generated materials:
            ``deterministic`` or ``live`` for new records; ``unknown`` for
            earlier records that predate provenance tracking. It is never
            inferred from job-title text or display state.
    """

    prepared_at: str
    job_title: str
    agency: str
    resume_summary: str
    cover_letter_artifact: str = ""
    status: str = PREPARATION_STATUS
    execution_mode: str = EXECUTION_MODE_UNKNOWN


def _text(value: str, name: str) -> str:
    """Return caller text unchanged once it is safe to store.

    Args:
        value: Caller-supplied text.
        name: Field name used in content-free error messages.

    Returns:
        The original text, preserved exactly so commas, quotes, line breaks,
        and Unicode round-trip through the storage format.

    Raises:
        TrackingInputError: The value is not text, is blank, or contains
            control characters. The value is never echoed.
    """
    if not isinstance(value, str) or not value.strip():
        raise TrackingInputError(f"Provide a non-blank string for {name}.")
    if any(
        ord(char) < 32 and char not in "\t\n\r" or ord(char) == 127 for char in value
    ):
        raise TrackingInputError(f"Remove control characters from {name}.")
    return value


def _utcnow() -> datetime:
    """Return the current UTC time; callers may replace this clock."""
    return datetime.now(UTC)


def _artifact_filename(created_at: datetime) -> str:
    """Build a unique, traversal-safe artifact file name.

    Args:
        created_at: Creation time used for the timestamp fragment.

    Returns:
        A file name built from fixed fragments only: a prefix, a UTC timestamp,
        and a random token. No caller, job, or model text reaches the path.
    """
    stamp = created_at.strftime("%Y%m%dT%H%M%SZ")
    token = uuid.uuid4().hex[:_TOKEN_LENGTH]
    return f"cover_letter_{stamp}_{token}.txt"


def _data_root(data_dir: Path | str | None) -> Path:
    """Resolve the directory that owns generated artifacts.

    Args:
        data_dir: Caller-selected directory, or None for the course layout.

    Returns:
        The resolved directory to use for generated artifacts.

    Raises:
        TrackingInputError: The supplied directory is not a usable path.
    """
    if data_dir is None:
        return DEFAULT_DATA_DIR
    if isinstance(data_dir, str):
        data_dir = Path(data_dir)
    if not isinstance(data_dir, Path):
        raise TrackingInputError("Provide a directory path for generated artifacts.")
    return data_dir


def _artifact_directory(root: Path) -> Path:
    """Return the cover-letter directory inside the supplied root.

    Args:
        root: Directory that owns generated artifacts.

    Returns:
        The cover-letter directory, which may not exist yet.
    """
    return root / COVER_LETTER_DIRNAME


def _csv_line(values: tuple[str, ...]) -> str:
    """Render one CSV line, quoting fields that need it.

    Args:
        values: Field values in column order.

    Returns:
        A single CSV record terminated by a line break.
    """
    buffer = io.StringIO()
    csv.writer(buffer).writerow(values)
    return buffer.getvalue()


_HISTORY_HEADER_V2 = _csv_line(HISTORY_COLUMNS_V2)
_HISTORY_HEADER_LEGACY = _csv_line(HISTORY_COLUMNS)


def _record_line(record: ApplicationRecord) -> str:
    """Render one history record as a CSV line.

    Args:
        record: Preparation record to render.

    Returns:
        A single CSV record terminated by a line break.
    """
    return _csv_line(
        (
            record.prepared_at,
            record.job_title,
            record.agency,
            record.resume_summary,
            record.cover_letter_artifact,
            record.status,
            record.execution_mode,
        )
    )


def _ensure_provenance_schema(path: Path) -> None:
    """Prepare an existing history file for provenance-column records.

    A file that does not exist, or exists but is completely empty, is left
    untouched; the next append creates it with the provenance header. A file
    carrying the legacy six-column header is migrated in place: the header is
    replaced with the provenance header and every existing record gains the
    ``unknown`` provenance token, so original field values are preserved
    byte-for-byte and nothing is deleted, reclassified as live, or rewritten
    by inference. The migration builds the complete replacement content
    before writing it through a same-directory temporary file and an atomic
    rename, so an interrupted migration leaves either the untouched original
    or the complete migrated file.

    Args:
        path: History CSV location.

    Raises:
        TrackingError: The file uses an unexpected schema or contains a
            malformed record.
        TrackingStorageError: The file could not be inspected or replaced
            safely.
    """
    try:
        populated = path.exists() and path.stat().st_size > 0
    except OSError:
        raise TrackingStorageError(
            "The application-preparation history could not be inspected; "
            "check directory permissions."
        ) from TrackingError("Sanitized history inspection failure.")
    if not populated:
        return
    try:
        with path.open("r", encoding="utf-8", newline="") as handle:
            rows = list(csv.reader(handle))
    except UnicodeError:
        raise TrackingStorageError(
            "The application-preparation history is not valid UTF-8 text."
        ) from TrackingError("Sanitized history decoding failure.")
    except csv.Error:
        raise TrackingStorageError(
            "The application-preparation history could not be parsed."
        ) from TrackingError("Sanitized history parsing failure.")
    except OSError:
        raise TrackingStorageError(
            "The application-preparation history could not be read; "
            "check directory permissions."
        ) from TrackingError("Sanitized history read failure.")
    if not rows:
        return
    header = rows[0]
    if header == list(HISTORY_COLUMNS_V2):
        return
    if header != list(HISTORY_COLUMNS):
        raise TrackingError(
            "The application-preparation history does not use the expected schema."
        )
    migrated = [_HISTORY_HEADER_V2]
    for row in rows[1:]:
        if not row:
            continue
        if len(row) != len(HISTORY_COLUMNS):
            raise TrackingError(
                "The application-preparation history contains a malformed record."
            )
        migrated.append(_csv_line(tuple(row) + (EXECUTION_MODE_UNKNOWN,)))
    temporary = path.with_name(path.name + ".migrate-" + uuid.uuid4().hex[:8])
    try:
        with temporary.open("wb") as handle:
            handle.write("".join(migrated).encode("utf-8"))
        os.replace(temporary, path)
    except OSError:
        raise TrackingStorageError(
            "The application-preparation history could not be updated safely; "
            "check directory permissions."
        ) from TrackingError("Sanitized history migration failure.")
    finally:
        if temporary.exists():
            try:
                temporary.unlink()
            except OSError:
                pass


def _append_history_record(path: Path, line: str) -> None:
    """Append one history record without replacing earlier records.

    The header is written only when the file is created or still empty. Each
    record is written with a single call so a partial record is not produced by
    an ordinary write failure. This is not a multi-process transaction. An
    existing legacy six-column file is migrated to the provenance schema first.

    Args:
        path: History CSV location.
        line: Rendered CSV record.

    Raises:
        TrackingError: The file uses an unexpected schema or contains a
            malformed record.
        TrackingStorageError: The history file could not be inspected or
            updated safely.
    """
    _ensure_provenance_schema(path)
    try:
        exists = path.exists()
        empty = exists and path.stat().st_size == 0
    except OSError:
        raise TrackingStorageError(
            "The application-preparation history could not be inspected; "
            "check directory permissions."
        ) from TrackingError("Sanitized history inspection failure.")
    payload = (_HISTORY_HEADER_V2 + line) if (not exists or empty) else line
    try:
        with path.open("xb") as handle:
            handle.write(payload.encode("utf-8"))
            return
    except FileExistsError:
        pass
    except OSError:
        raise TrackingStorageError(
            "The application-preparation history could not be created; "
            "check directory permissions."
        ) from TrackingError("Sanitized history creation failure.")
    try:
        # Re-check the size after the exclusive create lost a race, so the
        # header is never written twice into one history file.
        empty = path.stat().st_size == 0
    except OSError:
        raise TrackingStorageError(
            "The application-preparation history could not be inspected; "
            "check directory permissions."
        ) from TrackingError("Sanitized history inspection failure.")
    payload = (_HISTORY_HEADER_V2 + line) if empty else line
    try:
        with path.open("ab") as handle:
            handle.write(payload.encode("utf-8"))
    except OSError:
        raise TrackingStorageError(
            "The application-preparation history could not be updated; "
            "check directory permissions."
        ) from TrackingError("Sanitized history write failure.")


def save_cover_letter_file(
    cover_letter: str,
    job_title: str = "",
    *,
    data_dir: Path | str | None = None,
) -> CoverLetterArtifact:
    """Persist one cover-letter draft as a unique UTF-8 text artifact.

    The file name is built from fixed fragments only: a prefix, a UTC
    timestamp, and a random token. Caller text, job titles, and model output
    never become path components, so a traversal attempt cannot escape the
    artifact directory. An existing artifact is never overwritten.

    Args:
        cover_letter: Generated cover-letter text, stored verbatim.
        job_title: Optional job title, retained as metadata only.
        data_dir: Optional directory for generated artifacts. Defaults to the
            course layout under job_hunt_assistant/data.

    Returns:
        Metadata for the stored artifact, including its location and a
        content accessor for later download support.

    Raises:
        TrackingInputError: A supplied value is not text, is blank, or holds
            control characters. Values are never echoed.
        TrackingPathError: The artifact would leave the artifact directory.
        TrackingStorageError: The artifact could not be stored safely.
    """
    text = _text(cover_letter, "cover_letter")
    if not isinstance(job_title, str):
        raise TrackingInputError("Provide a non-blank string for job_title.")
    title = job_title if job_title.strip() else ""
    if title:
        title = _text(title, "job_title")

    directory = _artifact_directory(_data_root(data_dir))
    try:
        directory.mkdir(parents=True, exist_ok=True)
    except OSError:
        raise TrackingStorageError(
            "The cover-letter directory could not be created; check permissions."
        ) from TrackingError("Sanitized cover-letter directory failure.")

    created = _utcnow()
    filename = _artifact_filename(created)
    path = directory / filename
    try:
        if path.parent.resolve() != directory.resolve():
            raise TrackingPathError(
                "Refuse to store an artifact outside the artifact directory."
            )
    except OSError:
        raise TrackingStorageError(
            "The cover-letter artifact location could not be verified."
        ) from TrackingError("Sanitized artifact path verification failure.")

    try:
        with path.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
    except FileExistsError:
        raise TrackingStorageError(
            "A cover-letter artifact with that name already exists; retry."
        ) from TrackingError("Sanitized cover-letter artifact collision.")
    except OSError:
        raise TrackingStorageError(
            "The cover-letter artifact could not be written; check permissions."
        ) from TrackingError("Sanitized cover-letter write failure.")

    return CoverLetterArtifact(
        path=path,
        filename=filename,
        created_at=created.isoformat(timespec="seconds"),
        job_title=title,
    )


def log_application(
    job_title: str,
    agency: str,
    resume_summary: str,
    *,
    cover_letter_artifact: str = "",
    execution_mode: str,
    data_dir: Path | str | None = None,
) -> ApplicationRecord:
    """Append one application-preparation record to the history CSV.

    The record documents generated materials awaiting human review. It never
    states that an application was submitted, sent, or approved. New records
    always carry explicit execution-mode provenance supplied by the caller
    from the actual workflow execution context; it is never inferred from
    job titles or display state.

    Args:
        job_title: Job title the materials were prepared for.
        agency: Hiring organization the materials were prepared for.
        resume_summary: Generated resume summary retained for later review.
        cover_letter_artifact: Optional plain file name of a stored
            cover-letter artifact. It is stored as data, never as a path.
        execution_mode: Provenance of the generated materials; exactly
            ``deterministic`` or ``live``. Records without provenance can
            only exist as legacy data and are classified ``unknown`` on read.
        data_dir: Optional directory for generated artifacts. Defaults to the
            course layout under job_hunt_assistant/data.

    Returns:
        The stored preparation record.

    Raises:
        TrackingInputError: A required value is not text, is blank, or holds
            control characters, or the provenance token is not one of the two
            supported execution modes. Values are never echoed.
        TrackingStorageError: The history file could not be updated safely.
    """
    if execution_mode not in _EXECUTION_MODE_TOKENS:
        raise TrackingInputError(
            "Provide execution-mode provenance: deterministic or live."
        )
    title = _text(job_title, "job_title")
    organization = _text(agency, "agency")
    summary = _text(resume_summary, "resume_summary")
    artifact = _artifact_reference(cover_letter_artifact)

    created = _utcnow()
    record = ApplicationRecord(
        prepared_at=created.isoformat(timespec="seconds"),
        job_title=title,
        agency=organization,
        resume_summary=summary,
        cover_letter_artifact=artifact,
        status=PREPARATION_STATUS,
        execution_mode=execution_mode,
    )

    root = _data_root(data_dir)
    try:
        root.mkdir(parents=True, exist_ok=True)
    except OSError:
        raise TrackingStorageError(
            "The application-preparation directory could not be created; "
            "check permissions."
        ) from TrackingError("Sanitized history directory failure.")
    _append_history_record(root / HISTORY_FILENAME, _record_line(record))
    return record


def _artifact_reference(value: str) -> str:
    """Validate an optional artifact file-name reference.

    Args:
        value: Optional plain file name of a stored artifact.

    Returns:
        The reference unchanged, or an empty string when none was supplied.

    Raises:
        TrackingInputError: The value is not text or looks like a path.
    """
    if not isinstance(value, str):
        raise TrackingInputError(
            "Provide a plain cover-letter artifact filename, not a path."
        )
    if not value.strip():
        return ""
    if "/" in value or "\\" in value or value in (".", ".."):
        raise TrackingInputError(
            "Provide a plain cover-letter artifact filename, not a path."
        )
    return value


def read_application_history(
    *, data_dir: Path | str | None = None
) -> list[ApplicationRecord]:
    """Return the retained application-preparation records in file order.

    Both supported schemas are accepted: the provenance schema carries the
    ``execution_mode`` column, and the legacy six-column schema does not.
    Legacy rows, rows inside a migrated file, and rows whose provenance token
    is not one of the two supported execution modes are classified ``unknown``
    and are never silently labeled as live.

    Args:
        data_dir: Optional directory for generated artifacts. Defaults to the
            course layout under job_hunt_assistant/data.

    Returns:
        Every stored preparation record, oldest first. An absent history file
        yields an empty list.

    Raises:
        TrackingStorageError: The history file could not be read safely.
        TrackingError: The history file does not use an expected schema or
            contains a malformed record.
    """
    path = _data_root(data_dir) / HISTORY_FILENAME
    if not path.exists():
        return []
    try:
        with path.open("r", encoding="utf-8", newline="") as handle:
            rows = list(csv.reader(handle))
    except UnicodeError:
        raise TrackingStorageError(
            "The application-preparation history is not valid UTF-8 text."
        ) from TrackingError("Sanitized history decoding failure.")
    except csv.Error:
        raise TrackingStorageError(
            "The application-preparation history could not be parsed."
        ) from TrackingError("Sanitized history parsing failure.")
    except OSError:
        raise TrackingStorageError(
            "The application-preparation history could not be read; "
            "check directory permissions."
        ) from TrackingError("Sanitized history read failure.")
    if not rows:
        return []
    header = rows[0]
    if header == list(HISTORY_COLUMNS_V2):
        width = len(HISTORY_COLUMNS_V2)
    elif header == list(HISTORY_COLUMNS):
        width = len(HISTORY_COLUMNS)
    else:
        raise TrackingError(
            "The application-preparation history does not use the expected schema."
        )
    records = []
    for row in rows[1:]:
        if not row:
            continue
        if len(row) != width:
            raise TrackingError(
                "The application-preparation history contains a malformed record."
            )
        provenance = row[width - 1] if width == len(HISTORY_COLUMNS_V2) else ""
        if provenance not in _EXECUTION_MODE_TOKENS:
            provenance = EXECUTION_MODE_UNKNOWN
        records.append(
            ApplicationRecord(
                *row[: len(HISTORY_COLUMNS)], execution_mode=provenance
            )
        )
    return records
