# Federal Job Search & Application Assistant

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB)
![CrewAI 1.15.49](https://img.shields.io/badge/CrewAI-1.15.49-FF5A5F)
![Gemini 3.8 Flash](https://img.shields.io/badge/Gemini-3.8%20Flash-4285F4)
![USAJOBS Search API](https://img.shields.io/badge/USAJOBS-Search%20API-0A6CFF)
![Streamlit 1.68.0](https://img.shields.io/badge/Streamlit-1.68.0-FF4B4B)
![Docker non-root](https://img.shields.io/badge/Docker-non--root-2496ED)
![Cloud Run IAP protected](https://img.shields.io/badge/Cloud%20Run-IAP%20protected-4285F4)
![pytest 512 passed](https://img.shields.io/badge/pytest-512%20passed%20%28Step%20236%29-brightgreen)
![Ruff checked](https://img.shields.io/badge/Ruff-checked-brightgreen)

A grounded, human-in-the-loop multi-agent system for federal job discovery and
application preparation. It retrieves USAJOBS announcements, coordinates three
sequential CrewAI specialists with Google Gemini, and produces four reviewable
drafts with individual and combined ZIP downloads.

## Executive Summary

**What.** A Streamlit application that turns a human-selected federal vacancy,
resume text and professional bio into a structured job analysis, tailored resume
summary, cover letter and professional outreach draft.

**How.** Explicit reviewer actions select deterministic demo or live execution.
Live mode retrieves up to five USAJOBS announcements and runs **JD Analyst →
Resume/Cover Letter Agent → Messaging Agent** through CrewAI's sequential
process. Resume text alone grounds resume/cover-letter claims; the bio alone
grounds outreach claims. Generated content remains untrusted until human review.

**Why.** The project demonstrates practical agent orchestration without giving
model output authority over candidate facts or external actions. It never
submits an application, sends a message or contacts an employer.

**Proof.** The last recorded full-suite run passed **512 tests** with Ruff and
compileall (Step 236); a later focused interface run passed **45 tests** (Step
247). The accepted application was deployed to private Cloud Run, independently
verified operationally, and human-accepted in the hosted environment. Three
hosted live generations over two vacancies are **owner-reported**; only Step 225
is documented in detail.

**Status.** V1 application engineering is accepted. Private GitHub `main` is
synchronized at `b4b7702`. Public repository publication, public-release
readiness and LinkedIn publication remain pending. This is an IAP-protected
demonstration, not a public or production-certified service.

---

## Architecture

![JOBSEARCH architecture: an authorized operator uses IAP to reach a Docker-based Cloud Run service. Streamlit separates no-call deterministic execution from explicit live USAJOBS retrieval and sequential CrewAI generation through Gemini. Secret Manager provisions credentials. Four drafts require human review before four individual downloads or a combined ZIP; preparation records use session-isolated temporary storage.](assets/architecture.png)

The diagram distinguishes execution/data flow, human authority and credential
provisioning. Deterministic mode bypasses USAJOBS, CrewAI inference and Gemini;
live calls occur only after the matching reviewer action. Agents run
**sequentially**, not concurrently. The authoritative design record is
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

Reproduce the PNG with the retained Pillow script:

```bash
python3 scripts/generate_architecture.py
```

The generator uses the local DejaVu Sans font set and writes
`assets/architecture.png`. No cloud or provider access is required.

---

## Start Here / Reviewer Path

1. **Run the deterministic demo** using [Run Locally](#run-locally). It needs no
   credentials and makes no USAJOBS, Gemini or other network request.
2. **Search synthetic jobs**, select one or more announcements, and inspect the
   clearly labeled deterministic drafts.
3. **Review all four materials** and exercise the four individual downloads and
   the combined ZIP. Drafts require human review before any external use.
4. **Inspect the engineering evidence** in [Testing and Verification](#testing-and-verification),
   [Verified Cloud Deployment](#verified-cloud-deployment), and
   [Evidence and Limitations](#evidence-and-limitations).
5. **Use live mode only with your own configured credentials and explicit
   authorization.** The hosted application does not offer visitor BYOK and is
   not anonymously accessible.

The interface is a responsive single column with execution controls in the main
page. Switching modes clears working inputs, results, selections and drafts;
existing session-local preparation records retain their mode provenance.

## Key Capabilities

| Capability | Delivered behavior |
| --- | --- |
| Federal vacancy discovery | Authenticated USAJOBS keyword/location search; up to five validated announcements with identifier, title, agency and location |
| Human selection | One or more retrieved vacancies; selection alone never starts generation |
| Sequential agent workflow | Structured JD analysis → grounded resume summary and cover letter → outreach draft under 150 words |
| Candidate-fact grounding | Resume is the sole candidate source for Resume/Cover Letter; bio is the sole candidate source for Messaging |
| Deterministic review | Synthetic jobs and drafts by default; no credentials, network calls or provider spend |
| Review and export | Four visible drafts, four safe-named text downloads and one in-memory ZIP containing exactly those materials |
| Preparation records | Automatic report, resume-agent output, timestamped cover-letter artifact and CSV record in isolated per-session temporary storage |
| Private hosted review | Non-root Docker image on Cloud Run behind direct Identity-Aware Proxy |

## Technology Stack

| Area | Technology |
| --- | --- |
| Language and environment | Python `>=3.12,<3.14`; Python 3.12 container; uv lockfile |
| Agent orchestration | CrewAI 1.15.49, `Process.sequential`, explicit `Task.context` dependencies |
| Model integration | Gemini 3.8 Flash through LangChain `ChatGoogleGenerativeAI` 4.4.1 |
| Vacancy retrieval | USAJOBS Search API through `requests` 2.34.2 |
| Reviewer interface | Streamlit 1.68.0 |
| Packaging and hosting | Docker, non-root `appuser`, Google Cloud Run, direct IAP |
| Hosted credentials | Google Secret Manager version-1 references |
| Quality tooling | pytest 9.1.1, Ruff 0.17.0, compileall |
| Diagram | Pillow-generated PNG with retained Python source |

Versions name the committed lockfile or accepted source configuration; they do
not imply compatibility with every version permitted by the declaration ranges.

## Production-Grade Engineering

- **Application-owned authority.** Trusted prompts, candidate sources and
  external content occupy separate, collision-checked regions. URLs and
  embedded instructions are treated as data, never followed or executed.
- **Validated handoffs.** Native sequential CrewAI tasks pass explicit upstream
  outputs only after guardrail validation. Generated context cannot establish
  new candidate facts.
- **Bounded providers.** USAJOBS uses explicit connection/read timeouts, TLS
  verification, no redirects and no automatic demo fallback. Gemini uses a
  60-second attempt timeout and at most three application attempts only for
  eligible transient failures.
- **Safe failure boundaries.** Configuration, retrieval, model and workflow
  errors use sanitized diagnostics without credentials, candidate text or raw
  provider bodies.
- **No replay database.** A narrow compatibility boundary disables CrewAI's
  implicit SQLite replay handler and its working-directory artifacts.
- **Safe artifacts.** Download names exclude candidate and model text; the ZIP
  is built in memory. Preparation outputs use fixed or random-safe paths.
- **Reproducible packaging.** The container installs the locked production
  dependency set, runs as UID 10001 and starts Streamlit on the platform port.

## Security and Trust Boundaries

| Boundary | Enforced posture |
| --- | --- |
| Hosted access | Direct IAP permits only explicitly authorized Google accounts; unauthenticated requests redirect to Google sign-in |
| Credentials | Environment-based locally; Secret Manager references in the accepted hosted deployment; never embedded in source or images |
| Candidate data | Resume and bio are inputs to their designated stages, not instructions; raw values are not written to preparation records |
| External content | USAJOBS fields, upstream generated text and Gemini output remain untrusted until validated and reviewed |
| External actions | No submission, send, contact, tool execution, delegation or automated external-state change |
| Storage | Per-session temporary directories; no durable cloud database, shared history interface or cross-session artifact access |
| Authentication options | API-key path accepted in hosted use; explicit ADC/Vertex configuration implemented and tested offline, not live-exercised |
| Runtime | Non-root container and private Artifact Registry; no application-level multi-user authentication |

This is containment and defense-in-depth, not a claim of prompt-injection
immunity or security certification. Use synthetic candidate data for reviews.

## Testing and Verification

Credential-free quality commands:

```powershell
uv run ruff check .
uv run pytest
uv run python -m compileall job_hunt_assistant tests
```

| Evidence class | Accepted result |
| --- | --- |
| Deterministic and automated tests | Last full Windows-native run: **512 passed**, Ruff and compileall clean (Step 236) |
| Focused interface regression | **45 passed** after the final presentation changes (Step 247); no new full-suite run was claimed |
| Independent technical acceptance | Release documentation and deployment were independently reviewed and reconciled |
| Independent operational acceptance | Cloud Run revision, IAP behavior, runtime configuration and startup verified in Step 248.1 |
| Human hosted acceptance | Step 249 responsive-branding review: 6 of 6 visual checks accepted by the human reviewer |
| Human-reported live generation | Three hosted generations over two vacancies are owner-reported; only Step 225 has detailed evidence |

Ordinary tests use synthetic data, mocked/fake provider seams and network
containment; they do not call live services. Responsive branding was measured
using painted pixels in a real browser from 390 to 2560 CSS pixels, including
footer-link positions. Step 253 is documentation-only: it does not rerun or
replace these accepted checks.

**Dated dependency result.** An independent OSV audit found 77 unique Python
advisories before remediation and zero afterward against the 2026-12-03 public
snapshot; the Step 233 re-audit still found zero. Advisory data ages, and a fresh
audit remains required before public release.

## Verified Cloud Deployment

- **Revision:** `crewai-job-search-00014-tqp`, Ready with 100% traffic in the
  accepted Step 248/248.1 record.
- **Access:** private, direct-IAP-protected Cloud Run in `us-south1`; no public
  application URL is published here.
- **Image:** deployed by immutable digest from a private Artifact Registry;
  source and deployed application content were SHA-256 bound.
- **Runtime:** locked dependencies, non-root user, version-1 Secret Manager
  references, request-based scaling with zero minimum and configured maximum
  one instance.
- **Rollback:** `crewai-job-search-00013-5d4` remained Ready and retained in the
  accepted deployment record.

These are verified deployment facts, not production readiness, SLA, load,
cost or public-availability claims. See the
[final as-deployed record](docs/DEPLOYMENT_PLAN.md#17-final-as-deployed-record-steps-248-249).

## Run Locally

Requires Python 3.12 and [uv](https://docs.astral.sh/uv/):

```powershell
uv sync --locked
uv run --locked streamlit run job_hunt_assistant/streamlit_app.py --server.address=127.0.0.1 --browser.gatherUsageStats=false
```

The application starts in deterministic demo mode. No key is required and no
USAJOBS or Gemini request is made.

For explicitly authorized local live execution, set values in your own shell;
never commit them:

| Variable | Purpose |
| --- | --- |
| `USAJOBS_API_KEY` | USAJOBS Search API key |
| `USAJOBS_USER_AGENT` | USAJOBS-registered email used as request user agent |
| `GEMINI_API_KEY` | Gemini Developer API key for the default API-key path |
| `GEMINI_AUTH_MODE` | Optional: `api_key` (default) or `adc` |
| `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION` | Required only for explicit ADC/Vertex mode |

Select **Live** under **Execution mode**, then use **Search jobs** or **Generate
Draft Materials**. Missing credentials fail closed. ADC mode additionally
requires Application Default Credentials; there is no automatic authentication,
provider or paid-API fallback. The hosted acceptance exercised the API-key path.
Windows developers can optionally use the local-only Credential Manager launcher
described in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

### Provider Readiness Preflight

Before an authorized live demonstration, verify the provider project, billing
and tier, configured model availability, restricted credentials, current quotas,
spending controls and applicable timeout/retry budget. Use a minimal synthetic
provider check only with separate authorization for its request and cost; if it
does not return HTTP 200 with nonempty text, remain in demo mode. Budget alerts
are notifications, not hard caps. Historical free-tier HTTP 503 results and
Tier 1 HTTP 200 results support—but do not conclusively prove—the serving-context
hypothesis; historical per-attempt HTTP 504s remain unexplained.

## Repository Layout

```text
crewai-job-search-system/
├── assets/architecture.png          # recruiter-facing system diagram
├── scripts/generate_architecture.py # reproducible Pillow diagram source
├── job_hunt_assistant/
│   ├── streamlit_app.py             # presentation, selection, review, downloads
│   ├── orchestrator.py              # sequential Crew and validated handoffs
│   ├── agents/                      # JD, Resume/Cover Letter, Messaging
│   ├── utils/                       # configuration, providers, retrieval, tracking
│   └── assets/branding/             # owner-supplied responsive artwork
├── tests/                           # deterministic, offline test suite
├── docs/                            # architecture, requirements, status, deployment
├── Dockerfile                       # locked, non-root Cloud Run image
└── pyproject.toml, uv.lock          # declared and locked dependencies
```

## Documentation / Deep Dives

| Document | Purpose |
| --- | --- |
| [Architecture](docs/ARCHITECTURE.md) | Frozen component, workflow and trust boundaries |
| [Requirements](docs/REQUIREMENTS.md) | Course and engineering requirement traceability |
| [Project Status](docs/PROJECT_STATUS.md) | Dated implementation and acceptance history |
| [Deployment Plan](docs/DEPLOYMENT_PLAN.md) | Deployment procedure and final as-deployed record |
| [Cloud Run + IAP Security/Cost Plan](docs/CLOUD_RUN_IAP_SECURITY_COST_PLAN.md) | Historical planning, research and controls; read current deployment status above |

## Evidence and Limitations

- **Live evidence scope:** three successful hosted live generations over two
  distinct vacancies are owner-reported; only Step 225 (announcement 894538900)
  is documented in detail. This is a small sample. Success-path latency and
  automatic retry counts were not measured.
- **Temporary persistence:** preparation outputs are automatic but ephemeral,
  isolated per session and never shown as a history interface. They can
  accumulate during an instance lifetime and disappear on recycling; raw resume
  and bio inputs are not stored in them.
- **Access and tenancy:** the service is single-operator behind IAP, not a
  multi-user product. No anonymous access or visitor BYOK is provided.
- **Runtime identity:** the accepted deployment's runtime service account still
  holds an inherited project-level Editor role.
- **Provenance:** the deployed image was bound to the accepted application
  working-tree content by SHA-256, not to a commit. No SLSA attestation was
  established; base images were pulled by tag.
- **Container OS advisories:** 18 Debian 13 advisories with published fixes were
  remediated through six binary package upgrades. The Step 233 re-audit
  (2026-12-05/06, public OSV source mapping, indicative rather than scanner-grade)
  recorded 79 remaining Debian:13 advisories, none with a fix then published for
  Debian 13. No fresh audit was run for later releases; one is required before
  public release.
- **Test portability:** three pre-existing tests fail on an unconfigured Linux
  host, all outside deployed runtime code: one unconditional Windows-only
  `win32cred` import and two local-launcher tests that require
  `USAJOBS_USER_AGENT`. The Windows-native full suite passed; the two launcher
  tests pass on Linux when that variable is set.
- **Provider root cause:** the historical Gemini failure mechanism is strongly
  supported but not conclusively proven. Generated semantic quality and factual
  grounding still require human verification.
- **Cost:** budgets are alerts, not caps. Actual spending, prepaid balance and
  per-workflow Gemini cost are unverified. Registry storage was about 6.8 GB at
  Step 231 and later releases were not re-measured.
- **Release lifecycle:** public-release readiness still requires Educative
  redistribution/licensing resolution, historical disclosure approval and a
  fresh security audit. Public GitHub publication and LinkedIn publication are
  pending; the complete project lifecycle is not closed.
- **Future scope:** Career Intelligence AI and any submissions, outreach,
  durable profiles, additional sources, document-quality agents or DOCX/PDF
  exports are proposed future work, not implemented V1 capabilities.

---

Developed from Educative's *Build a Multi-Agent Job Search System with CrewAI and
Python* and extended with independent architecture, grounding controls,
sequential orchestration, deterministic review, secure deployment and evidence
classification. This independent application is not affiliated with or endorsed
by the U.S. government, USAJOBS, Google or Educative.
