# Project Status

## Project

Human-in-the-Loop Agentic Job Search Assistant

## Current Phase

Story 1: Python tooling and production configuration boundary.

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

## Implementation Status

| Capability | Status |
| --- | --- |
| Configuration | Environment boundary implemented and unit-tested |
| USAJobs integration | Not started |
| JD Analyst | Not started |
| Resume/Cover Letter Agent | Not started |
| Messaging Agent | Not started |
| Three-agent orchestration | Not started |
| Persistence | Not started |
| Streamlit UI | Not started |
| Downloads and history | Not started |
| Automated quality gates | Story 1 Ruff, pytest, and compileall verified locally |
| Live USAJobs verification | Not started |
| Live Gemini verification | Not started |
| Deployment | Not started |
| GitHub publication | Not started |
| LinkedIn evidence audit | Not started |

## Current Git Milestone

Story 1 started from clean `main` at
`42f342d082f876fd6bd3d63d1684b87397992c84`
(`chore: establish job search system architecture`). The verified Story 1 result
is committed locally as `feat: add production configuration foundation`.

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

## Next Milestone

Subsequent stories may implement external integrations and the source-defined
agent workflow. Story 2 has not been started. CrewAI and LangChain integration
compatibility remains a later implementation decision requiring runtime evidence.
