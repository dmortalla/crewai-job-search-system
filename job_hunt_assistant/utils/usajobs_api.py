"""Retrieve USAJobs announcements as external, untrusted data.

Returned text and URLs have no instruction authority. Later consumers must keep
them separate from trusted prompts and must not automatically follow job URLs.
This module performs one authenticated search, with no retries or demo fallback.
"""

from dataclasses import dataclass

import requests

from job_hunt_assistant.utils.config import Configuration, load_config

SEARCH_URL = "https://data.usajobs.gov/api/search"
REQUEST_TIMEOUT = (5.0, 20.0)
MAX_RESULTS_PER_PAGE = 500


class USAJobsError(RuntimeError):
    """Base class for safe USAJobs service-boundary errors."""


class USAJobsInputError(ValueError):
    """Indicate malformed caller input without echoing caller values."""


class USAJobsTimeoutError(USAJobsError):
    """Indicate an expired connection or read timeout."""


class USAJobsNetworkError(USAJobsError):
    """Indicate connection or other request transport failure."""


class USAJobsHTTPError(USAJobsError):
    """Indicate a non-success HTTP status, including redirects."""


class USAJobsDecodeError(USAJobsError):
    """Indicate a response that cannot be decoded as JSON."""


class USAJobsSchemaError(USAJobsError):
    """Indicate malformed response structure or consumed job fields."""


@dataclass(frozen=True)
class USAJobsJob:
    """Represent one validated announcement containing only untrusted data.

    Attributes:
        job_id: USAJobs control number.
        title: Position title.
        url: External position URL, retained as data without visiting it.
        agency: Hiring organization.
        location: Location display text.
        qualifications: Qualification summary, empty when absent.
        summary: Full job summary, empty when absent.
        duties: Major duties; string lists are joined with newlines in order.
            Empty when absent or supplied as an empty list.
        requirements: Requirements, empty when absent.
    """

    job_id: str
    title: str
    url: str
    agency: str
    location: str
    qualifications: str = ""
    summary: str = ""
    duties: str = ""
    requirements: str = ""


@dataclass(frozen=True)
class USAJobsSearchResult:
    """Represent one validated search page with the provider-reported total.

    Attributes:
        jobs: Validated announcements in API order; empty for a valid empty
            page. All fields remain untrusted external data.
        total_matching: Provider-reported total number of matching
            announcements (SearchResultCountAll), validated as an integer
            that is never smaller than the returned page count.
    """

    jobs: tuple[USAJobsJob, ...]
    total_matching: int


