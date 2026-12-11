# Requirements Traceability

## Authority

Educative's Build a Multi-Agent Job Search System with CrewAI and Python
is the authoritative source specification.

Engineering enhancements are additive and must not omit, weaken, or
silently replace source requirements.

## Course Requirements

| ID | Requirement | Status |
| --- | --- | --- |
| C-001 | Retrieve authenticated USAJobs results by keyword and location | Implemented; offline verified; controlled live success supplied in Story 3 acceptance and one hosted search human-confirmed in STEP 225 (2 of 2 vacancies) |
| C-002 | Use Google Gemini as the project LLM | JD Analyst tested offline; human-supplied direct provider success; free-tier direct probe HTTP 503 and Tier 1 direct probe HTTP 200 (STEPS 223.5/223.7, human-run); realistic live analysis human-accepted in the hosted session of STEP 225 (gemini-3.8-flash, one vacancy) |
| C-003 | Use LangChain ChatGoogleGenerativeAI | Direct integration via CrewAI adapter verified offline |
| C-004 | Implement the JD Analyst agent and task | Implemented; real Agent/Task construction and fake-model execution verified |
| C-005 | Produce structured job-analysis and report output | Markdown contract/structural guardrail tested offline; live analysis downloaded and reviewed in STEP 225 (human-confirmed). The operator separately saved a preparation record |
| C-006 | Implement Resume/Cover Letter agent and required output markers | Implemented; real Agent/Task and fake-model execution verified offline; live hosted generation human-accepted in STEP 225 (one vacancy) |
| C-007 | Implement Messaging agent with outreach under 150 words | Implemented; deterministic word-limit guardrail and fake-model Task execution verified; live outreach draft generated within the guardrail and human-reviewed in STEP 225 |
| C-008 | Execute all three specialized agents through CrewAI | Sequential Crew implemented; offline execution and explicit dependencies tested in Story 6; full live three-agent hosted generation human-accepted in STEP 225 (one vacancy; success-path latency and automatic retries not measured) |
| C-009 | Accept dynamic job_data, resume_text, and user_bio | Orchestrator accepts all four inputs and Story 8 feeds them from the interface; live semantic acceptance human-confirmed in STEP 225 for one vacancy; generated claims still require human review |
| C-010 | Provide Streamlit keyword, location, resume, and bio inputs | Implemented in Story 8; the inputs exist and are tested through Streamlit's own harness |
| C-011 | Fetch top five jobs and support one or more selections | Implemented in Story 8 with the accepted retrieval seam, five synthetic demo records, and explicit single or multiple selection; live UI integration human-accepted in STEP 225 (2 of 2 vacancies retrieved and previewed) |
| C-012 | Persist resume-summary history and cover-letter artifacts | Confirmed course-required against the authoritative course document (STEPS 235/235.2; Tasks 0, 4-7, 12). STEP 236 restored the full Task 12 shape: the orchestrator writes report.md, resume_agent_output.txt, the timestamped cover-letter artifact, and one applications_log.csv record automatically after each successful Crew execution, into one isolated per-session temporary directory; records describe preparation only |

## Engineering Requirements

