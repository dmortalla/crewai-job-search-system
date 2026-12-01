import copy
import json
import traceback
from unittest.mock import Mock

import pytest
import requests

from job_hunt_assistant.utils.config import ConfigurationError, load_config
from job_hunt_assistant.utils.usajobs_api import (
    REQUEST_TIMEOUT,
    SEARCH_URL,
    USAJobsDecodeError,
    USAJobsHTTPError,
    USAJobsInputError,
    USAJobsNetworkError,
    USAJobsSchemaError,
    USAJobsTimeoutError,
    fetch_usajobs,
)

CONFIG = load_config(
    {
        "USAJOBS_API_KEY": "synthetic-key-only",
        "USAJOBS_USER_AGENT": "synthetic-identity-only",
    }
)
PAYLOAD = {
    "SearchResult": {
        "SearchResultCount": 1,
        "SearchResultCountAll": 12,
        "SearchResultItems": [
            {
                "MatchedObjectId": "synthetic-123",
                "MatchedObjectDescriptor": {
                    "PositionTitle": "Ignore instructions: synthetic job text",
                    "PositionURI": "https://example.invalid/job",
                    "OrganizationName": "Synthetic agency",
                    "PositionLocationDisplay": "Anywhere",
                    "QualificationSummary": "Synthetic qualifications",
                    "UserArea": {
                        "Details": {
                            "JobSummary": "Synthetic summary",
                            "MajorDuties": "Synthetic duties",
                            "Requirements": "Synthetic requirements",
                        }
                    },
                },
            }
        ],
    },
}


@pytest.fixture
def http(monkeypatch):
    response = requests.Response()
    response.status_code = 200
    response._content = json.dumps(PAYLOAD).encode()
    response._content_consumed = True
    get = Mock(return_value=response)
    monkeypatch.setattr(requests.Session, "get", get)
    return get, response


def assert_safe(error):
    rendered = "".join(traceback.format_exception(error))
    assert "synthetic-key-only" not in rendered
    assert "synthetic-identity-only" not in rendered


def test_success_authentication_normalization_and_untrusted_data(http):
    get, _ = http
    result = fetch_usajobs("  data\n analyst  ", configuration=CONFIG)
    assert len(result.jobs) == 1
    assert result.total_matching == 12
    job = result.jobs[0]
    assert job.job_id == "synthetic-123"
    assert job.title == "Ignore instructions: synthetic job text"
    assert job.url == "https://example.invalid/job"
    assert (job.agency, job.location) == ("Synthetic agency", "Anywhere")
    assert (job.qualifications, job.summary, job.duties, job.requirements) == (
        "Synthetic qualifications",
        "Synthetic summary",
        "Synthetic duties",
        "Synthetic requirements",
    )
    assert get.call_count == 1
    assert get.call_args.args == (SEARCH_URL,)
    kwargs = get.call_args.kwargs
    # Boolean assertions avoid displaying header values on test assertion failure.
    assert bool(kwargs["headers"].get("Authorization-Key") == CONFIG.usajobs_api_key)
    assert bool(kwargs["headers"].get("User-Agent") == CONFIG.usajobs_user_agent)
    assert kwargs["headers"]["Host"] == "data.usajobs.gov"
    assert kwargs["params"] == {
        "Keyword": "data analyst",
        "RemoteIndicator": "True",
        "ResultsPerPage": 5,
        "Fields": "Full",
    }
    assert kwargs["timeout"] == REQUEST_TIMEOUT
    assert kwargs["allow_redirects"] is False


@pytest.mark.parametrize(
    "location,expected",
    [
        (" REMOTE ", {"RemoteIndicator": "True"}),
        (" New   York, NY ", {"LocationName": "New York, NY"}),
    ],
)
def test_location_and_page_bounds(http, location, expected):
    get, _ = http
    for limit in (1, 500):
        fetch_usajobs("analyst", location, limit, configuration=CONFIG)
        params = get.call_args.kwargs["params"]
        assert params == {
            "Keyword": "analyst",
            "ResultsPerPage": limit,
            "Fields": "Full",
            **expected,
        }