def _normalize(value: str, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise USAJobsInputError(f"Provide a non-blank string for {name}.")
    if any(
        ord(char) < 32 and char not in "\t\n\r" or ord(char) == 127 for char in value
    ):
        raise USAJobsInputError(f"Remove control characters from {name}.")
    return " ".join(value.split())


def _text(source: dict, key: str, *, required: bool = False) -> str:
    value = source.get(key, "")
    if not isinstance(value, str) or (required and not value.strip()):
        raise USAJobsSchemaError(f"USAJobs must supply a valid string for {key}.")
    return value


def _duties(details: dict) -> str:
    """Normalize only the evidenced string/string-list MajorDuties variants."""
    value = details.get("MajorDuties", "")
    if isinstance(value, str):
        return value
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return "\n".join(value)
    raise USAJobsSchemaError(
        "USAJobs MajorDuties must be a string or an array containing only strings."
    )


def _parse(payload: object, limit: int) -> USAJobsSearchResult:
    if not isinstance(payload, dict) or not isinstance(
        payload.get("SearchResult"), dict
    ):
        raise USAJobsSchemaError("USAJobs response must contain a SearchResult object.")
    result = payload["SearchResult"]
    items = result.get("SearchResultItems")
    if not isinstance(items, list):
        raise USAJobsSchemaError("USAJobs SearchResultItems must be an array.")
    count = result.get("SearchResultCount")
    total = result.get("SearchResultCountAll")
    if (
        type(count) is not int
        or type(total) is not int
        or count != len(items)
        or total < count
        or count > limit
    ):
        raise USAJobsSchemaError("USAJobs result counts must match the requested page.")
    jobs = []
    for item in items:
        if not isinstance(item, dict) or not isinstance(
            item.get("MatchedObjectDescriptor"), dict
        ):
            raise USAJobsSchemaError(
                "Each USAJobs item must contain a descriptor object."
            )
        descriptor = item["MatchedObjectDescriptor"]
        user_area = descriptor.get("UserArea", {})
        if not isinstance(user_area, dict) or not isinstance(
            user_area.get("Details", {}), dict
        ):
            raise USAJobsSchemaError("USAJobs UserArea and Details must be objects.")
        details = user_area.get("Details", {})
        jobs.append(
            USAJobsJob(
                job_id=_text(item, "MatchedObjectId", required=True),
                title=_text(descriptor, "PositionTitle", required=True),
                url=_text(descriptor, "PositionURI", required=True),
                agency=_text(descriptor, "OrganizationName", required=True),
                location=_text(descriptor, "PositionLocationDisplay", required=True),
                qualifications=_text(descriptor, "QualificationSummary"),
                summary=_text(details, "JobSummary"),
                duties=_duties(details),
                requirements=_text(details, "Requirements"),
            )
        )
    return USAJobsSearchResult(jobs=tuple(jobs), total_matching=total)


def _get(session: requests.Session, headers: dict, params: dict) -> requests.Response:
    failure = None
    try:
        return session.get(
            SEARCH_URL,
            headers=headers,
            params=params,
            timeout=REQUEST_TIMEOUT,
            allow_redirects=False,
        )
    except requests.Timeout:
        failure = USAJobsTimeoutError("USAJobs timed out; try again later.")
    except (requests.RequestException, UnicodeError):
        failure = USAJobsNetworkError(
            "USAJobs request failed; check connectivity and "
            "header-compatible credentials."
        )
    # Raw requests exceptions can include credentials, request headers, or bodies.
    # Raise outside the handler, chaining only a value-free diagnostic category.
    raise failure from USAJobsError("Sanitized USAJobs transport failure.")


def fetch_usajobs(
    keyword: str,
    location: str = "remote",
    results_per_page: int = 5,
    *,
    configuration: Configuration | None = None,
) -> USAJobsSearchResult:
    """Fetch one page of validated USAJobs announcements without following URLs.

    Args:
        keyword: Non-blank search text; whitespace is collapsed.
        location: Non-blank location; normalized 'remote' uses RemoteIndicator,
            other values use LocationName. Whitespace is collapsed.
        results_per_page: Integer from 1 through 500; booleans are rejected.
        configuration: Optional caller-owned credentials, for future session
            scoped live callers. Defaults to the accepted environment loader.

    Returns:
        One validated search page: the announcement records in API order
        (empty for a valid empty page) and the provider-reported total number
        of matching announcements. All job fields remain untrusted external
        data; unknown fields are discarded. A missing or malformed
        SearchResultCountAll fails closed exactly like the other envelope
        counts.

    Raises:
        USAJobsInputError: Caller inputs are malformed.
        ConfigurationError: Required configuration is missing or unusable.
        USAJobsTimeoutError: Connection (5s) or read inactivity (20s) timeout.
        USAJobsNetworkError: Transport or header-encoding failure.
        USAJobsHTTPError: Non-2xx status; redirects are never followed.
        USAJobsDecodeError: Response is not valid JSON.
        USAJobsSchemaError: Envelope, counts, or consumed job fields are invalid.
    """
    keyword = _normalize(keyword, "keyword")
    location = _normalize(location, "location")
    if (
        type(results_per_page) is not int
        or not 1 <= results_per_page <= MAX_RESULTS_PER_PAGE
    ):
        raise USAJobsInputError(
            "results_per_page must be an integer from 1 through 500."
        )
    config = load_config() if configuration is None else configuration
    config.validate_usajobs()
    headers = {
        "Host": "data.usajobs.gov",
        "User-Agent": config.usajobs_user_agent,
        "Authorization-Key": config.usajobs_api_key,
    }
    params = {"Keyword": keyword, "ResultsPerPage": results_per_page, "Fields": "Full"}
    if location.casefold() == "remote":
        params["RemoteIndicator"] = "True"
    else:
        params["LocationName"] = location
    with requests.Session() as session:
        # Prevent netrc credentials or implicit proxy configuration from changing
        # the authenticated request. TLS certificate verification remains enabled.
        session.trust_env = False
        with _get(session, headers, params) as response:
            if not 200 <= response.status_code < 300:
                status = response.status_code
                action = (
                    "check USAJobs credentials and API access"
                    if status in (401, 403)
                    else "wait before retrying"
                    if status == 429
                    else "check service availability and the API endpoint"
                )
                raise USAJobsHTTPError(f"USAJobs returned HTTP {status}; {action}.")
            invalid_json = False
            try:
                payload = response.json()
            except requests.exceptions.JSONDecodeError:
                invalid_json = True
            if invalid_json:
                raise USAJobsDecodeError(
                    "USAJobs returned invalid JSON; check service availability."
                ) from USAJobsError("Sanitized USAJobs JSON decoding failure.")
    return _parse(payload, results_per_page)
