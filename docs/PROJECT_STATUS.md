# Project Status

## Project

Human-in-the-Loop Agentic Job Search Assistant

## Current Phase

Story 2: Production-grade USAJobs retrieval boundary.

## Verified Complete

- Canonical local repository established.
- Source-faithful package structure established.
- Secret and private-data Git guardrails established.
- V1 architecture and authority boundaries established.
- 12 Educative course requirements traced.
- 15 additive engineering requirements traced.
- Reviewer-visible evidence requirement established.
- uv project metadata, lockfile, and CPython 3.12.14 virtual environment established.
- Typed environment configuration and service-specific validation implemented.
- Offline configuration tests and Ruff/pytest/compile quality gates verified.
- USAJobs retrieval implemented and verified using mocked/offline integration tests.

## Implementation Status

| Capability | Status |
| --- | --- |
| Configuration | Environment boundary implemented and unit-tested |
| USAJobs integration | Implemented; mocked/offline integration verified |
| JD Analyst | Not started |
| Resume/Cover Letter Agent | Not started |
| Messaging Agent | Not started |
| Three-agent orchestration | Not started |
| Persistence | Not started |
| Streamlit UI | Not started |
| Downloads and history | Not started |
| Automated quality gates | Stories 1-2 Ruff, pytest, and compileall verified locally |
| Live USAJobs verification | Initial controlled run failed; corrected live rerun pending |
| Live Gemini verification | Not started |
| Deployment | Not started |
| GitHub publication | Not started |
| LinkedIn evidence audit | Not started |

## Current Git Milestone

Story 1 started from clean `main` at
`42f342d082f876fd6bd3d63d1684b87397992c84`
(`chore: establish job search system architecture`). The verified Story 1 result
is committed locally as `feat: add production configuration foundation`.

Story 2 began on clean `main` at
`038acb1e946e9accfb5ec6e03b292e9c4565c260`; accepted Story 1 configuration,
dependencies, lockfile, runtime, and tests remain unchanged. The verified Story 2
result is committed locally as `feat: add secure usajobs integration`.

## Story 1 Tooling Evidence