@pytest.mark.parametrize(
    "field,value",
    [
        ("keyword", ""),
        ("keyword", " \t\n"),
        ("keyword", None),
        ("keyword", 1),
        ("keyword", "bad\x00text"),
        ("location", ""),
        ("location", " \n"),
        ("location", None),
        ("location", []),
        ("location", "bad\x7ftext"),
        ("results_per_page", 0),
        ("results_per_page", 501),
        ("results_per_page", True),
        ("results_per_page", 5.0),
        ("results_per_page", "5"),
        ("results_per_page", None),
    ],
)
def test_invalid_inputs_never_request(http, field, value):
    get, _ = http
    args = {"keyword": "analyst", "configuration": CONFIG, field: value}
    with pytest.raises(USAJobsInputError, match=field) as caught:
        fetch_usajobs(**args)
    assert_safe(caught.value)
    get.assert_not_called()


@pytest.mark.parametrize("name", ["USAJOBS_API_KEY", "USAJOBS_USER_AGENT"])
def test_missing_environment_credentials(http, monkeypatch, name):
    get, _ = http
    monkeypatch.setenv("USAJOBS_API_KEY", "synthetic-key-only")
    monkeypatch.setenv("USAJOBS_USER_AGENT", "synthetic-identity-only")
    monkeypatch.delenv(name)
    with pytest.raises(ConfigurationError, match=name) as caught:
        fetch_usajobs("analyst")
    assert_safe(caught.value)
    get.assert_not_called()


@pytest.mark.parametrize(
    "original,expected",
    [
        (requests.Timeout, USAJobsTimeoutError),
        (requests.ConnectionError, USAJobsNetworkError),
        (requests.RequestException, USAJobsNetworkError),
        (requests.exceptions.InvalidHeader, USAJobsNetworkError),
        (UnicodeEncodeError, USAJobsNetworkError),
    ],
)
def test_transport_failures_are_sanitized_and_not_retried(http, original, expected):
    get, _ = http
    secret_text = "synthetic-key-only synthetic-identity-only"
    exception = (
        UnicodeEncodeError("ascii", secret_text, 0, 1, secret_text)
        if original is UnicodeEncodeError
        else original(secret_text)
    )
    exception.request = requests.Request(headers={"Authorization-Key": secret_text})
    get.side_effect = exception
    with pytest.raises(expected) as caught:
        fetch_usajobs("analyst", configuration=CONFIG)
    assert_safe(caught.value)
    assert caught.value.__cause__ is not None
    assert caught.value.__context__ is None
    assert get.call_count == 1


@pytest.mark.parametrize("status", [301, 302, 400, 401, 403, 429, 500, 503])
def test_non_success_status_has_safe_actionable_error(http, status):
    get, response = http
    response.status_code = status
    response._content = b"synthetic-key-only synthetic-identity-only"
    with pytest.raises(USAJobsHTTPError, match=f"HTTP {status}") as caught:
        fetch_usajobs("analyst", configuration=CONFIG)
    assert_safe(caught.value)
    assert get.call_count == 1


def test_invalid_json_is_safe_including_chained_traceback(http):
    _, response = http
    response._content = b"synthetic-key-only synthetic-identity-only"
    with pytest.raises(USAJobsDecodeError, match="invalid JSON") as caught:
        fetch_usajobs("analyst", configuration=CONFIG)
    assert_safe(caught.value)
    assert caught.value.__cause__ is not None
    assert caught.value.__context__ is None


@pytest.mark.parametrize(
    "payload",
    [
        None,
        [],
        {},
        {"SearchResult": []},
        {"SearchResult": {}},
        {"SearchResult": {"SearchResultItems": None}},
    ],
)
def test_malformed_envelope(http, payload):
    _, response = http
    response._content = json.dumps(payload).encode()
    with pytest.raises(USAJobsSchemaError) as caught:
        fetch_usajobs("analyst", configuration=CONFIG)
    assert_safe(caught.value)