| ID | Requirement | Status |
| --- | --- | --- |
| E-001 | Ground generated materials in supplied candidate facts | Drafting/messaging grounding contracts and non-rewriting validation tested offline; real-model factuality requires independent review |
| E-002 | Pass meaningful validated context between workflow stages | Explicit Task.context dependencies pass validated JD output to Resume/CL and both upstream outputs to Messaging; generated context has no candidate authority |
| E-003 | Require human review before external use | Agent contracts and the interface require review before external use; every generated block is labeled a draft |
| E-004 | Keep credentials outside version control | Foundation |
| E-005 | Keep private candidate and runtime artifacts outside Git | Foundation |
| E-006 | Separate untrusted data from trusted instructions | USAJobs and all three agent data/task boundaries tested deterministically; live LLM robustness unverified |
| E-007 | Handle configuration, HTTP, network, timeout, and response failures | Configuration/USAJobs and Gemini boundaries tested offline, including bounded transient retries |
| E-008 | Provide downloadable generated materials | Implemented in Story 8 with safe file names for cover letter, resume summary, job analysis and outreach draft; STEP 236 grouped the four downloads under a labeled section and added an in-memory "Download All Preparation Materials" ZIP. All four live downloads received and reviewed in STEP 225 (human-confirmed) |
| E-009 | Retain multiple application-preparation records | Retained (course-required logging): the append-only history CSV keeps every record with execution-mode provenance. The user-facing history interface was an approved production adaptation and was removed in STEP 236 (the course has no history UI; records remain readable only through the storage layer) |
| E-010 | Support user-provided candidate profile and resume | Story 8 accepts reviewer-supplied resume text and professional bio and passes them through grounding |
| E-011 | Provide reviewer-visible UI guidance and working results | Implemented in Story 8: mode banner, workflow guidance, and working deterministic and live results |
| E-012 | Use type hints, Google-style docstrings, Ruff, pytest, and compile checks | Story 8 extends established offline quality gates with Streamlit harness tests |
| E-013 | Keep ordinary tests independent of live external services | Story 8 uses Streamlit's AppTest harness, mocked accepted seams, and existing external-network guards |
| E-014 | Never describe generated materials as submitted applications | Drafting/messaging contracts plus Story 7 records and Story 8 wording describe preparation only; no apply, submit, or send control exists in the interface |
| E-015 | Deploy the verified V1 web application | Complete and accepted: private IAP-protected Cloud Run (us-south1), revision crewai-job-search-00014-tqp at 100% traffic (STEP 248), independently verified (STEP 248.1) and human-accepted in the hosted environment (STEP 249); see [Final release state](#final-release-state-steps-233-249). History: implemented (STEP 224, redeployed STEP 231), when the service served 100% from the remediated image sha256:dddfad4414574f65a506ac05afb9a998b1e3e5ddf6985fe4c7fe5e1d661cbd27 (published as tag step231-a2d62951f619, deployed by immutable digest) on revision crewai-job-search-00009-8s7, content-bound to the accepted dependency-remediated candidate a2d62951f6199e79... (not commit-bound; no SLSA attestation); the earlier STEP 224 deployment of image sha256:c01bbbf5... on revision crewai-job-search-00008-44h carried the 11/11 hosted functional acceptance (STEP 225, corroborated STEP 226) and was retained for rollback |
| E-016 | Support explicitly selected ADC/Vertex authentication alongside the course Gemini API-key path | Implemented; deterministic/offline tests; ADC/Vertex live inference not exercised (the hosted deployment uses the API-key path) |
| E-017 | Provide an optional local-only Windows Credential Manager launch boundary for the developer | Implemented with a fake-seamed deterministic suite; optional, local-only, and never a core dependency; live startup and one operator-observed authenticated USAJobs search verified through the accepted launcher and interface, not independently authenticated; Gemini generation, persistence, and outreach outside the verified scope |
| E-018 | Establish a fresh working context on every actual execution-mode transition, without resetting during ordinary same-mode reruns | Implemented (STEP 216): mode changes clear transient workflow state, restore accepted search defaults, and clear candidate inputs; mode changes initiate no provider action; offline regression tests cover both transitions and same-mode rerun preservation; independently verified offline in STEP 216.1, including the live-to-deterministic direction with populated live results |
| E-019 | Persist backward-compatible execution-mode provenance for preparation history, with unknown provenance never classified as live | Implemented (STEP 216): new records carry explicit deterministic or live provenance from the actual workflow context; legacy six-column records and unrecognized tokens are classified unknown and remain discoverable under an explicit unclassified-history label; migration is failure-safe and preserves original values; independently verified offline in STEP 216.1 |
| E-020 | Classify Gemini invocation failures with sanitized, value-free diagnostics at the provider boundary | Implemented (STEP 216), corrected and independently verified offline in STEP 216.1: fixed allowlisted categories derived only from validated numeric status codes and known exception identities, including the installed SDK's translated client-error families so HTTP 400/401/403/404/429 keep their coarse category on the live path; one sanitized terminal log record with actual attempt accounting; no provider messages, credentials, or sensitive content in public errors or logs; retry policy unchanged; historical root cause remains unresolved |
| E-021 | Surface the provider-reported total matching announcement count without additional USAJOBS requests | Implemented (STEP 216): the already-validated SearchResultCountAll is exposed through the existing retrieval contract and the retrieval banner distinguishes page count from provider total; fail-closed metadata validation unchanged; no pagination added; independently verified offline in STEP 216.1; STEP 223.9 corrected count display for an empty retrieved page with a positive provider total |
| E-022 | The execution-mode reset of E-018 must reach the browser, not only server state: after either transition the Keyword, Location, Resume text, and Professional bio fields visibly show analyst, remote, empty, and empty, the server values match, and no later rerun or search can restore the previous mode's text | Implemented (STEP 223B); independently accepted (STEPS 223.9/223.10); hosted Demo/Live reset human-confirmed (STEP 225): hosted Step 222 showed the previous values still displayed after a switch because deleting a widget's session-state key never marks the value as changed, so Streamlit 1.65.0 does not send `set_value` and the browser keeps and re-sends its stale text; the reset now assigns the defaults through the Session State API, and the defaults are initialized in session state instead of widget `value=` arguments; verified in a real browser in both directions with mocked live seams |
| E-023 | Suppress the native "Press Enter to apply" hint on the Keyword and Location inputs, keeping the accepted Ctrl+Enter suppression on the two candidate text areas | Implemented (STEP 223B; scope corrected to four keyed widgets in STEP 223.9; reciprocally accepted STEP 223.10; deployed STEP 224): one style rule scoped to the four keyed containers for Keyword, Location, Resume text, and Professional bio; no keyboard interception; Enter commit, Tab order, multiline entry, and other help unchanged; browser-verified with a negative control |
| E-024 | Show a compact preview of retrieved announcements directly below the retrieval notice | Implemented (STEP 223B; empty-page total wording corrected in STEP 223.9; reciprocally accepted STEP 223.10; hosted retrieval 2 of 2 human-confirmed STEP 225): announcement identifier, job title, agency, and location taken only from the stored, already-validated result list that also feeds the job selector, in the same order; an empty agency or location shows "Not listed"; no additional USAJOBS request; works in both modes; cleared by a mode change; no preview for an empty result, and an empty page with a positive provider total reports both counts truthfully |
| E-025 | Verify provider readiness before any live deployment or demonstration | Documented requirement (STEP 227), derived from the S9-FIX-03 provider resolution: verify the selected provider project, billing, model availability, credential path, quotas and applicable spending controls. With separate authorization, require HTTP 200 and nonempty text from one synthetic minimal request with one attempt. Review the 60-second application timeout and three-attempt application maximum per invocation. See the [provider readiness preflight](../README.md#provider-readiness-preflight) |

## Evidence Policy

Story 6 adds offline sequential Crew execution with explicit Task.context
dependencies. Tests inspect actual downstream model requests for JD and
Resume/CL output; generated context is JSON-encoded and labeled untrusted, never
candidate evidence. Resume and bio retain their separate candidate authority,
each occupying only the accepted source region for its own stage. The four-field
result reuses accepted marker and word-limit validation. A narrow CrewAI
compatibility adapter disables implicit SQLite replay and encodes context; it
leaves native execution intact. Failures name the failing stage using the
accepted content-free reasons, and the established CrewAI telemetry policy
holds before CrewAI initialization on every entry point. No external action
occurs, and human review is required. Stories 3, 4, and 5 live semantic gates
remain OPEN and unwaived under EXTERNAL_PROVIDER_AVAILABILITY_BLOCK; Story 6 has
no live acceptance evidence.

Story 7 adds the local persistence layer: cover-letter artifacts and an
append-only application-preparation history with a stable CSV schema. Records
describe preparation only and never a submitted application. Runtime artifact
paths stay outside version control, and persistence remains an explicit
caller-controlled operation rather than an automatic orchestrator side effect.
No external action occurs, and human review is required.

Documentation alone does not prove implementation.

Completion requires appropriate evidence such as automated tests,
mocked integration tests, live integration verification,
reviewer-visible UI behavior, generated runtime artifacts, or
deployment evidence.

Mocked or simulated behavior must not be represented as live evidence.

Story 1 evidence: `tests/test_config.py` exercises synthetic environment values,
missing/blank credentials, control-character rejection, safe error messages,
redacted representations, and independent live-service validation. This is local
unit-test evidence only; no USAJobs or Gemini service was called. Existing ignore
rules remain intact. Runtime dependencies resolving together does not establish
CrewAI/ChatGoogleGenerativeAI interoperability or course-workflow completion.

Story 2 implementation evidence: `utils/usajobs_api.py` implements authenticated
`fetch_usajobs(keyword, location="remote", results_per_page=5)` with typed job
records, normalized input, explicit timeouts, and safe failure categories.
Mocked/offline integration evidence: `tests/test_usajobs_api.py` verifies request
metadata, parsed records, input/configuration failures, timeout/network/HTTP/JSON/
schema failures, empty pages, and credential-safe exception tracebacks.
`tests/conftest.py` blocks real requests in ordinary tests. External announcement
text is retained as data without interpretation; no LLM prompting is implemented.
This does not prove prompt-injection resistance in future LLM consumers.
Live schema evidence (user-reported controlled verification after Story 2):
the production parser failed on MajorDuties; a structural probe observed
`list[str]` for that field. A duties-only corrective helper now joins string
lists with newlines in order, retaining the existing `duties: str` contract.
Offline regressions cover the observed one-item list, multiple items, empty
lists, unchanged strings, malformed members, and strict unrelated text fields.
Corrected live interoperability was pending at the corrective commit. Story 3's
accepted baseline now supplies controlled live success: the production authenticated
fetch returned a real job with MajorDuties correctly normalized to `duties: str`.
That evidence is user-supplied; Codex did not repeat the live call.
C-011 selection/UI behavior and remaining agent/orchestration requirements remain planned.

Story 3 implementation evidence: `agents/jd_analyst.py` creates a real CrewAI
Agent and Task; `utils/gemini.py` directly invokes ChatGoogleGenerativeAI through
the current CrewAI BaseLLM interface. Job data is delimited JSON, with template
and markup characters escaped, separate from analysis-only trusted instructions.
Six Markdown sections and a deterministic structural guardrail establish the
report contract; absent facts must be labeled 'Not specified', with no candidate
claims. No tools, URL-following, delegation, or artifact writes are granted.
`tests/test_jd_analyst.py` proves real construction and Task execution using a fake
model, plus real LangChain invocation using a fake Google SDK. It covers injection-
like content, framework interpolation, authority limits, credential validation,
safe representations/errors, unsupported outputs, and report structure. These
tests establish deterministic containment and interoperability, not semantic
grounding, prompt-injection immunity, or live Gemini success. Gemini verification,
real generated report quality, report persistence, and remaining agents are pending.

E-016 is an additive engineering enhancement, not a replacement course requirement.
`GEMINI_AUTH_MODE` accepts exactly `api_key` (default when absent) or `adc`.
API-key mode requires `GEMINI_API_KEY` and uses the Gemini Developer API. ADC mode
requires explicit `GOOGLE_CLOUD_PROJECT` and `GOOGLE_CLOUD_LOCATION`; LangChain's
Vertex mode delegates credential discovery/refresh to the Google SDK, with no
application credential-file parsing or token injection. Neither incidental ADC
nor API-key environment state silently selects the auth mode. Model, task/report,
human-review, and untrusted-job authority boundaries remain unchanged.
Offline evidence covers both real LangChain construction paths with a fake SDK,
invalid/missing configuration, SDK auth precedence, and sanitized auth failures.
Human-supplied ADC/project/API readiness is separate from live inference evidence;
at the ADC enhancement commit, live Gemini inference was still pending independent
acceptance. Subsequent direct-provider evidence is recorded below.

Story 3 reliability evidence: a human-supplied bounded Developer API call through
ChatGoogleGenerativeAI returned nonempty text with gemini-3.8-flash. A realistic
JD-sized request subsequently failed with GoogleAPIError/503. Direct provider
success does not establish successful end-to-end JD analysis. The adapter now
retries only approved provider 500/502/503/504 and connection-establishment timeouts,
with three total attempts and bounded exponential backoff/jitter. Configuration,
authentication, other client errors, and ambiguous transport failures fail fast.
Offline regressions cover real exception inheritance/translation, recovery,
exhaustion, bounded delays, and sanitized errors. Corrected realistic live acceptance
remains pending; no provider/model/auth fallback is implemented.

Story 4 implementation evidence: `agents/resume_cl_agent.py` provides the
source-faithful `get_resume_cl_agent()` and
`create_resume_cl_task(agent, job_summary, resume_text)` using the existing
GeminiLangChainLLM, real CrewAI Agent, and real Task. Two separate delimited JSON
strings keep job-derived data distinct from resume facts and trusted instructions.
Job requirements are not candidate qualifications. Trusted instructions forbid
unsupported candidate facts and all external actions; material is a human-review
draft. The exact `<<RESUME_SUMMARY>>` and `<<COVER_LETTER>>` markers delimit the
two output bodies. A small public parser and Task guardrail enforce structure,
with no rewriting or invented facts from deterministic parsing logic.

Offline evidence: `tests/test_resume_cl_agent.py` covers real construction,
adapter reuse, authority restrictions, separate dynamic inputs, injection-like
text in either input, framework interpolation, invalid inputs, exact markers,
malformed output, safe errors, preservation of representative source facts in
fake-model output, and actual Task execution with a fake model. This establishes
deterministic contracts, not semantic validation or prompt-injection immunity.
Independent acceptance must evaluate actual model grounding, government-job
letter usefulness, and human-review behavior. Story 4 has no live acceptance.
Story 3 final live acceptance remains OPEN as
`EXTERNAL_PROVIDER_AVAILABILITY_BLOCK` after human-reported realistic 503/504
observations; no additional Story 3 application repair is claimed or included.

Story 5 implementation evidence: `agents/messaging_agent.py` provides
`get_messaging_agent()` and
`create_messaging_task(agent, job_summary, agency_name, user_bio)` using the existing
Gemini adapter and real CrewAI Agent/Task. Each source has a separate delimited,
encoded JSON-string region. Bio supplies candidate facts only; job/agency data are
opportunity context, not qualifications, relationship evidence, or application
status. Trusted instructions forbid fabricated candidate facts, names, referrals,
relationships, introductions, prior contact, and unsupported application status.
The message is a human-review draft, with no sending or external action capability.

`validate_messaging_output(text)` and the Task guardrail enforce non-blank text
with fewer than 150 whitespace-separated tokens across the entire output. Label,
greeting, and closing count. Punctuation/formatting is preserved, and invalid output
is rejected without truncation or repair retries. Output is a plain professional
message, without added machine-readable markers. Semantic grounding and prose
quality are not established by length validation.

Offline tests cover real Agent/Task construction, adapter reuse, authority limits,
dynamic source round-tripping, injection-like content in all three inputs, framework
interpolation, grounding/application-status instructions, input failures, word-count
boundaries, non-rewriting validation, supported facts in fake-model execution, and
actual Task rejection of an overlong draft. No live Gemini call is authorized or
performed. Story 5 live grounding/quality acceptance remains pending.

Story 5 accepted-baseline live-gate evidence supplied by the human: Story 3 and
Story 4 deterministic engineering acceptance is PASS; both live gates are OPEN
and unwaived as `EXTERNAL_PROVIDER_AVAILABILITY_BLOCK`. Story 4 independent
grounding execution reached the model boundary and failed publicly with
GeminiBoundaryError, without producing grounding output: grounding defect
demonstrated=False; live grounding proven=False. Neither story is fully
live-accepted, and no additional application repair is currently justified.

Story 7 implementation evidence: `utils/tracking.py` implements the
source-required `save_cover_letter_file(...)` and `log_application(...)` plus a
`read_application_history(...)` reader. Cover letters are stored verbatim as
UTF-8 text under unique, timestamped file names built only from fixed
fragments, a UTC timestamp, and a random token; no caller, job, or model text
becomes a path component, and exclusive creation never overwrites an existing
artifact. History is an append-only `applications_log.csv` with a stable
six-column schema that preserves commas, quotes, embedded newlines, and
Unicode, writes its header only when the file is created, and records
preparation status `materials_generated` rather than any submitted state.
`tests/test_tracking.py` provides deterministic offline evidence for schema
creation, append behavior, header uniqueness, field round-tripping, input
rejection, filename uniqueness, collision refusal, traversal containment,
content-safe errors, append failure safety, credential independence, absence
of any network or submission capability, orchestrator separation, the
repository privacy boundary, and refusal of an artifact name that would leave
the artifact directory. Story 7 performs no live provider call, no
external action, and no application submission; history records describe
application preparation, never an applied or submitted application. Stories 3,
4, 5, and 6 live semantic gates remain OPEN and unwaived.

Story 8 implementation evidence: `streamlit_app.py` is a presentation and
integration layer only; retrieval, orchestration, validation, grounding, and
persistence stay in the accepted business modules, which the interface reaches
through their owning modules. Importing the module requires no credential and
performs no external action. Two execution modes exist: a deterministic
no-credential reviewer path whose retrieval, generation, review, and
download surfaces need no provider call and carry an explicit synthetic
provenance label, and an explicit live mode that reaches the accepted
USAJobs and CrewAI seams only on a reviewer action. Keyword,
location, resume, and bio inputs are tested; generation is explicit and
failure-isolated per selection; a successful generated result is recorded
automatically (course Task 12 shape, restored in STEP 236) through the
accepted Story 7 layer, without a manual save control, and failed or
incomplete runs are never recorded. Every generated block is labeled a draft
for human review, and there is no apply, submit, or send control. Downloads
cover the cover letter, resume summary, job analysis, and outreach draft,
with file names reduced to fixed fragments and safe identifiers, grouped
under a labeled download section with an additional in-memory combined ZIP
download. The preparation record itself is not rendered as a user-facing
history (the course has no history UI); it stays readable through the
storage layer with its provenance intact.
`tests/test_streamlit_app.py` covers these surfaces through Streamlit's AppTest
harness: import safety, dual-mode behavior, inputs, five-result and empty
result behavior, content-safe errors, one-or-more selection, automatic
persistence after generation with no-duplicate records on rerun, download
availability and name safety including the combined ZIP, absence of the
manual save and history surfaces, candidate input
privacy, credential absence, accepted-seam usage, synthetic provenance, and the
repository privacy boundary. Live USAJobs and Gemini behavior is mocked until
independent integration acceptance, and no application, message, contact, or
external action resulted from this story.

Story 9 implementation evidence (E-017, local-only development boundary):
`utils/windows_credentials.py` reads one Windows Generic credential through the
pywin32 interface that is already present on Windows in the locked
environment, so no new dependency was added; the module is import-safe on every
platform and the Windows interface is loaded only when a read is requested.
`launch_windows.py` requires USAJOBS_USER_AGENT to already be configured in
the process environment (on this developer machine a Windows user environment
variable provisioned separately from Credential Manager), never creates or
modifies it, and fails closed when it is absent, blank, or unusable. It reads
the approved target `crewai-job-search-system/usajobs-api-key`, validates both
values with the accepted `Configuration.validate_usajobs()` contract
unchanged, and starts
`streamlit run streamlit_app.py` in a child process that receives the two
values. The parent process environment, project files, and persistent Windows
user or machine environment are never modified, and a stored secret never
reaches an exception, a log line, or a repository file. Encryption of the
secret at rest is provided by Windows Credential Manager itself; the boundary
adds no storage. Deterministic reviewer mode and the core application never
import either module, so Credential Manager is never a mandatory dependency.
Blobs that carry no usable text (including a terminator-only blob) fail closed,
and failure messages name the target, the involved environment variable, or a
Windows error number, never secret material. The stored blob is decoded from
UTF-16 when it holds NUL bytes and from UTF-8 otherwise, and `cmdkey` is not
used to retrieve secrets because it cannot. Config file evidence:
`tests/test_windows_credentials.py` (29 tests) and `tests/test_launch_windows.py`
(30 tests) use fakes for the Windows interface and replace the process spawn,
so the real Credential Manager and the developer's stored key are never read;
installed guards also prevent real credential reads. Module execution is
exercised through the documented `python -m` entry point with every seam faked. Covered: retrieval success for
UTF-16 and UTF-8 blobs, terminator handling, the approved target constant,
missing target, access and session failures, unexpected Windows errors, absent
interface with portable guidance, unusable blobs, invalid target input,
secret-free failure text, import safety, missing and blank user agent,
child-environment isolation with an unchanged parent and process environment,
accepted-application entry point, portable env-var configuration retention,
launch failure reporting, inspection-only help, unsupported arguments, and
reviewer-interface independence. Live verification was subsequently performed
as an authorized, operator-executed session: the accepted launcher read the
stored credential from Credential Manager, validated both values through the
accepted contract, and started the reviewer interface, and one authenticated
USAJobs search (analyst / remote) returned a retrieval banner observed in the
interface. Two evidence classes are distinguished. By implementation — a
code-level property verified by source inspection and by the accepted offline
tests for child-environment contents — the launcher overwrites the child's
USAJOBS_API_KEY with the Credential Manager value and sets the validated user
agent, so the child's USAJobs requests use the Credential Manager credential
while the parent environment is unchanged. That code-level property is
distinct from the live observation: the specific HTTP request of the one live
search was not independently observed, so credential provenance and the HTTP
result remain operator-observed evidence. Gemini generation, persistence, and
outreach were outside the verified scope, and the live session's post-shutdown
launcher exit code was not observed.

## V1 Release Acceptance Evidence (STEPS 223.10-227)

This section supersedes, for release purposes, the earlier statements in
this document that the Stories 3-6 live semantic gates remain OPEN. Those
statements are kept as the historical record of their time.

- Engineering acceptance: candidate manifest
  a299e6c510697823c4dab9df1f9b8326fbb8db782ae31b297863d965a84c5ee1 was
  accepted through GCN/GROPE (STEP 223.9 independent review with two
  corrections; STEP 223.10 reciprocal ACCEPTED). Ruff passed; 506 tests
  passed (0 failed, 0 skipped, 1014 inherited warnings); compileall passed.
- Provider resolution: a human-run one-request probe returned HTTP 503 on
  the Gemini free tier (STEP 223.5) and HTTP 200 with non-empty text after
  Tier 1 Prepay billing was enabled (STEPS 223.6/223.7). The free-tier
  serving context is strongly supported as the historical cause, not
  proven. The resolution of the historical HTTP 504s is unverified.
- Deployment: STEP 224 (one build, one private publication, one
  digest-pinned deployment), independently accepted in STEP 224.1.
- Hosted functional acceptance: on 2026-11-30 the human reviewer recorded
  11/11 checks passed (STEP 225):
  - live USAJOBS retrieval of 2 of 2 vacancies
  - announcement 894538900, Program Analyst, Veterans Health
    Administration
  - full live three-agent CrewAI generation
  - all four downloaded files received and reviewed
  - a live preparation record saved at 22:23:45Z
  - Demo/Live input reset and history isolation passed
  - no manual retries and no external submission
  STEP 226 read-only diagnostics corroborate a healthy revision with zero
  HTTP 4xx/5xx and zero sanitized Gemini failure markers in the window.
  Success-path latency and automatic retries were not measured.

These results demonstrate V1 functionality. They do not establish
production readiness.

## Dependency-Remediation Redeployment Evidence (STEPS 229-231)

- Baseline audit (STEP 229, governing): 77 unique advisories in 9 locked
  packages (9 CRITICAL, 33 HIGH, 31 MODERATE, 4 LOW), from the public
  OSV PyPI archive.
- Accepted candidate (STEP 230A builder; STEP 230.1 independent review,
  ACCEPTED): manifest
  a2d62951f6199e79402ba764091133a853748154e1752fca6daf317bf19f9e4f over
  Dockerfile, pyproject.toml, uv.lock and tests/test_jd_analyst.py.
  crewai/crewai-cli/crewai-core 1.15.49, streamlit 1.68.0, pillow 13.0.0,
  mcp 1.30.0, uv 0.13.12, opentelemetry-api/sdk 1.45.3, filelock 4.3.2,
  pyasn1 0.6.5, certifi 2026.11.20, oauthlib 4.0.1; chromadb removed
  (absent from the lockfile; lancedb 0.42.1 and qdrant-client 1.14.3 are
  crewai's own default replacements).
- Independent re-audit (STEP 230.1, 2026-12-03 OSV snapshot): 77 -> 0
  unique advisories across the production closure and dev group,
  reproduced with an independently written matcher.
- Gates: Ruff clean; 506 tests passed, 0 failed, 0 skipped (Windows
  native, 1014 inherited warnings); compileall clean; real headless
  browser regression against the remediated runtime with mocked
  providers (four hint suppressions with positive/negative controls,
  keyboard and multiline input, mode reset, vacancy presentation);
  container starts offline, healthy and non-root.
- Redeployment (STEP 231 builder): the verified image (OCI digest
  sha256:dddfad4414574f65a506ac05afb9a998b1e3e5ddf6985fe4c7fe5e1d661cbd27)
  was published privately as tag step231-a2d62951f619 and deployed by
  immutable digest to revision crewai-job-search-00009-8s7 with IAP,
  ingress, IAM, secret references and runtime settings preserved;
  previous revisions remain available for rollback. Unauthenticated
  requests still redirect to Google sign-in (HTTP 302).
- Not established at this checkpoint: live compatibility of the upgraded
  runtime (established later; see Final release state), production
  readiness, and public-release readiness (blockers B1/B3 unchanged).

## OS Base-Layer Remediation Candidate (STEP 232)

The 18 already-published Debian fixes were taken up by a targeted
Dockerfile correction: one signed-repository update pass (`apt-get
update` plus `apt-get install --only-upgrade`) for exactly the six
affected binary packages - passwd, login.defs, openssl, libssl3t64,
openssl-provider-legacy, libzstd1 - upgraded in place to openssl
3.5.10-1~deb13u1, libzstd1 1.5.7+dfsg-1+deb13u1 and shadow
1:4.17.4-2+deb13u1 from Debian's trixie-security repository with
signature verification preserved. The dpkg inventory is 87 -> 87
packages: six upgrades, no additions, no removals, no distribution
upgrade. The Python dependency closure and application source are
unchanged (in-image pyproject.toml, uv.lock and streamlit_app.py hashes
equal the accepted candidate). The source-mapped OSV re-audit of the
corrected image reports 97 -> 79 unique Debian:13 advisories: all 18
targeted advisories are no longer applicable; 46 record no fixed
version and 33 record a fix Debian has not yet published for
Debian 13. The corrected candidate is built and locally verified
(non-root, offline healthy, unchanged runtime behavior) and awaits
independent acceptance, publication and redeployment; it was not
deployed at this checkpoint (it was deployed at STEP 233).

## Final Refinement Evidence (STEPS 235-236)

The authoritative course document (supplied by the human, 26,831 bytes,
SHA-256 2c6fb2ae79341e229d472aa40d6dca16db96f561240b9bad2b5ffcb37f7482c9)
was independently assessed (STEP 235) and structurally reconciled (STEP
235.2). Findings applied by the STEP 236 builder change:

- Course-required persistence restored: the orchestrator now writes
  report.md and resume_agent_output.txt after Crew execution and invokes
  the provided tracking helpers exactly as Task 12 specifies, using one
  isolated per-session temporary directory (ephemeral; no durable cloud
  storage; raw resume and bio inputs never stored).
- Manual-save adaptation superseded: the Save Preparation Materials
  button and the user-facing Application Preparation History interface
  were removed. The course requires automatic post-crew logging, not a
  manual control, and has no history UI. The multi-record CSV and its
  provenance column remain (E-009/E-019 retained in storage).
- Downloads grouped and extended: the four individual downloads are
  presented under a labeled "Download preparation materials" section
  with an additional "Download All Preparation Materials" in-memory ZIP.
- Branding: the owner-supplied original WebP assets are present
  unmodified under job_hunt_assistant/assets/branding/ as untracked
  working-tree files (no commit, staging, or push has been made; private
  GitHub synchronization remains a deferred gate); the header
  renders the banner region only (in-memory crop 699x155 from the
  699x354 source per the STEP 235.1 measurement) and the footer banner
  carries three clickable, keyboard-focusable overlays to the verified
  GitHub, LinkedIn, and Portfolio destinations.
- Structural conformity: 100% of the mandatory course structure is
  covered (STEP 235.2 matrix); the two MISSING runtime outputs were the
  only defects and are corrected by this change.

## Final Release State (STEPS 233-249)

- OS remediation (STEP 232 candidate) was accepted (STEP 232.1), deployed
  (STEP 233) and independently verified (STEP 233.1). The STEP 233 re-audit
  recorded 79 remaining Debian:13 advisories, none with a published Debian
  13 fix at that time, and 0 Python advisories.
- The final refinement (STEP 236) was deployed (STEP 237) and its hosted
  functional workflow was human-accepted.
- The single-column layout (STEP 244) moved Execution Mode into the main
  column and removed the sidebar.
- Responsive branding (STEPS 247-247.1): both banners follow the content
  width and the footer link overlays align with the artwork, verified by
  painted-pixel measurement and independently accepted.
- Deployment (STEPS 248-248.1): revision crewai-job-search-00014-tqp, 100%
  traffic, IAP-protected; crewai-job-search-00013-5d4 retained for rollback.
- Human hosted acceptance (STEP 249): 6 of 6 visual checks passed.
- Live generation (owner-reported across hosted acceptance exercises): three
  successful generations involving two distinct vacancies. The STEP 225
  exercise (announcement 894538900) is the one documented in detail above.
- Application engineering is accepted. Private GitHub synchronization,
  public-release readiness (including blockers B1 and B3) and LinkedIn
  publication are pending.

## Deferred Product Scope

V1 excludes application-level authentication, multi-user cloud persistence, automated
application submission, automated message sending, mobile clients,
customer billing and commercial SaaS infrastructure.

The [Career Intelligence AI roadmap](../README.md#roadmap--career-intelligence-ai-proposed-not-implemented)
describes a proposed successor. It is future work only, is not implemented, and creates no V1
requirement.
