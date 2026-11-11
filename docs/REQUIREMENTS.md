# Requirements Traceability

## Authority

Educative's Build a Multi-Agent Job Search System with CrewAI and Python
is the authoritative source specification.

Engineering enhancements are additive and must not omit, weaken, or
silently replace source requirements.

## Course Requirements

| ID | Requirement | Status |
| --- | --- | --- |
| C-001 | Retrieve authenticated USAJobs results by keyword and location | Implemented; offline verified; controlled live success supplied in Story 3 acceptance |
| C-002 | Use Google Gemini as the project LLM | JD Analyst tested offline; human-supplied direct provider success; realistic live analysis pending |
| C-003 | Use LangChain ChatGoogleGenerativeAI | Direct integration via CrewAI adapter verified offline |
| C-004 | Implement the JD Analyst agent and task | Implemented; real Agent/Task construction and fake-model execution verified |
| C-005 | Produce structured job-analysis and report output | Markdown contract/structural guardrail tested offline; live report and persistence pending |
| C-006 | Implement Resume/Cover Letter agent and required output markers | Implemented; real Agent/Task and fake-model execution verified offline; live acceptance pending |
| C-007 | Implement Messaging agent with outreach under 150 words | Implemented; deterministic word-limit guardrail and fake-model Task execution verified; live acceptance pending |
| C-008 | Execute all three specialized agents through CrewAI | Sequential Crew implemented; offline execution and explicit dependencies tested in Story 6; live acceptance open |
| C-009 | Accept dynamic job_data, resume_text, and user_bio | Orchestrator accepts all four inputs and Story 8 feeds them from the interface; live semantic acceptance pending |
| C-010 | Provide Streamlit keyword, location, resume, and bio inputs | Implemented in Story 8; the inputs exist and are tested through Streamlit's own harness |
| C-011 | Fetch top five jobs and support one or more selections | Implemented in Story 8 with the accepted retrieval seam, five synthetic demo records, and explicit single or multiple selection; live UI integration acceptance still open |
| C-012 | Persist resume-summary history and cover-letter artifacts | Story 7 persistence consumed from Story 8 with explicit save controls; records describe preparation only |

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
| E-008 | Provide downloadable generated materials | Deterministically implemented in Story 8: downloadable cover letter, resume summary, job analysis, and outreach draft with safe file names |
| E-009 | Retain multiple application-preparation records | Story 7 append-only history plus Story 8 histories presented as Application Preparation History |
| E-010 | Support user-provided candidate profile and resume | Story 8 accepts reviewer-supplied resume text and professional bio and passes them through grounding |
| E-011 | Provide reviewer-visible UI guidance and working results | Implemented in Story 8: mode banner, workflow guidance, and working deterministic and live results |
| E-012 | Use type hints, Google-style docstrings, Ruff, pytest, and compile checks | Story 8 extends established offline quality gates with Streamlit harness tests |
| E-013 | Keep ordinary tests independent of live external services | Story 8 uses Streamlit's AppTest harness, mocked accepted seams, and existing external-network guards |
| E-014 | Never describe generated materials as submitted applications | Drafting/messaging contracts plus Story 7 records and Story 8 wording describe preparation only; no apply, submit, or send control exists in the interface |
| E-015 | Deploy the verified V1 web application | Planned |
| E-016 | Support explicitly selected ADC/Vertex authentication alongside the course Gemini API-key path | Implemented; deterministic/offline tests; live inference pending |
| E-017 | Provide an optional local-only Windows Credential Manager launch boundary for the developer | Implemented with a fake-seamed deterministic suite; optional, local-only, and never a core dependency; live startup and one operator-observed authenticated USAJobs search verified through the accepted launcher and interface, not independently authenticated; Gemini generation, persistence, and outreach outside the verified scope |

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
no-credential reviewer path whose retrieval, generation, review, save, and
download surfaces need no provider call and carry an explicit synthetic
provenance label, and an explicit live mode that reaches the accepted
USAJobs, CrewAI, and tracking seams only on a reviewer action. Keyword,
location, resume, and bio inputs are tested; generation is explicit and
failure-isolated per selection; a successful generated result never persists
implicitly, and only Save Preparation Materials writes through the accepted
Story 7 layer. Every generated block is labeled a draft for human review, and
there is no apply, submit, or send control. Downloads cover the cover letter,
resume summary, job analysis, and outreach draft, with file names reduced to
fixed fragments and safe identifiers. History is rendered from
`read_application_history(...)` and labeled Application Preparation History.
`tests/test_streamlit_app.py` covers these surfaces through Streamlit's AppTest
harness: import safety, dual-mode behavior, inputs, five-result and empty
result behavior, content-safe errors, one-or-more selection, explicit
generation and save boundaries, no-duplicate persistence on rerun, download
availability and name safety, history wording and path absence, candidate input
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

## Deferred Product Scope

V1 excludes authentication, multi-user cloud persistence, automated
application submission, automated message sending, mobile clients,
billing, and commercial SaaS infrastructure.