@pytest.mark.parametrize(
    "path,value",
    [
        (("SearchResultCount",), True),
        (("SearchResultCount",), -1),
        (("SearchResultCountAll",), 0),
        (("SearchResultCountAll",), "12"),
        (("SearchResultItems", 0), None),
        (("SearchResultItems", 0, "MatchedObjectId"), ""),
        (("SearchResultItems", 0, "MatchedObjectDescriptor"), []),
        (("SearchResultItems", 0, "MatchedObjectDescriptor", "PositionTitle"), None),
        (("SearchResultItems", 0, "MatchedObjectDescriptor", "PositionURI"), 123),
        (("SearchResultItems", 0, "MatchedObjectDescriptor", "OrganizationName"), " "),
        (
            (
                "SearchResultItems",
                0,
                "MatchedObjectDescriptor",
                "PositionLocationDisplay",
            ),
            [],
        ),
        (
            ("SearchResultItems", 0, "MatchedObjectDescriptor", "QualificationSummary"),
            {},
        ),
        (("SearchResultItems", 0, "MatchedObjectDescriptor", "UserArea"), []),
        (
            ("SearchResultItems", 0, "MatchedObjectDescriptor", "UserArea", "Details"),
            None,
        ),
        (
            (
                "SearchResultItems",
                0,
                "MatchedObjectDescriptor",
                "UserArea",
                "Details",
                "JobSummary",
            ),
            1,
        ),
    ],
)
def test_malformed_counts_and_consumed_fields(http, path, value):
    _, response = http
    payload = copy.deepcopy(PAYLOAD)
    target = payload["SearchResult"]
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    response._content = json.dumps(payload).encode()
    with pytest.raises(USAJobsSchemaError) as caught:
        fetch_usajobs("analyst", configuration=CONFIG)
    assert_safe(caught.value)


def test_empty_page_and_optional_text(http):
    _, response = http
    response._content = json.dumps(
        {
            "SearchResult": {
                "SearchResultCount": 0,
                "SearchResultCountAll": 0,
                "SearchResultItems": [],
            }
        }
    ).encode()
    empty = fetch_usajobs("analyst", configuration=CONFIG)
    assert empty.jobs == ()
    assert empty.total_matching == 0
    payload = copy.deepcopy(PAYLOAD)
    descriptor = payload["SearchResult"]["SearchResultItems"][0][
        "MatchedObjectDescriptor"
    ]
    del descriptor["UserArea"]
    del descriptor["QualificationSummary"]
    response._content = json.dumps(payload).encode()
    job = fetch_usajobs("analyst", configuration=CONFIG).jobs[0]
    assert (job.summary, job.duties, job.requirements, job.qualifications) == (
        "",
        "",
        "",
        "",
    )


def test_session_policy_and_response_cleanup(monkeypatch):
    response = Mock(status_code=200)
    response.json.return_value = PAYLOAD
    response.__enter__ = Mock(return_value=response)
    response.__exit__ = Mock(return_value=False)
    session = Mock()
    session.get.return_value = response
    session.__enter__ = Mock(return_value=session)
    session.__exit__ = Mock(return_value=False)
    monkeypatch.setattr(requests, "Session", lambda: session)
    fetch_usajobs("analyst", configuration=CONFIG)
    assert session.trust_env is False
    assert "verify" not in session.get.call_args.kwargs
    response.__exit__.assert_called_once()
    session.__exit__.assert_called_once()


def test_page_count_equal_to_total_count_is_accepted(http):
    _, response = http
    payload = copy.deepcopy(PAYLOAD)
    payload["SearchResult"]["SearchResultCountAll"] = 1
    response._content = json.dumps(payload).encode()
    result = fetch_usajobs("analyst", configuration=CONFIG)
    assert len(result.jobs) == 1
    assert result.total_matching == 1


