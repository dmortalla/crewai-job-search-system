"""Deterministic offline tests for the local Windows credential boundary.

Every test installs a fake credential interface, so the real Windows
Credential Manager and the developer's real key are never read, and no test
reaches a live provider.
"""

import traceback
from typing import Any

import pytest

from job_hunt_assistant.utils import windows_credentials

APPROVED_TARGET = "crewai-job-search-system/usajobs-api-key"
OTHER_TARGET = "other-app/other-key"
SYNTHETIC_KEY = "synthetic-credential-fixture-not-a-real-key"
USER_AGENT_PLACEHOLDER = "synthetic-reviewer-agent"


class _SyntheticWindowsError(BaseException):
    """Mimic the Windows interface error with its numeric winerror."""

    def __init__(self, winerror: int | None, message: str = "interface error"):
        """Store the error number and a synthetic value-free message.

        Args:
            winerror: Windows error number to report, or None.
            message: Value-free diagnostic, never secret material.
        """
        super().__init__(message)
        self.winerror = winerror


class _FakeInterface:
    """Act as the Windows credential interface with test-owned data only."""

    def __init__(self) -> None:
        """Start with an empty call record and no stored record."""
        self.calls: list[dict[str, Any]] = []
        self.record: dict[str, Any] = {}
        self.error: BaseException | None = None

    def read(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        """Record the read and return the configured record.

        Args:
            *args: Forwarded positional arguments.
            **kwargs: Forwarded keyword arguments.

        Raises:
            BaseException: When a test configured a synthetic failure.
        """
        self.calls.append(dict(kwargs))
        if self.error is not None:
            raise self.error
        return self.record


@pytest.fixture
def boundary(monkeypatch: pytest.MonkeyPatch) -> _FakeInterface:
    """Install one fake credential interface for the duration of a test.

    Args:
        monkeypatch: Fixture used to replace the platform interface seam.

    Returns:
        The fake interface this test can configure.
    """
    fake = _FakeInterface()
    interface = windows_credentials._CredentialInterface(
        read=fake.read,
        credential_error=_SyntheticWindowsError,
        generic_type=11,
    )
    monkeypatch.setattr(windows_credentials, "_interface", lambda: interface)
    return fake


def test_approved_target_constant_is_preserved():
    """The exact Credential Manager target from the accepted architecture."""
    assert windows_credentials.CREDENTIAL_TARGET == APPROVED_TARGET


def test_success_reads_the_synthetic_key_from_the_target(boundary):
    """A correctly encoded record is returned without reading the real key."""
    boundary.record = {
        "CredentialBlob": SYNTHETIC_KEY.encode("utf-16-le"),
        "TargetName": APPROVED_TARGET,
        "UserName": "usajobs-api-key",
    }
    assert windows_credentials.read_generic_credential() == SYNTHETIC_KEY
    assert boundary.calls == [
        {"TargetName": APPROVED_TARGET, "Type": 11, "Flags": 0}
    ]


def test_utf8_encoded_blob_is_decoded(boundary):
    """A plain UTF-8 blob, for example from ANSI writers, still decodes."""
    boundary.record = {"CredentialBlob": SYNTHETIC_KEY.encode("utf-8")}
    assert windows_credentials.read_generic_credential() == SYNTHETIC_KEY


def test_trailing_nul_terminator_is_removed(boundary):
    """A single interface-added NUL terminator is not part of the key."""
    boundary.record = {
        "CredentialBlob": SYNTHETIC_KEY.encode("utf-16-le") + b"\x00\x00",
    }
    assert windows_credentials.read_generic_credential() == SYNTHETIC_KEY


def test_missing_target_is_actionable_and_naming_the_target_only(boundary):
    """A missing entry names the target and offers both repair options."""
    boundary.error = _SyntheticWindowsError(1168)
    with pytest.raises(windows_credentials.WindowsCredentialError) as caught:
        windows_credentials.read_generic_credential()
    message = str(caught.value)
    assert APPROVED_TARGET in message
    assert "set USAJOBS_API_KEY" in message.lower() or "USAJOBS_API_KEY" in message
    assert SYNTHETIC_KEY not in message


@pytest.mark.parametrize("winerror", [5, 1312])
def test_windows_access_failures_stay_content_safe(boundary, winerror):
    """Access and session failures stay actionable without secret content."""
    boundary.record = {"CredentialBlob": SYNTHETIC_KEY.encode("utf-8")}
    boundary.error = _SyntheticWindowsError(winerror)
    with pytest.raises(windows_credentials.WindowsCredentialError) as caught:
        windows_credentials.read_generic_credential()
    message = str(caught.value)
    assert APPROVED_TARGET in message
    assert SYNTHETIC_KEY not in message
    assert SYNTHETIC_KEY.encode("utf-8") not in message.encode("utf-8")


def test_unexpected_windows_error_is_sanitized(boundary):
    """An unexpected interface failure keeps the target while dropping the rest."""
    boundary.error = _SyntheticWindowsError(1768, "detail")
    with pytest.raises(windows_credentials.WindowsCredentialError) as caught:
        windows_credentials.read_generic_credential()
    message = str(caught.value)
    assert "1768" in message
    assert "detail" not in message
    assert SYNTHETIC_KEY not in message


def test_interface_absence_gives_portable_guidance(
    monkeypatch: pytest.MonkeyPatch,
):
    """Outside Windows the boundary points at the portable environment path."""
    monkeypatch.setattr(windows_credentials, "_interface", lambda: None)
    with pytest.raises(windows_credentials.WindowsCredentialError) as caught:
        windows_credentials.read_generic_credential()
    message = str(caught.value)
    assert "Windows Credential Manager is not available here" in message
    assert "USAJOBS_API_KEY" in message
    assert SYNTHETIC_KEY not in message


def test_failure_without_a_diagnostic_names_only_the_target(boundary):
    """A failure carrying no error number still names the target safely."""
    boundary.record = {"CredentialBlob": SYNTHETIC_KEY.encode("utf-8")}
    boundary.error = _SyntheticWindowsError(None, "value-free failure")
    with pytest.raises(windows_credentials.WindowsCredentialError) as caught:
        windows_credentials.read_generic_credential()
    message = str(caught.value)
    assert APPROVED_TARGET in message
    assert SYNTHETIC_KEY not in message
    assert "value-free failure" not in message


@pytest.mark.parametrize(
    "blob",
    [
        b"",
        None,
        b"\x00\x00",
        b"\x80\x81\x82\x83",
    ],
)
def test_unusable_blobs_fail_closed_without_secret_content(boundary, blob):
    """Empty, terminator-only, or non-textual blobs fail with no echo."""
    boundary.record = {"CredentialBlob": blob}
    with pytest.raises(windows_credentials.WindowsCredentialError) as caught:
        windows_credentials.read_generic_credential()
    rendered = "".join(traceback.format_exception(caught.value)).lower()
    assert "re-create" in rendered
    assert SYNTHETIC_KEY.lower() not in rendered


def test_unexpected_record_shape_is_rejected(boundary):
    """A non-dict interface record fails closed and stays content-free."""
    boundary.record = "not a dictionary"
    with pytest.raises(windows_credentials.WindowsCredentialError) as caught:
        windows_credentials.read_generic_credential()
    assert SYNTHETIC_KEY not in str(caught.value)


@pytest.mark.parametrize("value", [None, "", "   ", 7, ["target"]])
def test_invalid_target_input_is_rejected(value):
    """A blank or non textual target is refused before any interface use."""
    with pytest.raises(ValueError):
        windows_credentials.read_generic_credential(target=value)


def test_secret_material_never_reaches_a_failure_message(boundary):
    """No failure path can carry the stored secret material in its text."""
    material = (SYNTHETIC_KEY, SYNTHETIC_KEY.lower(), SYNTHETIC_KEY.upper())
    for blob in (b"", b"\x00\x00", b"\x80\x81\x82\x83"):
        boundary.record = {"CredentialBlob": blob}
        with pytest.raises(windows_credentials.WindowsCredentialError) as caught:
            windows_credentials.read_generic_credential()
        rendered = "".join(traceback.format_exception(caught.value))
        for fragment in material:
            assert fragment not in rendered
    # And the success path returns the key only as its own return value.
    boundary.record = {"CredentialBlob": SYNTHETIC_KEY.encode("utf-16-le")}
    assert windows_credentials.read_generic_credential() == SYNTHETIC_KEY


def test_boundary_import_is_side_effect_free():
    """The module imports with no Windows interface, network, or provider use."""
    assert windows_credentials.CREDENTIAL_TARGET == APPROVED_TARGET
    for forbidden in ("requests", "httpx", "socket", "urllib", "subprocess"):
        assert not hasattr(windows_credentials, forbidden)


def test_platform_interface_isolated_and_faked(boundary):
    """The interface seam is the only platform-specific surface in the module."""
    assert callable(boundary.read)
    assert boundary.calls == []
    # The adapter never imports network or process-launch machinery.
    for forbidden in ("requests", "httpx", "socket", "subprocess", "urllib"):
        assert not hasattr(windows_credentials, forbidden)


def test_real_interface_uses_the_production_generic_type_constant():
    """The production interface reports the real Generic credential type.

    Only the interface record is inspected: no credential is read, written, or
    enumerated, so the real stored secret is never touched.
    """
    import win32cred

    interface = windows_credentials._interface()
    if interface is None:
        pytest.skip("The Windows credential interface is unavailable here.")
    assert interface.generic_type == win32cred.CRED_TYPE_GENERIC == 1
    import pywintypes

    assert interface.credential_error is pywintypes.error
    assert callable(interface.read)


def test_str_blob_receives_the_same_validation_as_a_bytes_blob(boundary):
    """A text blob is validated exactly like a raw bytes blob."""
    for unusable in ("", "\x00", "key\nwith-newline", "key\ttabbed", 7):
        boundary.record = {"CredentialBlob": unusable}
        with pytest.raises(windows_credentials.WindowsCredentialError) as caught:
            windows_credentials.read_generic_credential()
        rendered = "".join(traceback.format_exception(caught.value)).lower()
        assert "re-create" in rendered
        assert SYNTHETIC_KEY.lower() not in rendered


def test_whitespace_only_blob_is_returned_and_rejected_by_the_contract(boundary):
    """The adapter returns text; the accepted contract rejects unusable text.

    Whitespace is not a control character, so the boundary returns it and
    ``Configuration.validate_usajobs()`` remains authoritative.
    """
    from job_hunt_assistant.utils.config import (
        Configuration,
        ConfigurationError,
    )

    boundary.record = {"CredentialBlob": "   "}
    returned = windows_credentials.read_generic_credential()
    assert returned == "   "
    assert windows_credentials._validated_secret(returned) == "   "
    with pytest.raises(windows_credentials.WindowsCredentialError):
        windows_credentials._validated_secret(returned + "\x00\x00")
    with pytest.raises(windows_credentials.WindowsCredentialError):
        windows_credentials._validated_secret("\x00")
    with pytest.raises(ConfigurationError):
        Configuration(
            usajobs_api_key=returned, usajobs_user_agent=USER_AGENT_PLACEHOLDER
        ).validate_usajobs()


def test_str_blob_success_still_strips_the_terminator(boundary):
    """A usable text blob is returned with its terminator removed."""
    boundary.record = {"CredentialBlob": SYNTHETIC_KEY + "\x00"}
    assert windows_credentials.read_generic_credential() == SYNTHETIC_KEY


def test_unexpected_interface_exception_is_sanitized(boundary):
    """A non-Windows interface failure cannot leak its original message."""
    secret_shaped = f"interface blew up while holding {SYNTHETIC_KEY}"

    def broken_read(*args: Any, **kwargs: Any) -> dict[str, Any]:
        raise TypeError(secret_shaped)

    interface = windows_credentials._CredentialInterface(
        read=broken_read,
        credential_error=_SyntheticWindowsError,
        generic_type=11,
    )
    boundary_module = windows_credentials
    boundary_module._interface = lambda: interface  # type: ignore[assignment]
    try:
        with pytest.raises(windows_credentials.WindowsCredentialError) as caught:
            windows_credentials.read_generic_credential()
    finally:
        del boundary_module._interface
    message = str(caught.value)
    assert APPROVED_TARGET in message
    assert secret_shaped not in message
    assert SYNTHETIC_KEY not in message
    assert "TypeError" not in message


def test_keyboard_interrupt_is_not_swallowed(boundary):
    """An operator interruption still propagates out of the boundary."""
    boundary.error = KeyboardInterrupt()
    with pytest.raises(KeyboardInterrupt):
        windows_credentials.read_generic_credential()
