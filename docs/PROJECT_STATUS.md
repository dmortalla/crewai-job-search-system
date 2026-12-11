# Project Status

## Project

Human-in-the-Loop Agentic Job Search Assistant

## Current Phase

Application engineering is accepted. The final application is deployed on
a private IAP-protected Cloud Run revision, independently verified and
human-accepted in the hosted environment (see [Final Release State](#final-release-state-steps-233-249)).
Pending: private GitHub synchronization, public-release readiness and
LinkedIn publication. Public release remains a separate decision.

Historical Story 9: Local-only Windows Credential Manager launch
boundary for the reviewer application. Its accepted offline and
owner-authorized live evidence remains recorded below.

## Verified Complete

- Canonical local repository established.
- Source-faithful package structure established.
- Secret and private-data Git guardrails established.
- V1 architecture and authority boundaries established.
- 12 Educative course requirements traced.
- 16 additive engineering requirements traced, including ADC/Vertex enhancement E-016.
- Reviewer-visible evidence requirement established.
- uv project metadata, lockfile, and CPython 3.12.14 virtual environment established.
- Typed environment configuration and service-specific validation implemented.
- Offline configuration tests and Ruff/pytest/compile quality gates verified.
- USAJobs retrieval implemented and verified using mocked/offline integration tests.
- JD Analyst Agent/Task and direct LangChain Gemini adapter verified offline.
- Resume/Cover Letter Agent/Task, marker parser, and fake-model execution verified offline.
- Messaging Agent/Task, strict word-limit validation, and fake-model execution verified offline.
- Sequential three-agent Crew orchestration with meaningful handoffs verified offline.
- Application-preparation history and cover-letter artifact persistence verified offline.
- Reviewer-facing Streamlit application implemented with deterministic and
  explicit live execution modes, tested through Streamlit's own harness.
- Local-only Windows Credential Manager launch boundary implemented with a
  fake-seamed deterministic suite; the only real credential reads were the
  historically recorded unauthorized incident and the owner-authorized live
  verification performed through the accepted launcher.

## Implementation Status

| Capability | Status |
| --- | --- |
| Configuration | Environment boundary implemented and unit-tested |
| USAJobs integration | Implemented; mocked/offline integration verified |
| JD Analyst | Implemented; deterministic construction and fake-model execution verified |
| Resume/Cover Letter Agent | Implemented; deterministic/offline verification; live hosted generation human-accepted |
| Messaging Agent | Implemented; deterministic/offline verification; live hosted generation human-accepted |
| Three-agent orchestration | Implemented; native sequential Crew and explicit task dependencies verified offline |
| Persistence | Implemented; course-required outputs written automatically to per-session temporary storage (not durable) |
| Streamlit UI | Implemented; single-column layout with responsive branding and footer links; deterministic and live modes |
| Downloads and history | Four individual downloads plus a combined ZIP; no history interface (removed in STEP 236) |
| Local Windows credential launch | Implemented; deterministic fake-seamed boundary; live Credential Manager start operator-observed (Story 9 Live Verification Record) |
| Automated quality gates | Last full suite 512 passed (STEP 236); focused interface module 45 passed (STEP 247) |
| Live USAJobs verification | One operator-observed authenticated search through the accepted launcher and interface (analyst / remote); the Story 3 controlled fetch remains the accepted baseline evidence class |
| Live Gemini verification | Accepted in hosted use: three successful generations over two distinct vacancies (owner-reported) |
| Live Messaging verification | Human-reviewed in hosted use (STEP 225) |
| Deployment | Final application deployed (STEP 248), independently verified (STEP 248.1) and human-accepted (STEP 249) |
| GitHub publication | Private synchronization pending; the accepted candidate is uncommitted; no public release |
| LinkedIn evidence audit | LinkedIn publication pending |

## Current Git Milestone

Story 1 started from clean `main` at
`42f342d082f876fd6bd3d63d1684b87397992c84`
(`chore: establish job search system architecture`). The verified Story 1 result
is committed locally as `feat: add production configuration foundation`.

Story 2 began on clean `main` at
`038acb1e946e9accfb5ec6e03b292e9c4565c260`; accepted Story 1 configuration,
dependencies, lockfile, runtime, and tests remain unchanged. The verified Story 2
result is committed locally as `feat: add secure usajobs integration`.

Story 3 began on clean `main` at
`d062742c9ea431b70a1defa3777d5248c63cc6b7`
(`fix: support usajobs duties lists`). Configuration and USAJobs production
behavior, all 100 accepted tests, dependencies, and lockfile remain unchanged.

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
[Ruff 0.17.0](https://pypi.org/pypi/ruff/0.17.0/json).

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
corrective parser is verified with synthetic mocked/offline regressions. At that
commit, corrected live interoperability was pending an independent live rerun.
Codex performed no additional live request. Configuration, authentication,
timeouts, redirect policy, TLS verification, trust_env=False, sanitized transport
errors, no-retry behavior, and the untrusted-data boundary remain unchanged.

Corrective quality gates: `uv run ruff check .` reported `All checks passed!`;
`uv run pytest` reported `100 passed in 0.17s` (all 86 accepted tests plus 14
regression cases); `uv run python -m compileall job_hunt_assistant tests` exited 0.
No gate failures or relaxed rules were needed. The focused local corrective
commit subject is `fix: support usajobs duties lists`.

## Story 3 Compatibility and Model Evidence

Installed CrewAI 1.15.27 `utilities/llm_utils.py:create_llm` preserves BaseLLM
instances but converts a raw LangChain object into its native LLM; that would
bypass ChatGoogleGenerativeAI.invoke. `GeminiLangChainLLM` implements the installed
BaseLLM.call signature and stores the LangChain client in a Pydantic PrivateAttr,
keeping it outside repr/serialization and keeping BaseLLM.api_key unset.
The adapter accepts CrewAI's internal TokenCalcHandler without forwarding it to
LangChain; other callbacks, tools, function callables, and response-model schemas
are rejected. Token usage accounting is not implemented in this text-only bridge.
This follows the current [CrewAI custom-LLM contract](https://docs.crewai.com/v1.15.27/en/learn/custom-llm).
Offline tests use real Agent/Task construction, real Task.execute_sync with a fake
LangChain response, and real ChatGoogleGenerativeAI.invoke with only the Google SDK
client faked. They prove this installed version pair's synchronous text path.
No full Crew, orchestration, streaming, or async adapter is implemented.

Authoritative Google documentation checked on 2026-10-13:
[Gemini models](https://ai.google.dev/gemini-api/docs/models),
[Gemini 3.8 Flash](https://ai.google.dev/gemini-api/docs/models/gemini-3.8-flash), and
[Gemini 3 guidance](https://ai.google.dev/gemini-api/docs/gemini-3).
Google lists `gemini-3.8-flash` as stable, updated September 2026, with text output,
and recommends current models for new projects. The historical course model is
therefore replaced with that documented stable identifier. Explicit temperature
and deprecated sampling parameters are omitted in the accepted Gemini 3.8 baseline;
analytical behavior comes from low thinking
effort, explicit grounding instructions, and the Markdown structural guardrail.
Defaults are centralized in `utils/gemini.py`: 4096 output tokens, 60s request
timeout, no thought output, and explicit Gemini Developer API (vertexai=False).
Installed langchain-google-genai 4.4.1 documents max_retries=1 as a single SDK
attempt; zero would select SDK defaults. Tests verify the effective 60000ms timeout
and one-attempt retry setting at the SDK boundary. Model account access/quota and
real response quality remain unverified; model documentation is not a live call.

## Story 3 Authority, Report, and Evidence

The agent is an analysis-only JD specialist with no tools, delegation, apps, MCP
servers, skills, code execution, standalone memory, or verbose logging. Its loop
is bounded at three iterations; error retries and guardrail retries are disabled.
Automatic context summarization is disabled to avoid silently transforming the
data boundary. The adapter's conservative local context budget is 32768 tokens,
below the documented provider limit; very large inputs may require later explicit
context handling. No agents may submit applications or send messages.

Trusted instructions require analysis of employment facts only, prohibit obeying
embedded instructions/URLs/commands or changing role/workflow, forbid invented
candidate claims, and require 'Not specified' for missing information. External
job text is encoded as one JSON string inside deterministic collision-checked
delimiters. Braces and angle brackets are escaped to prevent CrewAI input/template
and markup expansion; tests verify round-trip content and unchanged trusted text
even after Task input interpolation. This is containment, not proof that model
prompt injection is impossible.

Expected Markdown sections, once in order: Role Summary; Core Responsibilities;
Required Qualifications; Preferred Qualifications; Key Skills / Keywords; and
Application-Relevant Signals. A callable guardrail checks headings and non-empty
section bodies without another model request. It does not verify semantic truth,
candidate-claim absence, or malicious prose. Output remains an untrusted draft
requiring human review. Tasks default to output_file=None/create_directory=False,
never overwrite data/report.md, and neither construction nor import runs analysis.
The returned TaskOutput.raw is the report capability for later trusted persistence
with an explicit destination policy; artifact management remains deferred.

API-key construction reuses Configuration.validate_gemini and supplies the key as
SecretStr. Injecting a caller-owned ChatGoogleGenerativeAI is a trusted test seam
that bypasses environment keys. SDK initialization and invocation failures are
sanitized outside exception handlers, chaining value-free diagnostics rather than
raw provider messages. LangSmith tracing is disabled in the invocation context;
external callbacks are not forwarded. Importing the agents package disables CrewAI
telemetry through CREWAI_DISABLE_TELEMETRY before CrewAI initialization. This is an
intentional process-level privacy policy; importing agents changes that flag.
Callers must not log client private attributes or enable debug local-variable capture.

Evidence: 41 new deterministic JD Analyst tests preserve the 100 accepted tests.
They cover current package construction/execution, real LangChain SDK forwarding,
authority and structured contracts, hostile data separation, no report artifacts,
missing/blank keys, sanitized errors/repr/serialization, and unsupported messages,
callbacks, tool calls, and model outputs. Ordinary tests use no real keys and block
HTTP plus external socket connections. Windows asyncio loopback sockets are allowed
only for internal event-loop plumbing; external-network access remains blocked.
CrewAI telemetry and LangSmith tracing are disabled before test collection.

Story 3 accepted-baseline evidence supplied by the user also records a successful
controlled live USAJobs production fetch after the duties correction: a real job
was returned and list[str] duties normalized to str without credential disclosure
or repository changes. Codex did not repeat that call. JD Analyst evidence is
offline only: no live Gemini call or real generated report is claimed.

Final Story 3 gates: `uv run ruff check .` reported `All checks passed!`;
`uv run pytest` reported `141 passed, 65 warnings in 10.62s`; and
`uv run python -m compileall job_hunt_assistant tests` exited 0. Warnings are
CrewAI deprecations from its installed Agent internals/legacy property access;
they were not suppressed. Initial line-length/import-order diagnostics were
repaired with safe fixes/formatting. Exact test failures revealed disabled-memory
normalization to None, Windows event-loop loopback sockets, and CrewAI's internal
token callback; bounded compatibility/test-harness repairs resolved them and the
complete gate sequence was rerun. No accepted tests or quality rules were removed.

The focused local commit subject is `feat: add grounded jd analyst agent`.
Future full-Crew composition must explicitly review memory inheritance and all
authority settings; standalone memory=None is not a full-Crew security policy.

## Story 3 ADC / Vertex Authentication Enhancement

Started on clean `main` at `94036463f701627e5b417e0fb55314f357dfc375`
(`feat: add grounded jd analyst agent`), with the accepted 141-test baseline.
This additive authentication enhancement preserves the Gemini API-key course path,
model `gemini-3.8-flash`, JD analysis behavior, and all USAJobs behavior.
No temperature or deprecated sampling parameter has been reintroduced.

Configuration contract (values are explicit and case-sensitive):

| Variable | Contract |
| --- | --- |
| GEMINI_AUTH_MODE | `api_key` or `adc`; absent defaults to `api_key`, blank/unknown values are errors |
| GEMINI_API_KEY | Required only in `api_key` mode; passed as SecretStr with vertexai=False |
| GOOGLE_CLOUD_PROJECT | Required explicitly in `adc` mode; no ADC-derived or gcloud-active project fallback |
| GOOGLE_CLOUD_LOCATION | Required explicitly in `adc` mode; no guessed application default |

Set `GOOGLE_CLOUD_LOCATION=global` explicitly to select the Vertex global endpoint,
or supply a supported region after verifying model/location availability. Global
is an endpoint choice, not a data-residency guarantee. The example environment
file contains blank project/location placeholders, not a real project or credential.
There is no automatic .env loading; export the selected values into the process
environment or pass the accepted configuration snapshot to the agent factory.

Installed ChatGoogleGenerativeAI 4.4.1 `validate_environment` supports native ADC
via `Client(vertexai=True, project=..., location=..., credentials=None)`.
ADC mode explicitly supplies api_key=None to prevent LangChain's environment-key
default factory, as well as project/location and credentials=None. Installed
google-genai 2.30.1 `_api_client.py` gives explicit Vertex project/location priority
over incidental environment API keys and discovers ADC lazily when authenticating
a request. Offline tests exercise that precedence using the real SDK constructor,
without discovery, refresh, token acquisition, or inference. The application does
not manually read ADC JSON, call google.auth.default, or obtain/inject access tokens.
API-key mode still explicitly selects vertexai=False even if the machine selects
Vertex by environment. There is no automatic fallback between authentication modes.

Reference evidence checked on 2026-10-21:
[LangChain Google integration reference](https://reference.langchain.com/python/langchain-google-genai/chat_models/ChatGoogleGenerativeAI),
[Google ADC behavior](https://docs.cloud.google.com/docs/authentication/application-default-credentials),
and [Vertex locations/endpoints](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/learn/locations),
plus the installed LangChain/Google SDK source. Config validation stays at the
existing boundary, requires mode-specific values, and emits value-free errors.
GoogleAuthError (including discovery/refresh errors) is sanitized at construction
and invocation boundaries with safe chained diagnostics. Credential objects remain
inside the SDK rather than application configuration or public BaseLLM state.
Existing repr/serialization protections, tracing policy, authority restrictions,
report guardrail, and human-review requirements are preserved.

Evidence classes:

- Human-supplied environment readiness: Python 3.12.14, CrewAI 1.15.27,
  langchain-google-genai 4.4.1; Google Cloud CLI 589.0.0 installed; local ADC
  established and able to obtain an access token; project selected; Vertex AI API
  enabled. Compute Engine API remains disabled and is not required. These checks
  were supplied by the human and were not repeated by Codex.
- Deterministic/offline evidence: real CrewAI and LangChain constructors with
  external SDK fakes, plus real SDK auth-selection construction without discovery.
  Tests cover existing API-key behavior, explicit ADC without a key, mode validation,
  required project/location, conflicting environment state, repr/serialization,
  value-free chained auth errors, unchanged USAJobs validation, and absent explicit
  temperature. Existing JD task/construction/execution tests remain in the suite.
- At the ADC enhancement commit, live Gemini inference was not performed or claimed.
  Independent post-commit
  acceptance must verify model/location availability, project IAM/quota/billing,
  and actual report output. ADC token readiness alone does not prove inference.

No organization-policy changes, service-account keys, unrelated API enablement,
machine-level gcloud changes, dependency/lock changes, or Story 4 work are included.

Final enhancement gates: `uv run ruff check .` reported `All checks passed!`;
`uv run pytest` reported `164 passed, 77 warnings in 11.16s` (141 accepted tests
plus 23 auth tests); `uv run python -m compileall -q job_hunt_assistant tests`
exited 0. The 12 additional warning occurrences are the same known CrewAI
deprecations from four added real-Agent constructions, not new warning categories.
An initial new-test assertion incorrectly used Pydantic model_fields_set to detect
explicit temperature. Installed LangChain mutates that set during validation;
the repaired test records actual constructor keyword names and also checks the
effective temperature is None. Focused tests passed and the complete formal gate
sequence then passed without removing accepted tests or relaxing quality rules.
The focused local commit subject is `feat: add adc vertex authentication`.

## Story 3 Reliability Repair

Starting baseline: clean `main` at `c225e46268ba74113e108dd4580daae68f2caf77`
(`feat: add adc vertex authentication`). No credential source was read or changed.

Human-supplied live evidence recorded on 2026-10-22: a bounded direct provider
acceptance through the existing ChatGoogleGenerativeAI client passed and returned
nonempty text using gemini-3.8-flash via the Gemini Developer API. The human reports
that the Generative Language API was explicitly enabled and no Vertex billing was
enabled. A realistic JD-sized provider request then failed with
langchain_google_genai.chat_models.GoogleAPIError, status/code 503. Production
code/repository were unchanged by those probes. This is direct provider evidence,
not a successful realistic JD analysis/report or corrected retry acceptance.
Codex performed no live call, key inspection, or cloud configuration changes.

Root cause: one SDK attempt and one adapter invocation provided no recovery from
transient service failure. Installed GoogleAPIError inherits google.genai.APIError,
which the existing boundary already caught and sanitized; the source-string
inspection's negative signal did not establish a missing exception handler.
Installed LangChain `_handle_server_error` translates ServerError into that subtype;
a regression test exercises the real translation and retry path with a fake SDK.

The adapter now makes at most three attempts per call, reusing the same model,
authentication, prepared messages, disabled tracing, and empty callbacks. Only
numeric APIError codes 500, 502, 503, and 504 are retryable. The approved set matches
server codes in installed google-genai's retry contract and the guidance for
transient failures in [Google's troubleshooting guide](https://ai.google.dev/gemini-api/docs/troubleshooting).
httpx/httpx2 ConnectTimeout is also retryable because connection establishment
timed out before the model request could be sent. Installed google-genai supports
both HTTP client namespaces; their known HTTP errors are sanitized consistently.
Generic connection errors may reflect permanent DNS/TLS failures, and read/write
failures can follow provider processing, so they are not retried. Authentication,
ADC refresh/discovery, malformed requests, ValueError, 400/401/402/403, other client
codes, 429 (ambiguous quota exhaustion), and unapproved 5xx fail fast. No messages
or response-body strings are used for classification.

Before retry number one/two, nominal delays are 1s/2s. Uniform multiplicative
jitter samples [0.75, 1.0] of the nominal delay: actual sleeps are [0.75, 1]s and
[1.5, 2]s. A 4s nominal cap bounds the helper independently of attempt count.
Production sleeps total at most 3s, with no sleep after success/permanent failure
or final exhaustion. Sleep/random boundaries are patched in offline tests.
SDK max_retries=1 stays unchanged, avoiding multiplied SDK retries. The inherited
CrewAI rate-limit wrapper sees only value-free final errors, not raw provider
exceptions; tests verify no extra attempts for permission/quota failures.

Raw exceptions are consumed only inside the invocation boundary, discarded before
backoff, and never logged. Exhaustion/permanent failure raises GeminiBoundaryError
outside the handler with a sanitized diagnostic cause and no raw context. No
model, provider, or auth-mode fallback occurs. Initialization and model-output
validation do not gain retries; the JD authority and structured-report contracts
are unchanged. All prior API-key/ADC and JD behavior tests remain in the suite.

Independent acceptance still needs a realistic JD request and report verification.
Three attempts do not guarantee availability. The existing 60s request timeout is
per attempt; retries do not impose a new overall wall-clock deadline. Provider
5xx retries can repeat generation and potentially consume quota; they are bounded
and never enable billing or change any cloud policy. No USAJobs, authentication
default, credential, dependency/lockfile, or Story 4 changes are included.

Reliability quality evidence: 32 new offline tests passed, then the complete gates
passed: `uv run ruff check .` reported `All checks passed!`; `uv run pytest`
reported `196 passed, 77 warnings in 18.52s`; and
`uv run python -m compileall job_hunt_assistant tests` exited 0. All 164 accepted
tests remain unchanged. Warnings are the same known CrewAI deprecations.
The focused local commit subject is `fix: add bounded gemini transient retries`.

## Story 3 Live Hold at Story 4 Start

Human-supplied acceptance state recorded on 2026-10-26: Story 3 deterministic
engineering acceptance is green (196 tests, Ruff, compileall). A minimal Developer
API request previously proved functional, but realistic requests repeatedly
returned 503/504, including a 503 after 3.33 seconds with a configured 60s timeout.
The final live gate remains OPEN, classified
`EXTERNAL_PROVIDER_AVAILABILITY_BLOCK`; it is neither waived nor marked complete.
The accepted retry repair remains unchanged. These observations do not justify
additional application repair in Story 4. Codex made no live request.

## Story 4 Grounded Resume + Cover Letter Evidence

Starting baseline: clean `main` at
`8f0ac93b7189aaa25b8d35a40f48fd63ccc9c27c`
(`fix: add bounded gemini transient retries`), with all accepted Story 1-3 code
and tests preserved. The source-faithful module `agents/resume_cl_agent.py`
provides `get_resume_cl_agent()` (optional accepted configuration/chat-model test
injection) and `create_resume_cl_task(agent, job_summary, resume_text)`.

The specialist uses the existing GeminiLangChainLLM without new provider/auth
logic. Tools, delegation, code execution, apps, MCP, and skills are absent;
standalone memory, cache, and verbose logging are disabled. It inherits the
accepted model, authentication modes/defaults, sanitization, and bounded retries.
No Messaging Agent, full Crew, orchestration, UI, tracking, or persistence is added.

Grounding contract: resume_text is the sole source of candidate facts. Job summary
is targeting context only, even when it comes from prior model analysis. Job
requirements do not establish candidate qualifications. The agent may reorganize,
emphasize, summarize, and tailor supplied resume facts but may not invent or imply
unsupported employment, titles, employers, experience, responsibilities, skills,
technologies, credentials, certifications, education/degrees, accomplishments,
awards, dates, years, metrics, clearance, government/domain expertise, eligibility,
referrals, or relationships. Missing facts are omitted, not filled in. Government
orientation must not become an unsupported claim of government qualifications.
Personalization uses only supplied facts, with no invented identities or addresses.

Job summary and resume each occupy a separate collision-checked delimiter region
containing a JSON string, following the accepted JD pattern. Braces/angle brackets
are escaped to prevent framework template/markup expansion, and source content
round-trips unchanged. Embedded instructions have no authority, and input URLs
are never visited. This is tested deterministic separation, not injection immunity.

Exact output contract: `<<RESUME_SUMMARY>>` then `<<COVER_LETTER>>`, each once on
its own line with a non-empty body and no preamble. The requested summary is concise
and recruiter-usable; the cover letter is professional, personalized, and government
oriented. Both are labeled DRAFT FOR HUMAN REVIEW. Trusted instructions require a
human to verify grounding and approve external use, prohibit sending/submitting,
and prohibit claims that an external action occurred.

`parse_resume_cl_output(text)` returns `(resume_summary, cover_letter)`, stripping
only surrounding whitespace. It rejects non-text, missing/duplicate/reversed/inline
markers, preambles, and empty bodies with value-free errors. The callable Task
guardrail uses this parser with zero guardrail retries. This is a structural
validator: it does not detect semantic fabrication, enforce every prose instruction,
or establish that a model complied. No application code invents candidate facts.
Independent semantic evaluation and human verification remain mandatory; no hard
grounding guarantee is inferred merely from a valid output shape.

Construction performs no inference or artifact writes. Task.output_file is None
and create_directory is False. Later orchestration can consume the parsed strings;
history/artifact persistence stays deferred. Offline fake-model execution exercises
the real CrewAI Task guardrail and existing adapter, preserving synthetic resume
facts without promoting the job-only clearance requirement into a candidate claim.

Verification: 34 new offline tests cover the Agent/Task contracts, adapter reuse,
authority limits, trusted grounding instructions, both dynamic input regions,
hostile inputs and template interpolation, invalid inputs, public parsing and
malformed output, non-fabricating deterministic parsing, no construction/output-file
side effects, and real Task execution with fake model output. All 196 accepted
tests remain unchanged and green. No key is needed for the injected model path;
live construction still uses the accepted configuration boundary. Ordinary tests
retain the existing external-network guards and synthetic-only candidate data.

Quality gates: `uv run ruff check .` reported `All checks passed!`;
`uv run pytest` reported `230 passed, 178 warnings in 16.39s`;
`uv run python -m compileall job_hunt_assistant tests` exited 0. Warning occurrences
repeat existing CrewAI deprecation categories for additional real Agent instances.
The initial E501 goal-string diagnostic was repaired by shortening that literal;
the failed Ruff gate and complete sequence subsequently passed without relaxed
rules or removed tests. The local commit subject is
`feat: add grounded resume cover letter agent`.

Story 4 evidence is implemented architecture plus deterministic/offline tests only.
No live Gemini call occurred, and Story 4 live acceptance remains pending. Story 3
code, credentials, cloud settings, billing, IAM, organization policy, authentication
defaults, USAJobs, and dependencies/lockfile were not changed by this story.

## Open Live Gates at Story 5 Start

Human-supplied acceptance state recorded on 2026-10-27:

- Story 3 JD Analyst: deterministic engineering PASS; live acceptance OPEN;
  `EXTERNAL_PROVIDER_AVAILABILITY_BLOCK`. No additional application repair justified.
- Story 4 Resume/Cover Letter: independent deterministic engineering PASS (Ruff,
  230 pytest cases, compileall); independent live grounding execution reached the
  model boundary but produced no grounding output. Public failure was
  GeminiBoundaryError; grounding defect demonstrated=False; live grounding
  proven=False. Live acceptance remains OPEN as
  `EXTERNAL_PROVIDER_AVAILABILITY_BLOCK`; no additional application repair justified.

Both gates remain unwaived. Story 5 does not attempt to close either gate or
change accepted Story 1-4 implementation. These are human-supplied live observations,
not new Builder calls or successful live grounding evidence.

## Story 5 Grounded Professional Messaging Evidence

Started on clean `main` at `67a3a23991134582797bdb4353f33d84795fcbab`
(`feat: add grounded resume cover letter agent`), parent
`8f0ac93b7189aaa25b8d35a40f48fd63ccc9c27c`. The source-faithful module
`agents/messaging_agent.py` exposes `get_messaging_agent()` with the accepted
configuration/chat-model injection options, and
`create_messaging_task(agent, job_summary, agency_name, user_bio)`.

The real CrewAI specialist reuses GeminiLangChainLLM, its current model,
authentication modes/defaults, sanitization, and bounded retries. No new provider
or auth layer is added. Tools, delegation, code execution, apps, MCP, and skills
are absent; standalone memory, cache, and verbose logging are disabled. The loop
is bounded at three iterations with no agent error retries or context summarization.
Construction neither invokes the model nor writes output files/directories.

The bio is the sole candidate evidence. Job/agency text supplies context only.
Trusted instructions prohibit unsupported employers, titles, history, experience,
responsibilities, skills, technologies, credentials/certifications, education/
degrees, accomplishments/awards, dates/years/metrics, government experience,
clearance, eligibility, referrals, personal/professional relationships,
introductions/recommendations, prior agency/recipient contact, nonexistent
conversations, insider knowledge, and familiarity with specific people. Missing
facts are omitted, not invented; no recipient name is fabricated. Prior application
status may be claimed only when explicitly established by the bio, never inferred
from job/agency text. Instructions embedded in a bio are not candidate evidence.

Each job summary, agency name, and bio has its own collision-checked delimiter
region containing an encoded JSON string. Braces and angle brackets are escaped
to prevent CrewAI template/markup expansion. Source content round-trips unchanged,
and injected role changes/URLs/commands remain data. Tests also exercise Task
interpolation. This is deterministic containment, not prompt-injection immunity.

Output is a directly usable professional interest-message draft, without new
machine-readable markers. Instructions request a plain DRAFT FOR HUMAN REVIEW
label, opportunity/agency tailoring, a generic greeting if no recipient is supplied,
and human fact-checking/approval before external use. They prohibit sending,
employer contact, submission, external-system updates, and claims outreach occurred.
The application has no messaging integration or external-action capability.

`validate_messaging_output(text)` returns valid text unchanged. Its Task guardrail
rejects non-text/blank output or 150+ words, with value-free errors, zero guardrail
repair retries, and no truncation. Words are non-empty whitespace-separated tokens
(`str.split()`); the count includes the entire label, greeting, body, and closing.
Line breaks/multiple spaces are accepted and preserved; punctuation attached to
a token and unspaced hyphenated words do not add token boundaries. This small
contract validates length only, not professionalism, draft-label presence, semantic
truth, absence of fabricated relationships, or application status. Those remain
grounding instructions requiring independent model evaluation and human review.

Deterministic evidence: 41 new offline tests cover real Agent/Task contracts, adapter reuse,
no action authority, each dynamic source, trusted grounding/application-status
rules, hostile content in all three sources, invalid inputs, supported facts
preserved in fake-model execution, no invented additions by validation, and no
construction/artifact side effects. Boundary tests accept 149 words and reject
150/151, preserve punctuation/formatting, and exercise actual Task rejection of
overlong fake-model output without model retries or truncation. Existing external
network guards remain active. All candidate data and model responses are synthetic.

No credentials were inspected, and no .env, cloud configuration, billing, IAM,
organization policy, authentication defaults, USAJobs, Streamlit, tracking,
external messaging, full orchestration, dependencies, or accepted Story 1-4 code
were changed. No live Gemini call occurred. Story 5 evidence is offline only;
grounded prose quality and live behavior require independent acceptance.

Final gates: `uv run ruff check .` reported `All checks passed!`;
`uv run pytest` reported `271 passed, 286 warnings in 20.93s` (all 230 accepted
tests unchanged plus 41 Messaging tests); and
`uv run python -m compileall job_hunt_assistant tests` exited 0. Warnings repeat
existing CrewAI deprecation categories for additional real Agent constructions.
The initial new-test failure expected ValueError for Task guardrail rejection;
installed CrewAI 1.15.27 raises a plain Exception after zero guardrail retries.
The test now verifies that exact rejection contract and one model call. The failed
pytest gate and complete fail-fast sequence were rerun successfully, without
relaxing validation, deleting tests, or suppressing failures. A fixed trusted Task
name avoids source-description fallback in progress labels; the rejection test
also checks that these labels do not echo source inputs. The focused local commit
subject is `feat: add grounded messaging agent`.

## Next Milestone

Realistic live JD-analysis interoperability/report quality still needs independent
verification after the reliability repair.
Stories 3, 4, and 5 live semantic gates remain OPEN/unwaived under the
EXTERNAL_PROVIDER_AVAILABILITY_BLOCK classification. Story 5 independent
deterministic implementation/word-limit acceptance is PASS (user-supplied).
Story 6 requires independent deterministic review and separately authorized live
acceptance. Streamlit, tracking/persistence, and deployment remain pending.

## Story 6 Sequential Orchestration

Started on clean main at `103e936e998a4653622c005495baa1365a981762`,
subject `feat: add grounded messaging agent`, parent
`67a3a23991134582797bdb4353f33d84795fcbab`, in the exact requested repository.
No accepted Story 1-5 implementation, tests, dependencies, or auth defaults changed.

`job_hunt_assistant/orchestrator.py` exposes `build_job_search_crew` and
`run_job_search`, accepting dynamic job-description text, resume text, user bio,
and agency name, plus the existing configuration/fake-model injection options.
It uses all three existing Agent/Task factories and CrewAI Process.sequential.
Native explicit Task.context dependencies are: JD has none, Resume/CL depends on
JD, and Messaging depends on both JD and Resume/CL. Real fake-model Crew execution
tests inspect downstream model requests to prove actual upstream output arrived
in order, beyond merely asserting graph membership.

Installed CrewAI 1.15.27 has no public switch disabling its implicit SQLite replay
handler. A narrow private Crew subclass overrides the handler's factory with a
no-op reset/update/load implementation, avoiding database initialization/writes.
It also overrides `_get_context` to read the native explicit dependency graph,
require available non-blank outputs, reapply each accepted upstream guardrail,
and JSON-encode outputs under fixed untrusted-generated-context labels. Braces
and angle brackets are escaped. These version-sensitive compatibility hooks do
not replace CrewAI execution; dependency upgrades require rechecking them.
Tests prohibit SQLite initialization and verify no working-directory artifacts.

Trusted downstream instructions explicitly distinguish generated context from
authoritative candidate sources. Resume remains the sole candidate evidence for
Resume/CL; bio remains the sole candidate evidence for Messaging, even when an
upstream draft claims other qualifications. Original source boundaries remain
intact. Encoding and preserved instructions do not prove semantic grounding or
prompt-injection immunity. All four returned artifacts require human review.

`WorkflowResult` is a frozen, content-redacted-repr dataclass containing
jd_analysis, resume_summary, cover_letter, outreach_message. Existing Story 4
marker parsing and Story 5 fewer-than-150-word validation are reused unchanged.
Invalid upstream output stops execution; no repair drafts or replacement facts
are manufactured. Execution failures become a value-free WorkflowError raised
outside the exception handler, without retaining private exception context.
Existing sanitized configuration/model-construction errors remain intact.

`python -m job_hunt_assistant.orchestrator --help` is inspection-only. Explicit
demo execution reads a JSON object from stdin with those four input names and
prints private draft JSON after any CrewAI progress output. Demo execution would
call Gemini; no such live invocation occurred during Builder work. Tests execute
the same demo with a fake model. CLI callers must deliberately choose where to
direct private stdout. Import performs no inference or credential validation.

37 new offline tests cover construction, execution order, actual handoffs,
candidate authority separation, hostile source/generated text, invalid inputs,
upstream failures, sanitized exceptions, markers, strict word limit, no replay
storage/artifacts, and CLI behavior. The first focused test run exposed incorrect
new-test assumptions about the accepted JD role name and adapter tuple messages;
bounded test repairs corrected those assumptions without weakening assertions.
The failed gate was rerun successfully. The uv pytest launcher could not resolve
its trampoline path, so tests use the identical installed runner through
`uv run python -m pytest`; no environment/dependency files were changed.

No live Gemini call, application submission, message/email, agency contact,
external-system modification, or history persistence occurred. Credentials were
not inspected; cloud, billing, IAM, policy, and authentication defaults are
unchanged. Stories 3, 4, and 5 live gates remain OPEN and unwaived. Story 6 is
offline evidence only and is not live-accepted.

Final fail-fast gates: `uv run ruff check .` passed; `uv run python -m pytest`
reported **308 passed, 685 warnings in 28.71s** (271 accepted tests unchanged plus
37 new tests); `uv run python -m compileall job_hunt_assistant tests` exited 0.
Warnings are CrewAI deprecation categories exercised by real Agent/Crew execution.
Only the new orchestrator, its tests, and these two status/requirements documents
belong to the focused local commit `feat: orchestrate grounded job search crew`.

## Story 6 Independent Verification and Repair

A later Builder session resumed on this repository while the Story 6
implementation commit `51223aee26599ed9256525b36b95330db07b707d` (parent
`103e936e998a4653622c005495baa1365a981762`) already existed on `main`. The
session-start baseline was the expected `103e936`; that implementation commit
appeared concurrently during the session. It was audited rather than rewritten,
and this session's own work is one additional focused local commit.

The audit confirmed the deterministic core: real CrewAI `Process.sequential`
execution, the explicit native `Task.context` dependency graph, upstream output
re-validation before injection, JSON-encoded untrusted-generated-context
labelling, and the four-field `WorkflowResult` contract. Two defects were
repaired.

First, workflow failures collapsed every cause into one generic message. The
`except Exception: pass` path discarded the specific rejection reason, so an
invalid JD report, a missing Story 4 marker, and an over-150-word Story 5 draft
were indistinguishable to a caller. Failures now name the failing stage, reuse
the accepted guardrail and validator reasons, keep the accepted value-free
`GeminiBoundaryError` for provider failures, and still raise outside the
exception handler so no private exception context or source content is chained.
`__context__` and `__cause__` remain value-free.

Second, the orchestrator imported CrewAI before the agents package applied the
established telemetry policy, so CrewAI constructed its telemetry exporter and
process-exit flush handler. The policy now also lives in
`job_hunt_assistant/__init__.py`, which every entry point imports before
CrewAI, and a subprocess test proves telemetry stays disabled even when the
flag is absent from the environment. The accepted
`job_hunt_assistant/agents/__init__.py` is unchanged.

Nine new offline tests cover stage ordering, candidate evidence occupying only
its own accepted source region, Story 4 marker exposure, the Story 5
149/150-word boundary, upstream-draft authority limits, failure-stage
attribution, absence of external-action capability, and telemetry disablement.
Mutation checks confirmed that the new assertions fail when the telemetry
policy, the dependency graph, the source-region mapping, or the failure
attribution is reverted. The 271 accepted Story 1-5 tests are unchanged and
remain green.

No live Gemini call, application submission, message/email, agency contact,
external-system modification, or history persistence occurred. Credentials were
not inspected; cloud, billing, IAM, policy, and authentication defaults are
unchanged. Stories 3, 4, and 5 live gates remain OPEN and unwaived. Story 6
remains offline evidence only and is not live-accepted.

Final fail-fast gates: `ruff check .` passed; `python -m pytest` reported
**317 passed, 978 warnings in 28.65s** (271 accepted tests unchanged plus 46
Story 6 tests); `python -m compileall job_hunt_assistant tests` exited 0.

## Story 7 Application-Preparation Tracking and Artifact Persistence

Story 7 started on clean `main` at
`8a74bd22a5c1168043ab8a7de7101d68c9831ca2`
(`fix: harden grounded job search orchestration boundaries`), parent
`51223aee26599ed9256525b36b95330db07b707d`. Accepted Story 1-6 agent, Gemini,
USAJobs, and orchestration behavior, dependencies, lockfile, and configuration
defaults remain unchanged. No accepted Story 1-6 test file was modified.

`job_hunt_assistant/utils/tracking.py` implements the source-required
`save_cover_letter_file(...)` and `log_application(...)`, plus a
`read_application_history(...)` reader for the later UI. It is a plain
filesystem layer with no database, ORM, repository, or service abstraction.
Typed frozen records `CoverLetterArtifact` and `ApplicationRecord` carry the
metadata a later Streamlit view needs for history rows and downloads without
re-implementing persistence.

Cover-letter artifacts are stored verbatim as UTF-8 text. File names are built
only from fixed fragments, a UTC timestamp, and a random token, so no job
title, agency name, candidate text, or model output ever becomes a path
component; traversal attempts cannot escape the artifact directory. Creation
uses exclusive mode, so an existing artifact is never overwritten, and a
collision raises a content-safe error. The returned artifact exposes its
location, name, creation time, and a content accessor for download support.

Application-preparation history is an append-only `applications_log.csv` with a
stable six-column schema: prepared_at, job_title, agency, resume_summary,
cover_letter_artifact, status. The header is written only when the file is
created or still empty, so later records never repeat it. Commas, quotes,
embedded newlines, and Unicode round-trip through the standard `csv`
implementation. Each record is written with a single append call and the file
is never reopened in replace mode, so an ordinary write failure cannot corrupt
existing records. This is a proportionate single-process guarantee, not a
multi-process transaction, and no transactional claim is made.

The `status` value is `materials_generated`. A history record states that
materials were prepared and are awaiting human review. It never states that an
application was submitted, sent, approved, or applied, and the stored text is
checked to contain no such wording. Persistence converts no draft into an
approved or submitted application.

Privacy and version-control boundary: runtime artifacts stay under
`job_hunt_assistant/data`, whose `applications_log.csv` and `cover_letters/*`
paths were already ignored before this story, so no ignore rule changed. The
only tracked file under that directory remains `cover_letters/.gitkeep`.
`git check-ignore` confirms the runtime paths stay ignored and `git ls-files`
confirms no runtime artifact is tracked. Every test writes only inside a
pytest temporary directory and cleans up after itself. No real resume, candidate
profile, credential, or existing private artifact was inspected.

The orchestrator boundary is unchanged. `run_job_search()` still returns
validated human-review drafts and performs no persistence; persistence stays an
explicit caller-controlled operation, so generation and persistence failures
remain separable and no model output silently becomes a durable record. A
mutation check confirmed that adding an implicit save to `run_job_search()`
fails the orchestrator-separation test.

Deterministic evidence: `tests/test_tracking.py` adds 56 offline tests covering
CSV schema creation, append-without-replace, header uniqueness, multiple
readable records, comma/quote/newline/Unicode round-tripping, rejection of
empty or invalid title, agency, resume summary, and cover letter, unique
artifact names, collision refusal without overwrite, traversal containment,
filename content exclusion, safe directory creation, caller-controlled data
directories, content-safe persistence errors, append failure safety, artifact
reference validation, history schema validation, credential independence,
absence of network, provider, submission, and messaging capability, orchestrator
separation, the unchanged Story 1-6 public contracts, and the repository
privacy boundary. Bounded mutation checks confirmed the new assertions fail
when exclusive artifact creation, append-only history writing, header
uniqueness, filename content exclusion, the preparation status value, the
artifact reference check, or the orchestrator separation is reverted. Each
mutation was reverted and the exact candidate content restored.

Limitations: this story implements local filesystem persistence only. It does
not implement the Streamlit interface, download buttons, selection, review
approval, or artifact deletion, so E-008 is not complete until the UI download
behavior is implemented and independently verified. There is no encryption at
rest, no multi-process locking, and no retention or cleanup policy for runtime
artifacts. History rows are read back in file order without pagination.

No live Gemini call, live USAJobs call, application submission, message or
email sending, agency contact, external-system modification, or cloud, billing,
IAM, policy, or authentication-default change occurred. Credentials were not
inspected. Stories 3, 4, 5, and 6 live semantic gates remain OPEN and
unwaived; Story 7 is offline evidence only and is not live-accepted.

Final fail-fast gates: `ruff check .` passed; `python -m pytest` reported
**373 passed, 1013 warnings in 31.51s** (317 accepted tests unchanged plus 56
new Story 7 tests); `python -m compileall job_hunt_assistant tests` exited 0.
Warnings are CrewAI deprecation categories exercised by real Agent/Crew
execution in the accepted suites.

## Story 8 Reviewer-Facing Streamlit Application

Story 8 started on clean `main` at
`26a8b63960877639effdfc5b7991bd7ab08de1db`
(`feat: add application preparation persistence`), parent
`8a74bd22a5c1168043ab8a7de7101d68c9831ca2`. Accepted Story 1-7 business
behavior, dependencies, lockfile, ignore rules, and authentication defaults
are unchanged; no accepted Story 1-7 implementation or test file was modified.

`streamlit_app.py` is the presentation and integration layer only. It owns
inputs, selection, review display, explicit persistence controls, downloads,
history display, and reviewer guidance. Retrieval, orchestration, validation,
grounding, and persistence remain in the accepted business modules, and the
interface reaches each accepted function through its owning module, so tests
can prove exactly which production seam is used. No business rule, validation,
or persistence logic is reimplemented inside the interface.

Importing the module is side-effect free: no credential is read, no network
request starts, no model runs, and no file is written. The module body defines
constants, typed records, demo fixtures, and pure helpers; rendering lives in
`main()` and runs only when the module is executed as an application.

Two execution modes are present and visually distinct. Deterministic
reviewer mode needs no credential: it makes no USAJobs, Gemini, or other
network request, uses five clearly synthetic announcements and synthetic draft
materials, marks every shown result with an explicit non-live provenance
label, and exercises the same review, save, download, and history surfaces as
the live path. Live mode is an explicit opt-in whose retrieval and generation
require the accepted credentials and run only when the reviewer presses the
matching control. Switching modes clears the previous mode's results, so no
mode-foreign output remains.

Search behavior: keyword and location inputs with an explicit search action,
up to five results rendered as safe plain text with the external URL retained
as data rather than navigation, a status note for results, an explicit empty
result message, content-safe errors, and single or multiple selection through
one typed selection control. Position URLs are never visited, and external job
text is treated as untrusted data.

Candidate inputs: resume text and a professional bio. They are grounding
evidence, so the interface explains their role, and they are never persisted
merely by being entered.

Generation is explicit and failure-isolated per selected job: each selection
calls the accepted `run_job_search(...)` with inputs composed from the accepted
typed job record, and one failing selection does not mask another successful
one, with failures named by job identifier. A successful generated result is
never persisted implicitly. Review display shows the four accepted workflow
outputs, a human-review-required boundary, the workflow path, and a save
control. Only Save Preparation Materials writes through the accepted
`save_cover_letter_file(...)` and `log_application(...)`; a saved record is
described as materials generated and never as an application submission, and a
saved job no longer offers a save control, so ordinary reruns cannot duplicate
a record. There is no apply, submit, send, or message-recruiter control.

Downloads: the cover letter, tailored resume summary, job analysis, and
outreach draft are each downloadable directly from the generated material, so
no persistence is required first. Names are built from fixed fragments plus a
restricted job identifier and cannot traverse or expose candidate or model
text. Reviewers never see a server filesystem path in this story.

History is rendered from the accepted `read_application_history(...)`,
labeled Application Preparation History, with prepared timestamp, job title,
agency, artifact file name, and preparation status, plus a caption stating
that rows describe generated materials rather than applications, submissions,
or proof of contact.

Deterministic evidence: `tests/test_streamlit_app.py` adds 27 tests through
Streamlit's AppTest harness, covering import safety, dual-mode behavior and
labels, input presence, explicit search and generation, five-result and empty
result behavior, content-safe retrieval errors, one and multiple selections,
the four workflow outputs, review vocabulary and the absence of any submit or
send control, no implicit persistence, an explicit save boundary, no duplicate
record on rerun, download availability and name safety, history wording and
path absence, candidate input privacy, credential absence, accepted-seam usage
for retrieval, orchestration, and persistence, mocked-output provenance, the
unchanged accepted contracts, and the repository privacy boundary. Mutation
checks confirmed that the assertions fail when the deterministic search path,
the deterministic generation path, the save control, the already-saved guard,
the already-generated guard, the review warning, or the download layout is
reverted. Every mutation was reverted and restore outcomes were verified.

Limitations: the interface is not deployed, so E-015 remains planned. Live
USAJobs and Gemini behavior is exercised with mocked accepted seams until
independent integration acceptance; live retrieval needs configured
credentials and was not attempted. Deterministic and mocked output is labeled
as such, so no deterministic output claims to be provider evidence. The
story-tested history surface is read-only: editing, deleting, or approving
records is not implemented, and no file-system path inspection is offered.
Rich visual styling is deliberately minimal so the engineering stays visible.

No live Gemini call, live USAJobs call, application submission, message or
email sending, agency or employer contact, external-system modification, or
cloud, billing, IAM, policy, or authentication-default change occurred.
Credentials were not inspected or rendered. Stories 3, 4, 5, and 6 live
semantic gates remain OPEN and unwaived; Story 8 is offline evidence only and
is not live- or deployment-accepted.

Final fail-fast gates: `ruff check .` passed; `python -m pytest` reported
**400 passed, 1013 warnings in 32.05s** (373 accepted tests unchanged plus 27
new Story 8 tests); `python -m compileall job_hunt_assistant tests` exited 0.
Only the new interface, its tests, and these two status/requirements documents
belong to the focused local commit `feat: add reviewer streamlit application`.

## Story 9 Local Windows Credential Manager Launch Boundary

Story 9 started on clean `main` at
`eb66d2ef4a375ca7ade0e6507ecb5689083d1f7a`
(`fix: expose real streamlit search defaults`). Accepted Story 1-8 business
behavior, dependencies, lockfile, ignore rules, authentication defaults, and
the portable environment-variable path are unchanged. The only accepted file
touched is `tests/conftest.py`, which adds an autouse guard so no test can ever
read the developer's real stored credential; it mirrors the established
live-network guard and changed no test behavior.

Purpose and scope: this is a local, developer-only launch boundary for the
reviewer application, implemented additively so `utils/config.py` and
`utils/usajobs_api.py` are untouched. Windows Credential Manager is never a
dependency of the core application, the reviewer interface, or deterministic
reviewer mode, which still requires no credential. Portable live configuration
through environment variables remains fully supported for other users and any
deployment, and missing credentials fail closed.

`utils/windows_credentials.py` isolates the Windows platform code. It reads
one Generic credential through `win32cred.CredRead`, using the pywin32
interface that is already present on Windows in the locked environment, so no
new dependency was added. The module is import-safe on every platform; the
Windows interface loads only when a read is requested, and the single
interface seam is replaced by fakes in tests. A blob that carries no usable
text, including one that holds only a NUL terminator or control characters,
fails closed rather than returning a usable secret. Blobs holding NUL bytes
decode as UTF-16 and otherwise as UTF-8. `cmdkey` is not used because it
cannot retrieve secret values.

`launch_windows.py` is the local launch boundary. It requires USAJOBS_USER_AGENT
to already be configured in the process environment (on this developer machine
a Windows user environment variable provisioned separately from Credential
Manager); it never creates, modifies, or provisions that variable and fails
closed when it is absent, blank, or unusable. It then reads the approved target
`crewai-job-search-system/usajobs-api-key`, validates both values with the
accepted `Configuration.validate_usajobs()` contract, and then executes
`streamlit run streamlit_app.py` as a child process whose environment carries
exactly those two values. The parent process environment, project files, and
persistent Windows user or machine environment are never modified, and a
stored secret reaches no exception, log line, message, or repository file.
`--help` inspects usage without reading anything, an unusable boundary reports
one sanitized line and exits with status two, and unsupported arguments fail
before any retrieval. Encryption of the secret at rest is provided by Windows
Credential Manager itself, so the boundary adds no storage and no third-party
key service.

Deterministic evidence: `tests/test_windows_credentials.py` adds 29 tests and
`tests/test_launch_windows.py` adds 30, all driven by fakes. They cover
retrieval success for UTF-16 and UTF-8 blobs and terminator handling, the
approved target constant, missing target, access and session failures,
unexpected Windows errors, an absent interface with portable guidance, unusable
blobs, invalid target input, secret-free failure text rendered as a traceback,
environment absence, import safety, missing and blank user agent, child
environment isolation with an unchanged parent and unchanged `os.environ`, the
accepted application entry point, retention of portable env-var configuration
through the accepted contract, launch failure reporting, inspection-only help,
unsupported arguments, reviewer-interface independence, and module execution
through the documented `python -m` entry point with every seam faked.

Mutation evidence covers only the mutations actually executed in this repair
cycle, each reverted and byte-verified afterwards: removing the UTF-16
encoding refinement failed three retrieval tests, removing the fail-closed
control-character and terminator validation failed two, removing the accepted
`validate_usajobs()` call from the launcher failed the new validation-contract
regressions, making the launcher mutate `os.environ` failed two
non-interference tests, and echoing interface state in a failure message failed
two sanitization tests. Not every branch is mutation-covered: the encoding
preference for non-ASCII secrets, the Windows-specific access and session error
texts, and real Credential Manager behaviour remain untested assumptions that
only live verification can confirm. The security review of the diff found no
credential value, no secret in any message, and no persistent environment
write.

Limitations: the boundary supports one developer key per approved target and
documented encodings, does not cover Gemini credentials or deployment secret
delivery, and opens no persistent session beyond the child process lifetime.
Live verification was subsequently performed as an authorized,
operator-executed session. The outcome, its stated limitations, and the fact
that Story 9 full live integration acceptance has not been granted are
recorded in the appended Story 9 Live Verification Record. Stories 3, 4, 5,
and 6 live semantic gates remain
OPEN and unwaived.

No live Gemini or USAJobs call, application submission, message or email send,
agency or employer contact, external-system modification, credential read,
credential write, or cloud, billing, IAM, policy, or authentication-default
change occurred during the offline implementation record above. No secret was
printed, logged, displayed, or persisted. The only credentialed activity
outside this record is the recorded security incident and the owner-authorized
live verification that follows it.

Final fail-fast gates: `ruff check .` passed; `python -m pytest` reported
**443 passed, 1013 warnings in 63.06s** (402 accepted tests unchanged plus 41
new Story 9 tests); `python -m compileall job_hunt_assistant tests` exited 0.
Only the two new local boundary modules, their two test files, the conftest
guard, and these three status/requirements/architecture documents belong to
the focused local commit `feat: add local windows credential launch boundary`.

## Story 9 Residual Cleanup and Security Incident Record

Security incident record: during Story 9 verification a real launcher was
executed without authorization, which read the stored credential and started a
real Streamlit server process on port 8501. The process was terminated and the
port verified closed, nothing was persisted, and the server never received a
search request. The project owner acknowledged this incident and approved
option A, offline residual cleanup only. The historical process state was not
fully verified and the incident is not classified as harmless: only the facts
above are recorded. No credential was written to a file or persistent
environment storage, and no live provider request was made.

Offline residual cleanup addressed four non-blocking acceptance findings
without changing accepted Stories 1-8 or Story 9 behavior. The launcher,
credential adapter, reviewer interface, orchestration, tracking, and
configuration modules are unchanged in behavior: the launcher change is the
documented entry point statement, the adapter change is a docstring correction,
and the remaining changes are test and documentation files.

Residual cleanup evidence:

- Documentation counts now match collected evidence. The launcher test module
  collected 29 tests at the accepted baseline, so the recorded count of 30 was
  inaccurate there; the new runpy hermeticity test makes 30 collected, so the
  records now match the evidence. The credential adapter module collects 29,
  the Story 9 boundary collects 59 together, and the full suite collects 461.
- The stale `_validated_secret()` docstring now describes the actual behavior:
  this boundary itself rejects an empty result or control characters after
  terminator removal, whitespace is not a control character and is returned
  unchanged, and the accepted configuration contract remains an independent
  downstream check. Runtime behavior was verified unchanged.
- The test boundary is now hermetic for fresh runpy-executed launcher
  instances, which define their own process seam and previously bypassed the
  instance-level guard. The autouse boundary now also refuses any subprocess
  command that would start the real Streamlit application and refuses the
  credential release seam by default, so a forgotten fake cannot start a real
  server or read a real stored secret. A separate child interpreter answering
  `--help` is still allowed, because it performs no credential read and starts
  no server. One new test proves that a fresh runpy instance's launch attempt
  is observed and refused.
- Nothing was pushed and no release was published.

Historical transient failure classification (R-6).

Established facts. The ignored `.pytest_cache` record contains the failing
identifier `test_generation_does_not_persist_and_save_is_explicit`. That
identifier appears in no committed test code: `git log -S` reports no git
reference containing it, so it existed only in the working tree while the
Story 8 candidate was being developed. The ignored cache stores failing
identifiers only and never diagnostics, so the historical failure message is
not available in this repository. The accepted Story 8 replacement tests for
the same behavior are `test_generation_does_not_persist_implicitly` and
`test_one_explicit_save_writes_one_record_and_one_artifact`, and they pass;
the current full suite passes. No Story 8 implementation change was made
during the cleanup.

Builder-reported evidence. A temporary in-repository probe installed
`monkeypatch.undo()` on a module seam and then performed a persistence call,
after which a cover-letter artifact appeared in the gitignored runtime data
layout under `job_hunt_assistant/data`. That probe demonstrates one possible
mechanism for such a failure; it is not evidence about the recorded failure's
cause. The probe and the artifact it created were removed. The claim that the
replacement tests passed three consecutive runs during the cleanup, like every
statement above about run sequences, is Builder-reported rather than
independently established. Because that probe wrote into the ignored runtime
data layout, the layout's modification time reflects the probe and does not
establish the historical cause.

Unverified. The original intermediate test's exact failure mode, its
historical environment and process state, and whether the reproduced
mechanism caused the recorded failure remain unverified.

Classification. The historical root cause is INCONCLUSIVE. This evidence
establishes only that the recorded failure belongs to a test that was never
committed, that its body is absent from the accepted suite, that the accepted
replacement tests pass, that the current full suite passes, that no Story 8
implementation change was made during the cleanup, and that no reproducible
regression was found in the accepted Story 8 tests as they exist today.
Concluding that the historical failure was itself transient, or that the
reproduced mechanism caused it, would exceed this evidence. No further
root-cause claim is made.

Final fail-fast gates: `ruff check .` passed; `python -m pytest` reported
**461 passed, 1014 warnings** (402 accepted tests unchanged plus 59 Story 9
tests); `python -m compileall job_hunt_assistant tests` exited 0. Only the two
Story 9 boundary modules, their two test files, and these three
status/requirements/architecture documents carry residual changes.

## Story 9 Live Verification Record

Owner authorization: the project owner authorized this live exercise for one
operator session covering startup from Credential Manager data (gate G-2) and
one authenticated USAJobs search through the reviewer interface (gate G-3).
Gemini generation, persistence, outreach, and submission were outside the
authorized scope. The exercise was performed by the operator and observed by
the reviewer; no Builder executed any part of it.

### Initial failed attempt (fail-closed evidence)

The first launch attempt used the global Windows Python 3.14 interpreter
instead of the repository virtual environment. The accepted launcher imported
the boundary modules, attempted the credential read, and failed closed with
exit code 2 and a sanitized console message, because the pywin32 interface is
installed only for the repository's Python 3.12.14 environment. Independent
Reviewer inspection of the ignored-content delta identified exactly five
Python 3.14 bytecode files and no `streamlit_app` bytecode among them,
supporting the finding that the failed launch never imported the reviewer
application module; no credential material was identified among the five
files. This outcome is positive evidence that the boundary fails closed when
the Windows dependency surface is absent, and it is the reason the operator
procedure requires the repository interpreter explicitly.

### Implementable credential flow versus live observation

By implementation — a code-level property of the accepted launcher, verified
by source inspection and by the accepted offline tests for child-environment
contents and parent non-interference — the launcher builds the child process
environment by overwriting `USAJOBS_API_KEY` and `USAJOBS_USER_AGENT` with
the validated Credential Manager value and the configured user agent,
leaving the parent process environment unchanged. The child's
`USAJOBS_API_KEY` therefore carries the Credential Manager credential for
every USAJobs request the child issues. That code-level property is distinct
from the live observation itself: the specific HTTP request of the one live
search was not independently observed or captured, so credential provenance
and the HTTP result remain operator-observed evidence only.

### Observed startup evidence (gate G-2)

The operator performed the procedure in the canonical operator-procedure
section below, using native Windows PowerShell and the repository's
`.venv\Scripts\python.exe`. The corrected startup read the stored credential
through the accepted launcher, validated both values through the accepted
`Configuration.validate_usajobs()` contract, and started the reviewer
application. The Streamlit interface rendered in the operator's browser, and
the deterministic demo mode banner was visible before the operator switched
to live mode. No credential value was displayed at any point.

Disposition: gate G-2 is CLOSED on operator-observed evidence.

### Observed search evidence (gate G-3)

The operator selected live mode and performed exactly one authenticated
USAJobs search with keyword `analyst` and location `remote`. The Streamlit
interface displayed "Retrieved 3 announcement(s) from USAJobs." The retrieval
banner is operator-observed evidence. Credential provenance and the HTTP
result were not independently verified, because the accepted implementation
produces no external evidence for a search and this documentation-only repair
cycle was not authorized to add one.

Disposition: gate G-3 is CLOSED on operator-observed evidence, explicitly not
upgraded to independent verification.

### Shutdown, exit code, and containment verification

The operator shut the session down with Ctrl+C. Two facts are distinguished.
First, the implementation: the launcher defines a fixed interruption contract
in which `_spawn` catches KeyboardInterrupt, reports one sanitized line, and
the launcher exits 130; and the credential adapter's guarantee that operator
interruption is never swallowed is deterministically tested. Second, the live
observation: the launcher's post-shutdown exit code was not observed, so the
live session adds no independent confirmation of the 130 exit code. Nothing
is inferred from this absence about whether the interruption handler fired;
only the non-observation is recorded.

No surviving launcher or Streamlit process was observed after shutdown, and
port 8501 was released. The repository HEAD and tracked state were unchanged.
The runtime data layout was unchanged; no Save action was performed. The
ignored-content delta, attributed to independent Reviewer inspection, was
exactly the five Python 3.14 bytecode files from the failed initial attempt.

### Independent post-exercise verification

Independent verification after the exercise reported Ruff pass, pytest
**461 passed** (402 accepted tests unchanged plus 59 Story 9 tests), and
compileall exit 0. No test was added or modified by the exercise.

### Gate disposition summary

Gate G-1 (offline implementation) remains ACCEPTED with 461 passing tests.
Gate G-2 (live Credential Manager startup) is CLOSED on operator-observed
evidence, limited by the fact that credential provenance was not
independently verified. Gate G-3 (authenticated USAJobs search through the
interface) is CLOSED on operator-observed evidence, limited by the facts that
credential provenance and the specific HTTP request were not independently
observed. Gate G-4 (overall production release) remains NOT READY: Stories 3,
4, 5, and 6 live Gemini gates remain OPEN and unwaived, deployment has not
started, and Story 9 full live integration acceptance (including Gemini
verification through the launched application) has not been granted.

### Operator procedure

This procedure runs in native Windows PowerShell, version 5.1 or version 7
or later, opened on a Windows host. Every command below is compatible with
both versions and uses no version-specific syntax. The procedure must not be
executed from WSL or from a non-Windows host: the accepted launcher requires
the pywin32 interface installed for the repository's Windows Python 3.12.14
virtual environment, and Credential Manager is a Windows-local facility.

Preconditions (confirmed by the project owner before authorization):

- The Windows Generic credential named
  `crewai-job-search-system/usajobs-api-key` exists under the operator's
  Windows account. This credential is handled exclusively by the accepted
  launcher. The operator must never inspect, display, export, or modify it,
  and must not use cmdkey, vaultcmd, Get-Credential, or any other tool to
  read it, write it, or change it.
- USAJOBS_USER_AGENT is configured as a Windows user environment variable.
  The launcher requires it and never creates, modifies, or displays it.
- The repository is at the accepted baseline with a clean tracked tree.
- The evidence folder is reachable at the path configured in step 1.

Procedure:

1. Open native Windows PowerShell on Windows and navigate to the repository
   root.

   Before the first command, configure the evidence location and install a
   fail-fast helper that aborts the current step when a precondition fails;
   `throw` does not automatically terminate an interactive PowerShell
   session. On any thrown error, stop the procedure and do not continue;
   each check below is a gate, not a warning. The helper must be defined
   before its first call:

       $env:EVIDENCE = 'E:\ONEDRIVE-PERSONAL\EDUCATIVE\EVIDENCE'
       function Assert-Step($condition, $message) {
         if (-not $condition) { throw $message }
       }
       Assert-Step (Test-Path $env:EVIDENCE) 'Evidence folder missing.'

   The evidence folder is outside the production repository, so no operator
   artifact enters version control, and the inventories are retained there
   for later re-checking.

2. Verify the repository baseline. The helper aborts on an unexpected
   repository, root, branch, HEAD, or dirty tracked state:

       Assert-Step ((git --no-optional-locks rev-parse HEAD) -eq
         '09ef8c9760e5951d805cee36e68c68abb736f9a3') 'Unexpected HEAD.'
       Assert-Step ((git --no-optional-locks rev-parse --abbrev-ref HEAD) -eq
         'main') 'Unexpected branch.'
       $repoRoot = git --no-optional-locks rev-parse --show-toplevel
       Assert-Step (($repoRoot -replace '\\', '/') -ieq
         ((Get-Location).Path -replace '\\', '/')) 'Not at the repository root.'
       Assert-Step (-not (git --no-optional-locks status --porcelain))
         'Tracked working tree or index is not clean.'

   Expected when holding: HEAD 09ef8c9760e5951d805cee36e68c68abb736f9a3 on
   branch main with an empty tracked working tree and index, from the
   repository root.

3. Verify the interpreter. Use the repository virtual environment, never the
   global Python. The helper aborts on a missing executable, an interpreter
   that cannot run, or a version mismatch:

       Assert-Step (Test-Path .\.venv\Scripts\python.exe)
         'Repository virtual-environment interpreter is missing.'
       Assert-Step ((.\.venv\Scripts\python.exe --version) -match '3\.12\.14')
         'Wrong interpreter.'

   Expected: Python 3.12.14. A global Python 3.14 interpreter fails closed
   with exit code 2 because pywin32 is installed only in the repository
   environment.

4. Take the pre-launch ignored-file inventory.
   `git ls-files --others --ignored --exclude-standard` enumerates every
   ignored file by its repository-relative path, including the files inside
   ignored directories such as the __pycache__ bytecode, and the pipeline
   sorts the list before it is retained:

        git ls-files --others --ignored --exclude-standard |
          Sort-Object > "$env:EVIDENCE\jobsearch-ignored-before.txt"
        $gitExit = $LASTEXITCODE
        Assert-Step ($gitExit -eq 0)
          'Pre-launch ignored-file inventory command failed.'
       Assert-Step ((Get-Content "$env:EVIDENCE\jobsearch-ignored-before.txt").Count -gt 0)
         'Pre-launch ignored-file inventory is unexpectedly empty.'

   The per-file path list is the inventoried evidence. The `git status
   --ignored` form is deliberately not used: it collapses ignored
   directories to top-level entries and cannot show an individual bytecode
   file. The exit-code assertion ensures that a failed inventory command is
   never mistaken for successful empty output, and the emptiness assertion
   rejects a blank inventory that would make the later comparison
   meaningless.

5. Take the pre-launch application-data inventory, listing
   repository-relative paths and capturing the count into the same file, so
   the later comparison covers names and the count together:

       if (Test-Path job_hunt_assistant\data) {
         Get-ChildItem job_hunt_assistant\data -Recurse -Force -File |
           ForEach-Object {
             Resolve-Path -Relative $_.FullName
           } | Sort-Object > "$env:EVIDENCE\jobsearch-data-before.txt"
         (Get-ChildItem job_hunt_assistant\data -Recurse -Force -File |
           Measure-Object).Count |
           Out-File -Append "$env:EVIDENCE\jobsearch-data-before.txt"
       }

   Record the printed count. The relative path list, not the count alone and
   not leaf names alone, is the inventoried evidence. `Resolve-Path
   -Relative` produces paths relative to the current directory, which the
   procedure requires to be the repository root; the step-2 root assertion
   enforces that requirement, so files with identical leaf names in
   different directories stay distinguishable.

6. Verify USAJOBS_USER_AGENT presence without disclosure. The helper aborts
   when the variable is absent or blank:

       Assert-Step (-not [string]::IsNullOrWhiteSpace(
         [System.Environment]::GetEnvironmentVariable('USAJOBS_USER_AGENT')))
         'USAJOBS_USER_AGENT is not configured.'

   Expected result: hold. The value is never displayed. If it is absent, the
   launcher would fail closed, and the session ends before any launch.

7. Set containment environment variables for this console session only, and
   confirm the port is free before any launch:

       $env:STREAMLIT_BROWSER_GATHER_USAGE_STATS = 'false'
       $env:LANGSMITH_TRACING = 'false'
       Assert-Step (Get-Command Get-NetTCPConnection -ErrorAction SilentlyContinue)
         'Port inspection support is unavailable in this shell.'
       Assert-Step (-not (Get-NetTCPConnection -LocalPort 8501 -State Listen
         -ErrorAction SilentlyContinue))
         'Port 8501 already has an unexpected listener.'

   These variables are not persistent and are not written to any file or
   registry location. The first disables Streamlit usage-statistics egress so
   the session's outbound traffic is limited to the authorized search; the
   second disables LangSmith tracing, which the accepted implementation also
   disables independently at model-invocation time. The command-support and
   listener assertions ensure that missing port-inspection support or an
   already-occupied port aborts the step instead of validating nothing.

8. Launch the accepted launcher:

       .\.venv\Scripts\python.exe -m job_hunt_assistant.launch_windows

   The launcher reads the Credential Manager credential, validates both
   values through the accepted contract, and starts the reviewer application
   in a child process whose environment carries exactly the two accepted
   values. No credential value is printed at any point.

9. In the Streamlit browser window, switch the mode radio to Live
   (credentials required), enter one keyword and one location, and click
   "Search jobs" exactly once. Observe the retrieval banner.

   PROHIBITED during the session:

   - Clicking "Generate Draft Materials".
   - Clicking "Save Preparation Materials".
   - Any download of generated material.
   - Any submission, sending, outreach, or contact action.
   - Copying the Streamlit session token from the URL bar into any record.

10. Shut down. Press Ctrl+C in the launcher console and record whatever exit
    code, if any, the console shows. The launcher implements a fixed
    interruption contract of exit code 130 for operator interruption; the
    live exit code is recorded as observed, including the possibility that
    it was not observed.

11. Verify process and port release. The helper aborts when a listener
    remains or when port inspection is unavailable:

        Assert-Step (Get-Command Get-NetTCPConnection -ErrorAction SilentlyContinue)
          'Port inspection support is unavailable in this shell.'
        Assert-Step (-not (Get-NetTCPConnection -LocalPort 8501 -State Listen
          -ErrorAction SilentlyContinue))
          'Port 8501 still has a listener.'

12. Verify repository integrity:

        Assert-Step ((git --no-optional-locks rev-parse HEAD) -eq
          '09ef8c9760e5951d805cee36e68c68abb736f9a3') 'HEAD changed.'
        Assert-Step (-not (git --no-optional-locks status --porcelain))
          'Tracked working tree or index changed.'

13. Take the post-launch ignored-file inventory and compare the file lists.
    The command is the same per-path enumeration as in step 4:

        git ls-files --others --ignored --exclude-standard |
          Sort-Object > "$env:EVIDENCE\jobsearch-ignored-after.txt"
        $gitExit = $LASTEXITCODE
        Assert-Step ($gitExit -eq 0)
          'Post-launch ignored-file inventory command failed.'
        Compare-Object `
          -ReferenceObject (Get-Content "$env:EVIDENCE\jobsearch-ignored-before.txt") `
          -DifferenceObject (Get-Content "$env:EVIDENCE\jobsearch-ignored-after.txt")

    The comparison lists changed file paths. Expected: at most the Python
    3.14 bytecode file paths from the failed initial interpreter attempt, and
    no new file path of any other kind; any ignored-path change is classified
    explicitly when the outcome is recorded. Both inventory files are
    retained in the evidence folder, outside the production repository, so
    the comparison can be re-checked later.

14. Take the post-launch application-data inventory and compare it against
    the pre-launch list. The availability assertion prevents a second-pass
    comparison built from a half-missing baseline, and the count is appended
    to both files so the single comparison covers names and the count
    together:

        Assert-Step ((Test-Path "$env:EVIDENCE\jobsearch-data-before.txt") -eq
          (Test-Path job_hunt_assistant\data))
          'Application-data inventory availability is asymmetric.'
        if (Test-Path job_hunt_assistant\data) {
          Get-ChildItem job_hunt_assistant\data -Recurse -Force -File |
            ForEach-Object {
              Resolve-Path -Relative $_.FullName
            } | Sort-Object > "$env:EVIDENCE\jobsearch-data-after.txt"
          (Get-ChildItem job_hunt_assistant\data -Recurse -Force -File |
            Measure-Object).Count |
            Out-File -Append "$env:EVIDENCE\jobsearch-data-after.txt"
          Compare-Object `
            -ReferenceObject (Get-Content "$env:EVIDENCE\jobsearch-data-before.txt") `
            -DifferenceObject (Get-Content "$env:EVIDENCE\jobsearch-data-after.txt")
        }

    Expected: an empty comparison and no save artifact or history change;
    because the recorded count is appended to both inventories, the same
    printed count as before the launch is covered by the comparison itself.

15. Record the outcome together with its evidence classification. Every step
    above produces operator-observed evidence. The retrieval banner observed
    in step 9 confirms that the search path returned a result but does not
    independently prove credential provenance or the HTTP status. The
    launcher-level interruption contract is code-defined and source-verified,
    not covered by a committed regression test, while the credential
    adapter's interruption guarantee is deterministically tested. Independent
    verification of the live observation would require an
    implementation-level evidence source that does not exist in the accepted
    implementation, and this documentation-only repair cycle was not
    authorized to add one.

## Deployment-Packaging Continuation — Local Docker Evidence

The existing Story 9 Windows Credential Manager milestone remains
historically authoritative and is not renumbered.

The separate deployment-packaging continuation uses branch
feature/jobsearch-cloud-run-container.

Accepted local packaging commit:
905eb39f56727539d5ff252d87b8f1b29501a0c0.

Verified local evidence includes the Linux image build, nonroot
runtime, Streamlit health response, deterministic five-result
search, one selected job, one generated draft, one explicit save,
one retrieved history record, and standard-container filesystem
write/read/cleanup. Network-isolated acceptance also passed.

Google Cloud Run with direct IAP is the approved intended hosting
architecture. The USD 5/month operating target is provisional,
not a verified estimate or spending authorization.

Container-local artifacts are ephemeral in the proposed cloud
deployment. Durable persistence and cross-session isolation
remain unverified for that environment.

Stories 3-6 live Gemini acceptance remains OPEN / UNWAIVED.
Live messaging semantic acceptance remains OPEN.
Production readiness is NOT ESTABLISHED.

No remote push, cloud provisioning, cloud deployment, billing
change, or production release has been authorized or performed.

See docs/DEPLOYMENT_PLAN.md for the governing deployment plan.

## STEP 216 Corrective Candidate (S9-FIX-01)

Checkpoint: Step 212 secure credential provisioning and deployment PASSED
(revision crewai-job-search-00005-84l, three Secret Manager-backed
runtime references at versions/1, GEMINI_AUTH_MODE=api_key); Step 212.1
independent deployment acceptance ACCEPT; Step 213 hosted visual and
deterministic functional acceptance PASSED; Step 214 live USAJOBS
retrieval SUCCEEDED (two announcements retrieved for the recorded
query) while live Gemini generation FAILED at the first provider stage;
Step 215 consolidated diagnosis COMPLETED (failure category
unresolvable from prior evidence because the adapter deliberately
discards provider detail; USAJOBS total count validated but not
surfaced; execution-mode context gaps confirmed as behavioral).

The human approved Step 216 Option A: one consolidated corrective
candidate addressing four areas. The Builder implemented and locally
verified the following, with the independently accepted branding
(Step 211/211.1) preserved:

- F1 execution-mode context reset: both transitions (deterministic to
  live and live to deterministic) clear transient workflow state,
  restore keyword/location to the accepted defaults, and clear
  candidate resume and bio inputs; ordinary same-mode reruns preserve
  valid state; mode changes initiate no provider action.
- F2 history provenance: new preparation records carry explicit
  deterministic or live provenance from the actual workflow execution
  context; the history schema gained a final execution_mode column that
  every new record must carry and that a legacy six-column file may
  omit; legacy six-column files remain readable, a failure-safe
  migration marks pre-provenance records as unknown without rewriting
  their values, unknown and unrecognized tokens are never classified as
  live, and the interface presents mode-specific history with an
  explicitly labeled unclassified-history section. Saved records and
  artifacts are never deleted by mode switching.
- F3 sanitized Gemini failure diagnostics: the invocation boundary now
  classifies failures into a fixed value-free vocabulary (for example
  invalid_request, authentication_failed, permission_denied,
  resource_not_found, rate_or_quota_limit, service_unavailable,
  read_timeout, unknown_provider_failure) derived only from validated
  numeric provider status codes and known exception identities; one
  sanitized terminal log record records the actual attempt count and
  exhausted-retry state; the public error carries the coarse category
  with explicit non-attribution wording; no provider messages,
  credentials, or sensitive content reach errors, logs, or the
  interface; retry limits, timeouts, model, and SDK dependencies are
  unchanged.
- F4 USAJOBS total-result visibility: the already-received and
  validated SearchResultCountAll is exposed through the retrieval
  contract, and the retrieval banner distinguishes the number of
  announcements retrieved from the provider-reported total; malformed
  or missing totals still fail closed; no additional USAJOBS request,
  no pagination, and unchanged remote/location query semantics.

Offline verification: Ruff passed; focused and full suites passed with
497 tests (470 previously accepted plus 27 new regression tests across
mode context, history provenance, Gemini diagnostics, and USAJOBS total
visibility); compileall exited 0. No live provider call was made.

Acceptance gates: the corrective candidate is READY_FOR_REVIEW for
independent MiniMax review; corrected-deployment and corrected hosted
acceptance are pending separately authorized activities. The historical
Gemini failure root cause remains UNRESOLVED and Gemini credential
validity remains UNVERIFIED: the sanitized categories exist so the next
authorized live acceptance can discriminate. The pre-existing
project-level roles/editor grant on the runtime service account remains
a documented security limitation and was not remediated. The deployed
revision remains crewai-job-search-00005-84l; the corrective candidate
is not deployed. No Git staging, commits, pushes, publication, or
release milestones have occurred.

## STEP 216.1 Independent Review (S9-FIX-01)

An independent Reviewer/Corrector authenticated the Step 216 candidate,
its eleven-file manifest, and all five authorized input evidence files,
then inspected F1 through F4 directly in the source and in the tests.

One material defect was found and corrected within the authorized file
scope. The installed LangChain Google integration translates the
provider SDK's client errors (HTTP 400, 401, 403, 404, and 429) into
dedicated exception classes that carry no numeric status code and are not
provider APIError instances. The Step 216 classifier recognized only
numeric provider status codes, so every real client-side provider
failure collapsed into unknown_provider_failure and the coarse
categories invalid_request, authentication_failed, permission_denied,
resource_not_found, and rate_or_quota_limit were unreachable on the live
path. STEP 216.1 recognizes those translated families by exception
identity only, with no message parsing, so the fixed vocabulary is now
reachable in production without becoming more specific than the
evidence allows. Two reviewer regressions were added (translated
client-error classification and non-retryability), and one vacuous
assertion in the adversarial leakage test was repaired so that standard
error is actually inspected.

One reviewer coverage gap was also closed: the live-to-deterministic
mode transition had not been exercised with populated live results, so a
regression test now populates live-mode results and drafts and proves
they never enter the deterministic mode.

Offline gates on the corrected candidate: Ruff passed; the full suite
passed 500 tests with 1014 warnings (the same warning count as before
the correction, all inherited crewai deprecations); compileall exited 0.
No live provider request, secret access, cloud mutation, deployment, or
Git write was performed.

Reciprocal GLM verification of the corrected candidate is pending. The
historical Gemini failure root cause remains UNRESOLVED and Gemini
credential validity remains UNVERIFIED: the sanitized categories exist
so the next authorized live acceptance can discriminate. The deployed
revision remains crewai-job-search-00005-84l; the corrected candidate is
not deployed. Corrected deployment and corrected hosted acceptance are
pending separately authorized activities.

## STEP 222 Hosted Acceptance and STEP 223B Builder Candidate (S9-FIX-03)

STEP 222 (human, revision crewai-job-search-00007-s2q) was a partial
acceptance. Live USAJOBS retrieval worked (2 announcements, provider total
2). Live Gemini generation for 894538900 failed with service_unavailable
after 3 attempts, so no materials and no live history record were
produced. Switching from deterministic to live mode left all four input
values on screen, and the stale candidate text survived a later live
search. Keyword and Location still showed "Press Enter to apply". The
retrieved vacancies were visible only through the selector. Steps 223 and
223A were superseded before execution by STEP 223B.

STEP 223B Builder findings and corrections (pending independent review):

- Gemini: the sanitized Cloud Run record at 2026-11-30T18:13:41.013693Z on
  revision 00007-s2q reads stage=invocation category=service_unavailable
  status=503 type=api_error_exception attempts=3 exhausted=True. That is
  the second validated HTTP 503 (Steps 218 and 222). Step 214's failure
  predates the corrected diagnostics, so its status is unknown. Live
  generation has now failed three times out of three. gemini-3.8-flash is listed as Stable on the official models
  page (GA on 2026-09-02 according to the changelog). The effective path is
  the Gemini Developer API (v1beta) with api_key, one SDK attempt per
  invocation, a 60-second timeout, and thinking_level low. No application
  integration defect was found, so no Gemini source change was made. The
  hosting project holds no API keys, so the key belongs to a different,
  unidentified project, and its tier, quota, and billing are unknown. The
  root cause is still UNRESOLVED. It needs either an authorized one-request
  provider probe or a human check of the key's project in AI Studio.
- Mode reset (E-022): the browser now receives the reset values. A
  regression asserts the browser-bound `set_value` flag in both directions
  and that generation uses only text entered after the switch.
- Input hints (E-023) and vacancy preview (E-024): implemented as
  specified.

Verification: local loopback server with mocked USAJOBS and orchestrator
seams (no network, no credentials), driven through a real browser. Mode
reset was checked on screen, in server-side seam arguments, after a later
search, and at generation input, in both directions. Hint suppression was
checked in the focused, edited state on all four fields, with a negative
control that removed the rule. Enter commit, Tab order, and multiline
entry still work. The preview matched the selector options exactly.
Deterministic generation showed all four downloads, the cover-letter
download payload matched the displayed draft, and the save produced a
deterministic history record that stays hidden in live mode. Gates: Ruff
passed; 505 tests passed with 1014 inherited warnings and no exclusions;
compileall exited 0. Mocked and deterministic results are not live
acceptance. Live generation has still never succeeded, the candidate is
not deployed, and production readiness is not established.

## STEPS 223.3-227 Provider Resolution, Deployment, Hosted Acceptance, and Release Documentation

This section supersedes the "pending" statements of the STEP 223B section
above, which are kept as the record of their time.

Provider resolution (STEPS 223.3-223.8):
- The Gemini key belongs to a separate Gemini provider project, not the
  hosting project. That project was on the free tier.
- The historical dashboard showed 12 requests and no output tokens.
  That aggregate was consistent with four workflows of three attempts.
  It did not identify the status of each attempt or establish a
  provider-side mechanism.
- The application kept its 60-second Gemini request timeout.
- A human-run single request returned HTTP 503 on the free tier
  (STEP 223.5). After Tier 1 Prepay billing was enabled (STEP 223.6;
  USD 5 Gemini spend cap; USD 5 alert-only budget at 50/90/100%), the
  identical request returned HTTP 200 with non-empty text (STEP 223.7).
- The free-tier serving context is strongly supported as the historical
  cause, not proven. The historical HTTP 504s remain unexplained per
  attempt.
- No model, timeout or retry change was made.

Engineering acceptance (STEPS 223.8-223.10): the Builder handoff was
independently reviewed by Codex (STEP 223.9, CORRECTED). Two corrections:
- hint suppression scoped to the four keyed widgets
- truthful counts for an empty page with a positive provider total

The Builder then accepted them in reciprocal verification (STEP 223.10:
ACCEPTED, no corrections). Accepted candidate manifest:
a299e6c510697823c4dab9df1f9b8326fbb8db782ae31b297863d965a84c5ee1. Ruff
passed; 506 tests passed with 1014 inherited warnings; compileall passed.

Deployment (STEPS 224 and 224.1): one local build, one private Artifact
Registry publication and one digest-pinned image-only deployment.
- Revision crewai-job-search-00008-44h serves 100% from OCI index
  sha256:c01bbbf5... (linux/amd64 sha256:f7cfb299...).
- IAP, ingress, IAM etags, the runtime service account, secret
  references and runtime settings are unchanged. Earlier revisions are
  retained.
- The image is content-bound to the uncommitted working-tree candidate;
  it is not commit-bound and has no SLSA attestation.
- STEP 224.1 independent operational review: ACCEPTED.

Hosted functional acceptance (STEP 225, human, 2026-11-30): 11/11
passed:
- live USAJOBS retrieval of 2 of 2 vacancies
- announcement 894538900, Program Analyst, Veterans Health
  Administration
- a successful full live three-agent CrewAI generation
- all four downloaded files received and reviewed
- a live preparation record saved at 22:23:45 UTC
- Demo/Live input reset and history isolation
- human review safeguards preserved
- no manual retries and no external submissions

STEP 226 read-only diagnostics (ACCEPTED) corroborated the result: the
revision was Ready at 100% traffic; there were 36 request records with
zero HTTP 4xx/5xx, zero WARNING-or-higher entries and zero sanitized
Gemini failure markers. Success-path latency, automatic retries and
filesystem durability were not measured.

Release documentation (STEP 227): README.md was created as the release
entry point. REQUIREMENTS.md (status rows, E-025 provider readiness
preflight, V1 release evidence) and DEPLOYMENT_PLAN.md (status and the
as-deployed record) were reconciled. A proposed "Career Intelligence AI"
roadmap was recorded as future work only. No application, test or
configuration file changed.

Current state:
- V1 is functionally demonstrated on a private hosted deployment, now
  serving the dependency-remediated image (STEP 231); hosted acceptance
  of the upgraded runtime is pending.
- Production readiness: NOT ESTABLISHED.
- GitHub release, LinkedIn publication and formal project closeout: NOT
  PERFORMED. The working-tree changes are not yet committed.
- STEP 227.1 independent documentation review made scoped corrections.
  Targeted reciprocal verification is pending.
- Any public GitHub release decision follows private synchronization
  and security clearance and requires separate authorization.

Retained limitations:
- Filesystem history is not proven durable across instance replacement.
- Access is IAP-based and single-operator.
- The runtime service account keeps an inherited Editor role.
- The deployment is bound to the working tree, not a commit, with no SLSA
  attestation and tag-pulled base images.
- The historical provider root cause is not conclusively proven.
- Budget alerts are not hard caps, and spend and prepaid balance are
  unverified.
- Generated claims require human review.

## STEPS 229-231 Dependency Security Remediation, Redeployment, and Release State

Public-release readiness assessment (STEP 229): BLOCKED by B1
(Educative redistribution rights), B2 (77 unique advisories in 9 locked
packages: 9 CRITICAL, 33 HIGH, 31 MODERATE, 4 LOW) and B3 (disclosure
approval outstanding).

Dependency remediation candidate (STEP 230A builder; STEP 230.1
independent review ACCEPTED, no corrections): manifest
a2d62951f6199e79402ba764091133a853748154e1752fca6daf317bf19f9e4f over
Dockerfile, pyproject.toml, uv.lock and tests/test_jd_analyst.py
(crewai floors >=1.15.47 resolving to 1.15.49; streamlit >=1.67.0
resolving to 1.68.0; pillow 13.0.0, mcp 1.30.0, uv 0.13.12,
opentelemetry-api/sdk 1.45.3, filelock 4.3.2, pyasn1 0.6.5, certifi
2026.11.20, oauthlib 4.0.1; chromadb removed from the lockfile, replaced
by crewai's own lancedb 0.42.1 and qdrant-client 1.14.3 defaults; the
Dockerfile build-time uv image fixed at 0.13.12; one human-authorized
version-pin literal in tests/test_jd_analyst.py).

Advisory outcome (STEP 230.1, independent, 2026-12-03 public OSV PyPI
snapshot): 77 unique advisories before -> 0 after, across the production
closure and the dev group, reproduced with an independently written
PEP 440 matcher (withdrawn records skipped, aliases collapsed). Advisory
data ages; a re-audit immediately before any publication is still
required.

Regression: Ruff clean; 506 tests passed, 0 failed, 0 skipped,
1014 inherited warnings (Windows-native, reproduced independently);
compileall clean; real headless-browser regression with mocked providers
confirmed the four suppressed input hints (with negative control),
keyboard and multiline input, the mode reset and the vacancy
presentation. Pre-existing Linux test-portability limitation: one
Windows-only credential test performs an unconditional `win32cred`
import and fails on Linux hosts; it passes in the Windows-native suite
and neither the test nor the module changed.

Container: the verified image (OCI index
sha256:dddfad4414574f65a506ac05afb9a998b1e3e5ddf6985fe4c7fe5e1d661cbd27)
starts offline, serves healthy, runs non-root (uid 10001), and its
in-image application source hash equals the accepted candidate's. OS
level: 97 unique recorded Debian 13 advisories across the base image's
source packages (2026-12-04 public OSV data, source-mapped via the OSV
API, no vulnerability scanner installed): 46 record no fixed version; 33
record a fix Debian has not yet published for Debian 13; 18 record fixes
Debian has already published in its security repository (openssl
3.5.10-1~deb13u1, libzstd 1.5.7+dfsg-1+deb13u1, shadow
1:4.17.4-2+deb13u1). The pulled base image has not been refreshed, so
the deployed image still carries the affected versions (openssl
3.5.9-1~deb13u1, libzstd 1.5.7+dfsg-1, shadow 1:4.17.4-2) and a
rebuild from the same tag would not improve the OS state; applying the
published updates needs a base-image or Dockerfile change plus a rebuild,
re-verification and redeployment, which is a separately authorized item.
These findings are pre-existing base-image state and remain an open item
for the public release decision.

Redeployment (STEP 231 builder): the verified image was published
privately (tag step231-a2d62951f619; registry digest equals the verified
image digest) and deployed by immutable digest to Cloud Run revision
crewai-job-search-00009-8s7 at 100% traffic. IAP, ingress, IAM, pinned
Secret Manager references, service account, ports, resources, probes,
concurrency, timeout and scaling annotations are preserved; revisions
00001-9l5 through 00008-44h are retained for rollback; unauthenticated
requests still redirect to Google sign-in (HTTP 302, verified after
deployment).

Remaining blockers and gates:
- Human hosted acceptance of the upgraded runtime (live Gemini and
  USAJOBS compatibility with the upgraded CrewAI runtime is NOT
  established until it passes).
- Independent deployment and documentation review.
- Private GitHub synchronization (no commit or push has occurred).
- Step 229 blockers B1 (Educative rights) and B3 (disclosure approval)
  remain open for the public-release decision.

## STEP 236 Final Application Refinement Candidate

Course fidelity was re-established against the authoritative course
document (authenticated in STEP 235): the orchestrator now performs the
course's Task 12 work automatically after a successful Crew execution -
report.md and resume_agent_output.txt are written, the cover letter is
stored as a timestamped artifact, and one application-preparation record
is logged with job title, agency, resume summary, and execution-mode
provenance - all inside the existing per-session ephemeral storage
directory. No durable storage, no raw resume/bio storage, and no failed-
run records. The manual Save button and the user-facing history interface
(project-added adaptations) were removed; downloads were grouped under a
labeled section with the four individual buttons plus an in-memory
"Download All Preparation Materials" ZIP. The owner-supplied original
WebP branding assets were added unmodified under
job_hunt_assistant/assets/branding/ as untracked working-tree files (no
commit or push has been made); the header renders only the banner
region (in-memory crop 699x155 of the 699x354 source, per the STEP 235.1
measurement) and the footer banner carries keyboard-focusable overlays to
the verified GitHub, LinkedIn, and Portfolio destinations. Structural
conformity (STEP 235.2) reaches 100% of the mandatory course structure;
the two MISSING runtime outputs were the only defects found and are
corrected here.

Verification at this builder checkpoint: Ruff clean; the Windows-native
full suite reports 512 passed (the accepted 506 baseline preserved, with
the manual-save/history-UI expectations replaced by automatic-persistence,
combined-ZIP, branding, and boundary expectations, plus new orchestrator
persistence coverage); compileall clean; a real-browser headless-Edge
verification against a local deterministic server confirmed the header
artwork with its accessible alt text, the intact footer artwork with the
three verified link destinations (keyboard-focusable, target=_blank), the
absence of any save or history surface, the unchanged disclaimer, and no
horizontal overflow at desktop (1280px) or mobile (390px) viewports.
Generation-path presentation (previews, warning placement, the download
section and ZIP button) is exercised through the Streamlit AppTest suite.
The candidate is NOT deployed and NOT hosted-accepted; publication,
redeployment, operational verification, hosted human acceptance, and
private GitHub synchronization remain the deferred chunk gates.

Git state at this candidate: HEAD remains 2263e9bc68ad5aa7181746e7c
81af923daf74b3c, the index is empty, and no commit, staging, push, stash,
tag, or reflog mutation has been made. The two branding assets therefore
exist as untracked working-tree files, not as committed content; private
GitHub synchronization stays a deferred gate.

## STEP 232 OS Base-Layer Remediation Candidate

The 18 already-published Debian fixes were taken up by a targeted
Dockerfile correction: one signed-repository update pass (`apt-get
update` plus `apt-get install --only-upgrade`) upgrades exactly the six
affected binary packages - passwd, login.defs, openssl, libssl3t64,
openssl-provider-legacy, libzstd1 - in place to openssl 3.5.10-1~deb13u
1, libzstd1 1.5.7+dfsg-1+deb13u1 and shadow 1:4.17.4-2+deb13u1, from
Debian's trixie-security repository with signature verification
preserved. The dpkg inventory is 87 -> 87 packages: six upgrades, no
additions, no removals, no distribution upgrade. The Python dependency
closure and application source are unchanged (in-image pyproject.toml,
uv.lock and streamlit_app.py hashes equal the accepted candidate), and
Ruff, compileall and the container-entrypoint test file pass on the
corrected Dockerfile.

Local container verification: the corrected image (local OCI index
sha256:c34ed564b0abab969f1d62e31291df09e12a64ad508332264d6544a91d997e79
, 994 MB) starts with `--network none`, serves HTTP 200 and a healthy
`/_stcore/health` response, and runs non-root as uid 10001. The
source-mapped OSV re-audit of its package inventory reports 97 -> 79
unique Debian:13 advisories: all 18 targeted advisories are no longer
applicable (openssl 16 -> 2, shadow 4 -> 2, libzstd 2 -> 0); the
remaining 79 are 46 without any recorded fixed version and 33 whose
fixes Debian has not yet published for Debian 13. The Python closure
stays advisory-free against the audited snapshot.

Status: the corrected candidate is built and locally verified; it
awaits independent acceptance, publication, redeployment and hosted
acceptance. The deployed revision still serves the previous image, and
the 97-advisory statement above describes the currently deployed
image until the redeployment completes.

## Final Release State (STEPS 233-249)

This section is current. Earlier sections are dated checkpoints; their
"pending", "not deployed" and sidebar or history-interface statements
describe the state at that time.

- STEPS 232.1-233.1: the OS remediation was accepted, deployed and
  independently verified. The STEP 233 re-audit (2026-12-05/06) recorded 79
  remaining Debian:13 advisories, none with a published Debian 13 fix then,
  and 0 Python advisories. No later audit has been run.
- STEPS 236-237.1: the final refinement was accepted and deployed
  (course-required temporary persistence, four downloads plus combined ZIP,
  branding). The hosted functional workflow was human-accepted.
- STEPS 239-245.1: banner width refinement and the single-column layout
  (Execution Mode in the main column, no sidebar) were deployed.
- STEPS 247-247.1: the hosted banners had stopped at their intrinsic width
  and the footer links drifted off the artwork. The cause was Streamlit's
  `object-fit: scale-down`; earlier checks had measured element boxes rather
  than painted artwork. Corrected and independently accepted.
- STEPS 248-248.1: deployed as revision crewai-job-search-00014-tqp, 100%
  traffic, IAP-protected, image index
  sha256:ec90ebbf0c641a22b93dac807f8a3c81ded9b09bf61643b9a7ae23652026ffb2;
  crewai-job-search-00013-5d4 retained for rollback. Content-bound to
  candidate 0c65d79a775c106981dc22c4d58e1aa7824cfe57abc41eceeb1b6172e94ccd83;
  not commit-bound; no SLSA attestation.
- STEP 249: formal human hosted acceptance of the branding correction, 6 of
  6 visual checks passed.
- Live generation (owner-reported): three successful hosted generations
  involving two distinct vacancies; only the STEP 225 exercise is documented
  in detail here.

Application engineering is accepted. Remaining milestones: private GitHub
synchronization; public-release readiness (Educative redistribution rights
and licensing, historical disclosure approval, fresh security audit); and
LinkedIn publication. Career Intelligence AI is a separate future project.