Public PyPI JSON metadata inspected on 2026-10-13 reported CrewAI 1.15.27
(`>=3.10,<3.14`), langchain-google-genai 4.4.1 (`>=3.10,<4`), Streamlit
1.65.0 (`>=3.10`), requests 2.34.2 (`>=3.10`), pytest 9.1.1 (`>=3.10`),
and Ruff 0.17.0 (`>=3.7`). Sources:
[CrewAI](https://pypi.org/pypi/crewai/json),
[LangChain Gemini](https://pypi.org/pypi/langchain-google-genai/json),
[Streamlit](https://pypi.org/pypi/streamlit/json),
[requests](https://pypi.org/pypi/requests/json),
[pytest](https://pypi.org/pypi/pytest/json),
[Ruff](https://pypi.org/pypi/ruff/json).

The project supports `>=3.12,<3.14`; the preferred installed CPython 3.12.14
x64 is pinned in `.python-version`. Python 3.14 is excluded by CrewAI metadata.
Python 3.10/3.11 are outside this project's selected baseline, even though the
direct packages support them. uv 0.12.5 resolved 168 packages across the declared
Python range and installed the Windows Python 3.12 environment from `uv.lock`.
This proves resolution and local installation, not runtime portability on other
Python versions/platforms or model-framework interoperability. Google Gemini's
SDK (`google-genai==2.30.1`) is supplied transitively by langchain-google-genai;
no redundant direct SDK
dependency or optional CrewAI extras were added. Runtime dependencies use bounded
release ranges; the committed lock records exact versions and artifact hashes.

Reproduce setup with `uv sync --locked`, then run sequentially:
`uv run ruff check .`, `uv run pytest`, and
`uv run python -m compileall job_hunt_assistant tests`.
Development dependencies belong to the default `dev` dependency group.

Configuration reads `GEMINI_API_KEY`, `USAJOBS_API_KEY`, and
`USAJOBS_USER_AGENT` from the process environment (or an explicitly supplied
mapping). Loading requires no credentials. Call `validate_gemini()` or
`validate_usajobs()` immediately before the corresponding live operation.
Missing/blank values and control characters raise actionable, value-free
`ConfigurationError` messages. Values are preserved, hidden from dataclass
representation, and never printed, logged, or persisted by this module.
There is no automatic `.env` loading, Streamlit dependency in configuration,
session-state access, live-mode switch, or import-time credential validation.
Callers must also avoid logging fields or serializing credential objects.

Tests use synthetic values and isolated environment mappings. They provide
local unit-test evidence; no live integrations or deployment were verified.
Quality-gate evidence: `uv run ruff check .` reported `All checks passed!`;
`uv run pytest` reported `27 passed in 3.23s`; and
`uv run python -m compileall job_hunt_assistant tests` exited 0.
The initial safe-fix check reported import ordering and test line-length issues;
Ruff safe fixes and formatting repaired them, then the complete gate sequence
passed without relaxing tests or lint rules.

## Story 2 Contract and Implementation Evidence

Authoritative documentation checked on 2026-10-13:
[USAJobs authentication](https://developer.usajobs.gov/guides/authentication),
[search tutorial](https://developer.usajobs.gov/tutorials/search-jobs), and
[search API reference](https://developer.usajobs.gov/api-reference/get-api-search).
The search endpoint is `https://data.usajobs.gov/api/search`. Headers are `Host:
data.usajobs.gov`, `User-Agent` (the email used to request the key), and
`Authorization-Key`. `ResultsPerPage` supports up to 500. `Fields=Full` requests
detailed announcements. Remote searches use `RemoteIndicator=True`; other
locations use `LocationName`. The documented response wraps announcements in
`SearchResult.SearchResultItems`, each with a `MatchedObjectDescriptor`.

`fetch_usajobs(keyword, location="remote", results_per_page=5, *,
configuration=None)` returns a list of immutable `USAJobsJob` records in API
order, including control number, title, position URL, agency, display location,
qualifications, summary, duties, and requirements. Unknown fields are discarded;
optional text defaults to empty strings only when absent, not when malformed.
Required fields, envelope, consumed nested structures, and page/total counts
are validated. Invalid later records fail the whole page; no partial results
or fabricated live fallback is returned. A valid empty page returns `[]`.

Keywords/locations require non-blank strings and collapse whitespace. Remote
matching is case-insensitive. Page size must be an integer from 1 to 500;
booleans, strings, and floats are rejected. The accepted configuration loader
and `validate_usajobs()` provide credential validation. An optional caller-owned
Configuration supports future session-scoped live callers without Streamlit
coupling or session-state access. This function always performs a live operation
when called; future deterministic demo selection must bypass it.

One requests Session is opened and closed per call. Connection timeout is 5s;
read inactivity timeout is 20s. These are requests socket timeouts, not a total
wall-clock deadline. Redirects are disabled, TLS verification stays enabled,
and implicit environment proxy/netrc overrides are disabled (`trust_env=False`).
No retries are performed. Environments requiring a proxy or custom CA need a
separately reviewed explicit transport policy in a later story.

Input, configuration, timeout, transport, non-2xx HTTP, JSON decoding, and schema
errors remain distinguishable and actionable. Authentication statuses suggest
checking access; HTTP 429 suggests waiting. Errors never echo caller values,
credentials, response bodies, or job content. Raw transport/decoding exceptions
can embed headers or response bodies, so they are deliberately discarded;
value-free diagnostic exceptions are chained outside the raw exception handler.
Offline tests inspect rendered chained tracebacks for synthetic credential leaks.
Debug tools that capture local variables and callers serializing/logging credential
objects remain outside this guarantee.

All returned announcement fields are EXTERNAL UNTRUSTED DATA, including URLs.
They are never evaluated, promoted into instructions, or visited. Future prompt
and UI consumers must maintain that separation and safely handle external text
and links. This story implements no LLM prompts or UI.

Original Story 2 evidence: local implementation plus mocked/offline integration;
no live USAJobs search, live credentials, or deployment verification. Ordinary
pytest blocks real requests at Session.request. Tests cover success, metadata,
normalization, bounds, missing credentials, material failures, safe tracebacks,
empty results, optional fields, cleanup, oversized pages, and malformed later items.

Final quality gates: `uv run ruff check .` reported `All checks passed!`;
`uv run pytest` reported `86 passed in 0.15s` (27 accepted configuration tests
plus 59 USAJobs tests); and `uv run python -m compileall job_hunt_assistant tests`
exited 0. An initial E501 string-length diagnostic was repaired by splitting the
literal without changing behavior; the complete gate sequence subsequently passed.

## Story 2 Corrective Patch Evidence

The corrective patch began on clean `main` at
`89cd9660a39c6ae9af13195afafd7dc5db99f89e`, after the original 86-test offline
acceptance. User-supplied controlled live evidence reported a production parser
failure at MajorDuties. A subsequent read-only structural probe observed one
announcement with descriptor/UserArea/Details objects, string JobSummary,
Requirements, and Evaluations, and a one-item MajorDuties list containing a string.
No credentials or job-description bodies were supplied or stored as evidence.

Root cause: the parser routed MajorDuties through the general string-only helper.
A narrowly scoped duties helper now preserves strings unchanged and joins
`list[str]` with `"\n"` in original order, preserving each item's content without
coercion. Newline separation keeps duties readable without adding invented bullet
markers. An empty list represents no supplied duties and normalizes to `""`,
consistent with the existing absent-field behavior. Nulls, objects, numbers,
nested lists, and non-string list members remain schema errors. Unrelated text
and required-field validation remain unchanged.

Evidence classes: observed live schema evidence is supplied by the user; the
corrective parser is verified with synthetic mocked/offline regressions. Corrected
live interoperability is still pending an independent live rerun after this
commit. Codex performed no additional live request. Configuration, authentication,
timeouts, redirect policy, TLS verification, trust_env=False, sanitized transport
errors, no-retry behavior, and the untrusted-data boundary remain unchanged.

Corrective quality gates: `uv run ruff check .` reported `All checks passed!`;
`uv run pytest` reported `100 passed in 0.17s` (all 86 accepted tests plus 14
regression cases); `uv run python -m compileall job_hunt_assistant tests` exited 0.
No gate failures or relaxed rules were needed. The focused local corrective
commit subject is `fix: support usajobs duties lists`.

## Next Milestone

Subsequent stories may implement the source-defined agent workflow.
Story 3 has not been started. CrewAI and LangChain integration
compatibility remains a later implementation decision requiring runtime evidence.