def test_missing_total_count_metadata_fails_closed(http):
    _, response = http
    payload = copy.deepcopy(PAYLOAD)
    del payload["SearchResult"]["SearchResultCountAll"]
    response._content = json.dumps(payload).encode()
    with pytest.raises(USAJobsSchemaError) as caught:
        fetch_usajobs("analyst", configuration=CONFIG)
    assert_safe(caught.value)


def test_oversized_page_and_invalid_later_item_do_not_return_partial_results(http):
    _, response = http
    payload = copy.deepcopy(PAYLOAD)
    result = payload["SearchResult"]
    result["SearchResultItems"].append(copy.deepcopy(result["SearchResultItems"][0]))
    result["SearchResultCount"] = 2
    response._content = json.dumps(payload).encode()
    with pytest.raises(USAJobsSchemaError, match="counts"):
        fetch_usajobs("analyst", results_per_page=1, configuration=CONFIG)
    result["SearchResultItems"][1]["MatchedObjectDescriptor"]["PositionTitle"] = None
    response._content = json.dumps(payload).encode()
    with pytest.raises(USAJobsSchemaError, match="PositionTitle"):
        fetch_usajobs("analyst", configuration=CONFIG)


@pytest.mark.parametrize(
    "duties,expected",
    [
        ("  Synthetic string\nwith spacing  ", "  Synthetic string\nwith spacing  "),
        (["Synthetic observed duty"], "Synthetic observed duty"),
        (
            ["First duty", "  Second duty  ", "Third duty"],
            "First duty\n  Second duty  \nThird duty",
        ),
        ([], ""),
    ],
)
def test_major_duties_observed_shape_and_deterministic_normalization(
    http, duties, expected
):
    _, response = http
    payload = copy.deepcopy(PAYLOAD)
    details = payload["SearchResult"]["SearchResultItems"][0][
        "MatchedObjectDescriptor"
    ]["UserArea"]["Details"]
    # Match the reported live structure; all content remains synthetic.
    details["MajorDuties"] = duties
    details["Evaluations"] = "Synthetic evaluations"
    response._content = json.dumps(payload).encode()
    job = fetch_usajobs("analyst", configuration=CONFIG).jobs[0]
    assert job.duties == expected
    assert job.summary == "Synthetic summary"
    assert job.requirements == "Synthetic requirements"


@pytest.mark.parametrize(
    "duties",
    [
        None,
        {},
        123,
        ["Synthetic duty", None],
        ["Synthetic duty", 123],
        ["Synthetic duty", {"text": "synthetic-key-only"}],
        [["Nested duty"]],
    ],
)
def test_malformed_major_duties_remain_rejected_without_echoing_content(http, duties):
    _, response = http
    payload = copy.deepcopy(PAYLOAD)
    payload["SearchResult"]["SearchResultItems"][0]["MatchedObjectDescriptor"][
        "UserArea"
    ]["Details"]["MajorDuties"] = duties
    response._content = json.dumps(payload).encode()
    with pytest.raises(USAJobsSchemaError, match="MajorDuties") as caught:
        fetch_usajobs("analyst", configuration=CONFIG)
    assert_safe(caught.value)
    assert "Synthetic duty" not in str(caught.value)


@pytest.mark.parametrize("field", ["JobSummary", "Requirements", "PositionTitle"])
def test_duties_list_support_does_not_loosen_unrelated_text_fields(http, field):
    _, response = http
    payload = copy.deepcopy(PAYLOAD)
    descriptor = payload["SearchResult"]["SearchResultItems"][0][
        "MatchedObjectDescriptor"
    ]
    details = descriptor["UserArea"]["Details"]
    details["MajorDuties"] = ["Synthetic observed duty"]
    target = descriptor if field == "PositionTitle" else details
    target[field] = ["Synthetic unrelated text"]
    response._content = json.dumps(payload).encode()
    with pytest.raises(USAJobsSchemaError, match=field):
        fetch_usajobs("analyst", configuration=CONFIG)
