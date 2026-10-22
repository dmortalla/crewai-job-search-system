"""Load environment configuration and validate it at live-service boundaries.

No credentials are required to load configuration for deterministic demo use.
Call the appropriate validation method immediately before using a live service.
Environment values are data; this module never evaluates them as instructions.
"""

import os
from collections.abc import Mapping
from dataclasses import dataclass, field


class ConfigurationError(ValueError):
    """Indicate missing or unusable configuration without revealing its value."""


def _required(value: str | None, name: str) -> None:
    if value is None or not value.strip():
        raise ConfigurationError(f"Set {name} to a non-blank environment value.")
    if any(ord(character) < 32 or ord(character) == 127 for character in value):
        raise ConfigurationError(f"Remove control characters from {name}.")


@dataclass(frozen=True)
class Configuration:
    """Hold an immutable snapshot of credentials, excluded from representation.

    Attributes:
        gemini_api_key: Gemini API credential from GEMINI_API_KEY.
        usajobs_api_key: USAJobs API credential from USAJOBS_API_KEY.
        usajobs_user_agent: Identifying metadata from USAJOBS_USER_AGENT.
        gemini_auth_mode: Explicit api_key (default) or adc authentication mode.
        google_cloud_project: Explicit Vertex project from GOOGLE_CLOUD_PROJECT.
        google_cloud_location: Explicit Vertex location from GOOGLE_CLOUD_LOCATION.
    """

    gemini_api_key: str | None = field(default=None, repr=False)
    usajobs_api_key: str | None = field(default=None, repr=False)
    usajobs_user_agent: str | None = field(default=None, repr=False)
    gemini_auth_mode: str = field(default="api_key", repr=False)
    google_cloud_project: str | None = field(default=None, repr=False)
    google_cloud_location: str | None = field(default=None, repr=False)

    def validate_gemini(self) -> None:
        """Validate the explicitly selected Gemini authentication configuration.

        Raises:
            ConfigurationError: Auth mode is invalid or required values are
                missing, blank, or contain control characters. ADC mode checks
                project/location only; credential discovery belongs to the SDK.
        """
        if self.gemini_auth_mode not in ("api_key", "adc"):
            raise ConfigurationError("Set GEMINI_AUTH_MODE to api_key or adc.")
        if self.gemini_auth_mode == "api_key":
            _required(self.gemini_api_key, "GEMINI_API_KEY")
        else:
            _required(self.google_cloud_project, "GOOGLE_CLOUD_PROJECT")
            _required(self.google_cloud_location, "GOOGLE_CLOUD_LOCATION")

    def validate_usajobs(self) -> None:
        """Require credentials and identifying metadata before a live request.

        Raises:
            ConfigurationError: A required value is missing, blank, or contains
                control characters unsafe for HTTP request headers.
        """
        _required(self.usajobs_api_key, "USAJOBS_API_KEY")
        _required(self.usajobs_user_agent, "USAJOBS_USER_AGENT")


def load_config(environ: Mapping[str, str] | None = None) -> Configuration:
    """Snapshot configuration without requiring live credentials.

    Args:
        environ: Optional environment mapping for isolated callers and tests.
            Defaults to the process environment. An empty mapping stays empty.

    Returns:
        Configuration with values preserved exactly as supplied. No files are
        loaded or written, and no credential values are logged.
    """
    source = os.environ if environ is None else environ
    return Configuration(
        gemini_api_key=source.get("GEMINI_API_KEY"),
        usajobs_api_key=source.get("USAJOBS_API_KEY"),
        usajobs_user_agent=source.get("USAJOBS_USER_AGENT"),
        gemini_auth_mode=source.get("GEMINI_AUTH_MODE", "api_key"),
        google_cloud_project=source.get("GOOGLE_CLOUD_PROJECT"),
        google_cloud_location=source.get("GOOGLE_CLOUD_LOCATION"),
    )
