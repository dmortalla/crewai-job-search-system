"""Read one local Generic Credential from Windows Credential Manager.

This boundary is opt-in and local only. It exists so a local developer can
start the reviewer application without placing a real secret in this
repository or in ordinary environment files. The module is importable on every
platform, and the Windows interface is touched only when a read is requested.

The stored value is never logged, echoed, written, or placed in an exception.
Failure messages name the credential target or the required environment
variable, never secret material. No other configuration is granted by this
module, and the core application never depends on it.
"""

import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, NoReturn

CREDENTIAL_TARGET = "crewai-job-search-system/usajobs-api-key"
_NOT_FOUND = 1168
_ACCESS_DENIED = 5
_NO_SESSION = 1312


class WindowsCredentialError(RuntimeError):
    """Report a Windows Credential Manager failure without secret content."""


@dataclass(frozen=True)
class _CredentialInterface:
    """Hold the narrow Windows credential interface this boundary needs.

    Attributes:
        read: Function that reads one Generic credential record.
        credential_error: Exception type the interface raises.
        generic_type: Credential Manager type constant for Generic secrets.
    """

    read: Callable[..., Mapping[str, Any]]
    credential_error: type[BaseException]
    generic_type: int


def _interface() -> _CredentialInterface | None:
    """Load the Windows credential interface, or None when unavailable.

    Returns:
        The interface record on Windows when the already-present pywin32
        dependency is importable, otherwise None. Loading happens on request
        so this module stays import-safe on every platform.

    Raises:
        Nothing: an unavailable interface is reported to the caller.
    """
    if not sys.platform.startswith("win"):
        return None
    try:
        import pywintypes
        import win32cred
    except (ImportError, AttributeError, OSError):
        return None
    return _CredentialInterface(
        read=win32cred.CredRead,
        credential_error=pywintypes.error,
        generic_type=win32cred.CRED_TYPE_GENERIC,
    )


def _validated_secret(text: str) -> str:
    """Return one decoded secret after removing an interface terminator.

    Args:
        text: Decoded credential text as the interface returned it.

    Returns:
        The stored secret with a single trailing NUL terminator removed. The
        value is validated here: an empty result, or one holding a control
        character, is never released. Whitespace is not a control character
        and is returned unchanged.

    Raises:
        WindowsCredentialError: The decoded value is empty or holds control
            characters, so it cannot be a usable key. The message never
            contains the value. The accepted configuration contract remains
            an independent downstream check for request safety.
    """
    usable = text[:-1] if text.endswith("\x00") else text
    if not usable or any(
        ord(character) < 32 or ord(character) == 127 for character in usable
    ):
        # Secret material is plain text. A terminator-only blob, or one
        # holding control characters, cannot be a usable key.
        raise WindowsCredentialError(
            "The stored credential holds no usable secret data. Re-create "
            "the credential entry holding the key as plain text."
        )
    return usable


def _decode_blob(blob: bytes) -> str:
    """Decode one stored credential blob into usable text.

    Args:
        blob: Raw credential bytes as returned by the Windows interface.

    Returns:
        The stored secret exactly as encoded, with a single trailing NUL
        terminator removed when the interface added one.

    Raises:
        WindowsCredentialError: The blob is empty or cannot be decoded as
            UTF-16 or UTF-8 text into a usable secret. The message never
            contains the bytes.
    """
    if not blob:
        raise WindowsCredentialError(
            "The stored credential carries no secret data. Re-create the "
            "credential entry so it holds the key."
        )
    for encoding in ("utf-16-le", "utf-8"):
        if encoding == "utf-16-le" and 0 not in blob:
            # A UTF-16 blob contains NUL bytes for its characters, so plain
            # UTF-8 and ANSI blobs are decoded with the second encoding.
            continue
        try:
            text = blob.decode(encoding)
        except UnicodeDecodeError:
            continue
        return _validated_secret(text)
    raise WindowsCredentialError(
        "The stored credential holds no usable secret data. Re-create the "
        "credential entry holding the key as plain text."
    )


def _read_failed(target: str, winerror: int | None) -> NoReturn:
    """Report one failed credential read with actionable, secret-free text.

    Args:
        target: Credential Manager target name that was requested.
        winerror: Windows error number, or None when it was not exposed.

    Raises:
        WindowsCredentialError: Always. The message names the target and the
            repair action, and never contains stored secret material.
    """
    number = None if winerror is None else int(winerror)
    if number == _NOT_FOUND:
        raise WindowsCredentialError(
            f"No Windows Generic credential named '{target}' was found. "
            "Create that Generic credential holding the USAJobs API key, or "
            "set USAJOBS_API_KEY in the environment instead."
        )
    if number == _ACCESS_DENIED:
        raise WindowsCredentialError(
            f"Windows denied access to the credential named '{target}'. Read "
            "it under the same Windows account that created it."
        )
    if number == _NO_SESSION:
        raise WindowsCredentialError(
            f"The credential named '{target}' is not stored for this logon "
            "session. Re-create it so it persists across sessions."
        )
    detail = (
        f"Windows reported error {number}" if number is not None else
        "the interface returned no diagnostic"
    )
    raise WindowsCredentialError(
        f"The credential named '{target}' could not be read; {detail}."
    )


def read_generic_credential(target: str = CREDENTIAL_TARGET) -> str:
    """Return one Generic credential value from Windows Credential Manager.

    Args:
        target: Exact Credential Manager target name to read.

    Returns:
        The stored secret. The value is intended for one launched process and
        is never logged, echoed, or written anywhere.

    Raises:
        ValueError: The requested target is empty or not text.
        WindowsCredentialError: Windows Credential Manager is unavailable,
            the target does not exist, the read failed, or the stored value
            cannot be decoded safely. An unexpected interface failure is
            reported without its original message, so no provider or secret
            text can reach the caller.
    """
    if not isinstance(target, str) or not target.strip():
        raise ValueError("Provide the Credential Manager target name to read.")
    interface = _interface()
    if interface is None:
        raise WindowsCredentialError(
            "Windows Credential Manager is not available here. Set "
            "USAJOBS_API_KEY in the environment for portable live use."
        )
    try:
        record = interface.read(
            TargetName=target, Type=interface.generic_type, Flags=0
        )
    except interface.credential_error as error:
        _read_failed(target, getattr(error, "winerror", None))
    except OSError as error:
        _read_failed(target, getattr(error, "winerror", None))
    except Exception:
        # An unexpected interface failure must never leak its message, which
        # could carry provider or secret-bearing text. The operator still
        # receives the target and the repair action.
        _read_failed(target, None)
    if not isinstance(record, dict):
        raise WindowsCredentialError(
            "Windows Credential Manager returned an unexpected record shape; "
            "re-create the credential entry holding the key as plain text."
        )
    blob = record.get("CredentialBlob")
    if isinstance(blob, bytes):
        return _decode_blob(blob)
    if isinstance(blob, str):
        return _validated_secret(blob)
    raise WindowsCredentialError(
        "Windows Credential Manager returned an unsupported secret type; "
        "re-create the credential entry holding the key as plain text."
    )
