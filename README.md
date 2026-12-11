# Federal Job Search & Application Assistant

A grounded, human-in-the-loop multi-agent system for federal job discovery and
application preparation, built on Educative's *Build a Multi-Agent Job Search
System with CrewAI and Python* project and extended with engineering
safeguards. It is powered by CrewAI, Google Gemini and USAJOBS.

**Release status (V1, 2026-12-10):** application engineering is accepted.
The final application runs on a private, IAP-protected Cloud Run
deployment that was independently verified and then accepted by a human
reviewer in the hosted environment (6 of 6 visual checks on the responsive
branding correction). Three successful hosted live generations, covering
two distinct vacancies, are owner-reported across the project's hosted
acceptance sessions; only the STEP 225 exercise is documented in detail.
This is a demonstrated V1 for review. It is not a production service; see
[Limitations](#limitations).

Still pending: private GitHub synchronization, public-release readiness
(including Educative redistribution rights and licensing, historical
disclosure review and approval, and a fresh security audit) and LinkedIn
publication. A public GitHub release remains a separate decision.

## What it does

1. Searches USAJOBS by keyword and location, and lists up to five
   announcements with their identifier, title, agency and location.
2. Lets the reviewer select one or more announcements and supply resume text
   and a short professional bio.
3. Runs three specialized CrewAI agents in sequence:
   - **JD Analyst**: a structured analysis of the vacancy.
   - **Resume/Cover Letter Agent**: a tailored resume summary and cover
     letter, grounded only in the supplied candidate facts.
   - **Messaging Agent**: a professional outreach draft under 150 words.
4. Shows every result as a draft for human review, then offers the four
   preparation materials as individual downloads plus one combined ZIP
   download. The course-required preparation outputs are written
   automatically to the session's own temporary storage after each
   successful generation. It never submits an application and never sends
   a message.

The interface is a single column with no sidebar; the **Execution mode**
choice sits in the main page. The owner's header and footer banners scale
with the content column, and the footer artwork carries three links
(GitHub, LinkedIn and Portfolio) that stay aligned with it.

The architecture and component boundaries are described in
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), and the requirement-by-requirement
status is in [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md).

## Execution modes

| Mode | Credentials | USAJOBS and Gemini calls | Purpose |
| --- | --- | --- | --- |
| Deterministic demo (default) | None | None | Reproducible reviewer walkthrough with clearly labeled synthetic jobs and drafts |
| Live | USAJOBS and Gemini | Only when you press **Search jobs** or **Generate Draft Materials** | Real retrieval and real generation |

Switching modes starts a fresh working context:
- Keyword and location return to `analyst` and `remote`.
- Resume and bio clear on screen and on the server.
- Results, selections and drafts clear.
- The automatic preparation outputs stay in the session's temporary
  storage (course-required records, not displayed in the interface);
  records from each mode keep their provenance in the CSV log.

## Reviewer access

### Hosted (private)

The hosted service runs on Google Cloud Run in a dedicated hosting project,
region `us-south1`. Identity-Aware Proxy
protects it, and only explicitly authorized Google accounts can open it;
unauthenticated requests are redirected to Google sign-in. Access is granted
by the owner and is not public.

### Local deterministic demo (no credentials)

Requires Python 3.12 and [uv](https://docs.astral.sh/uv/).

```powershell
uv sync --locked
uv run --locked streamlit run job_hunt_assistant/streamlit_app.py --server.address=127.0.0.1 --browser.gatherUsageStats=false
```

The app opens in deterministic demo mode. No key is needed and no network
request is made to USAJOBS or Gemini.

### Local live execution

Set these environment variables in your own shell. Never put them in a
committed file:

| Variable | Purpose |
| --- | --- |
| `USAJOBS_API_KEY` | USAJOBS Search API key |
| `USAJOBS_USER_AGENT` | USAJOBS-registered email used as the request user agent |
| `GEMINI_API_KEY` | Gemini Developer API key (default `GEMINI_AUTH_MODE=api_key`) |
| `GEMINI_AUTH_MODE` | Optional: `api_key` (default) or `adc` for Vertex AI |
| `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION` | Required only for `adc` |

Use the same local launch command, complete the preflight below, then
select **Live** under **Execution mode**. Use synthetic candidate data for reviewer
demonstrations. Missing credentials fail closed with a sanitized message.
For Vertex AI, configure Application Default Credentials in addition to the
project and location. The hosted acceptance exercised the API-key path.
Windows developers can optionally use the local
Credential Manager launcher, `python -m job_hunt_assistant.launch_windows`,
described in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

[Provider readiness preflight](#provider-readiness-preflight)

## Provider readiness preflight

Before Tier 1, every hosted live generation failed. The two failures with
status-capable diagnostics (STEPS 218 and 222) ended with HTTP 503; the
two earlier STEP 214 failures predate those diagnostics, so their status
is unknown. The separate human-run direct probe returned HTTP 503 on the free tier and
HTTP 200 with nonempty text on Tier 1 using the same probe configuration.
This supports the free-tier serving-context hypothesis. The historical
internal mechanism and per-attempt HTTP 504s remain unverified.

Before an authorized live deployment or demonstration, verify the following.

1. **Provider project.** For the default API-key path, identify the project
   that owns the key. For ADC, verify the explicit Vertex AI project and
   location. The provider project can differ from the hosting project.
2. **Billing.** Confirm the selected project's billing status and tier
   where applicable. A free-tier quota gives no serving-capacity guarantee.
   [Gemini API billing](https://ai.google.dev/gemini-api/docs/billing)
3. **Model access.** Confirm that the configured model, `gemini-3.8-flash`,
   is supported by the selected API and available to the project and
   location in use. [Gemini model reference](https://ai.google.dev/gemini-api/docs/models/gemini-3.8-flash)
4. **Credentials.** Verify the restricted API-key or explicitly configured
   ADC path without sharing or recording credential values. For the API-key
   path, restrict the key to the Generative Language API and use the local
   credential boundary or the hosted Secret Manager reference.
   [Application Default Credentials](https://docs.cloud.google.com/docs/authentication/application-default-credentials)
5. **Quota.** Check the project's current limits for the configured model.
   Size request and token quotas for the three-agent workflow and allowed
   retry attempts. [Gemini API rate limits](https://ai.google.dev/gemini-api/docs/rate-limits)
6. **Spending controls.** Confirm the prepaid balance and Gemini spend cap
   where applicable, and confirm the project budget alerts. Alerts are
   notifications. The spend cap can take time to take effect.
7. **Bounded generation check.** After explicit authorization for the live
   request and its cost, use one minimal direct request on the intended
   provider path with a synthetic prompt, a small output limit and one
   attempt. Require HTTP 200 and nonempty text. Record only sanitized
   outcomes. If the check fails, keep the demonstration in Demo mode.
8. **Timeout and retries.** Review the application's 60-second request
   timeout and three-attempt maximum per Gemini invocation. The application
   uses that retry budget only for eligible transient failures. Successful
   call timing and automatic retry counts were unavailable in STEP 226.

## Security boundaries

- Access is private through IAP. No application-level multi-user
  authentication exists.
- Hosted credentials are supplied through version-1 Secret Manager
  references. Keep credential values out of images, source, logs and
  generated materials.
- USAJOBS content, candidate text and model output are treated as untrusted
  data, never as instructions.
- Provider failures produce sanitized, value-free diagnostics with no raw
  provider bodies, keys or candidate content.
- Generated materials are drafts. Nothing is submitted, sent or contacted
  automatically, and no candidate qualification may be invented.
- The container runs as non-root user `appuser`. The registry is private.

## Operating costs

These are planning estimates; actual invoices are not verified.

- **Hosting (Cloud Run):** request-based with CPU throttling, scales to zero
  and has a configured revision maximum of one instance. Idle cost at zero
  instances is about USD 0.
- **Artifact Registry:** about 6.8 GB stored as of STEP 231, when one
  image added about 981 MB (roughly USD 0.10 per month above the free
  tier). Later releases added storage that has not been re-measured.
- **Gemini (Tier 1 Prepay):** billed per token on the key's project.
  Actual per-workflow usage and cost were unverified.
- **Controls:**
  - "CrewAI Job Search - Monthly USD 20", hosting project only, alerts at
    50/90/100%.
  - "EDUCATIVE-Gemini-Monthly-Budget", USD 5, Gemini project only.
  - An account-wide "$10 Monthly Budget Alert".
  - A USD 5 Gemini monthly spend cap (experimental; enforcement can lag
    about 10 minutes).
  - All budgets are alerts, not hard caps.

## Quality gates

```powershell
uv run ruff check .
uv run pytest
uv run python -m compileall job_hunt_assistant tests
```

The last recorded full-suite run (STEP 236, Windows-native Python) passed
512 tests with 0 failures. Later changes were limited to the interface and
its tests and were verified with Ruff and the focused interface test module
(45 passed at STEP 247) rather than a new full-suite run. Ordinary tests
never call live services.

The responsive branding was verified by measuring painted pixels in a real
browser at widths from 390 to 2560 CSS pixels, including the footer link
positions. Element-box measurements alone are not sufficient for this.

An independent OSV audit of the locked dependencies found 77 unique
advisories before remediation and 0 after (2026-12-03 public advisory
snapshot), and a STEP 233 re-audit still found 0.

## Limitations

- **Automatic persistence is temporary:** the course-required outputs
  (report.md, resume_agent_output.txt, the cover-letter artifact, and the
  applications_log.csv record) are written automatically to per-session
  temporary storage inside the container. They are not durable across
  Cloud Run instance replacement, are never displayed as a history
  interface, and never contain the raw resume or bio inputs.
- **Access model:** access depends on IAP. The service is single-operator,
  not a multi-user product.
- **Runtime identity:** the runtime service account still holds an
  inherited project-level Editor role.
- **Provenance:**
  - The deployed image is built from the accepted, uncommitted working tree
    and bound by SHA-256 content checks, not to a commit.
  - No SLSA attestation was established.
  - Base images are pulled by tag.
- **Container OS advisories:** the 18 Debian 13 advisories that had
  published fixes were remediated (six binary packages upgraded) and that
  image line is deployed. The STEP 233 re-audit (2026-12-05/06, public OSV
  data, source-mapped, indicative only, no vulnerability scanner) recorded
  79 remaining Debian:13 advisories, none with a fix then published for
  Debian 13. Advisory data ages, and no fresh audit was run for later
  releases; one is required before any public release.
- **Test portability:** three tests fail on a Linux host, all outside the
  deployed runtime. One Windows-only credential test performs an
  unconditional `win32cred` import and therefore fails on Linux hosts;
  it passes in the Windows-native suite. Pre-existing, unchanged. The
  two local Windows-launcher tests additionally require
  `USAJOBS_USER_AGENT` in the process environment, so they pass on Linux
  once that variable is set and fail without it; they exercise the
  developer-only launcher, which the container never imports. Pre-
  existing, unchanged.
- **Provider root cause:** the historical Gemini failure mechanism is
  strongly supported but not conclusively proven. The historical HTTP 504s
  are unexplained per attempt.
- **Spending:** budget alerts are notifications, not spending caps.
  Spending and prepaid balance are not verified.
- **Human review:** generated claims always need human review before any
  external use.
- **Live evidence scope:** three successful hosted live generations over
  two distinct vacancies are owner-reported across hosted acceptance
  exercises; only the STEP 225 exercise (announcement 894538900) is
  documented in detail. This is a small sample. Success-path latency and
  automatic retries were not measured.

## Project status and evidence

[docs/PROJECT_STATUS.md](docs/PROJECT_STATUS.md) records the story-by-story
history, the verification evidence and the current release state.
[docs/DEPLOYMENT_PLAN.md](docs/DEPLOYMENT_PLAN.md) and
[docs/CLOUD_RUN_IAP_SECURITY_COST_PLAN.md](docs/CLOUD_RUN_IAP_SECURITY_COST_PLAN.md)
describe the deployment and its security and cost plan.

## Roadmap — Career Intelligence AI (proposed, not implemented)

JOBSEARCH V1 is the accepted foundation. Career Intelligence AI would be a
separate future project. Everything below is **proposed future
work**. None of it is implemented, and it needs its own requirements, review
and authorization.

1. **ChatGPT-based prototype:** a conversational front end for exploring the
   workflow before committing to a new architecture.
2. **Multi-source job discovery adapters:** USAJOBS plus additional sources
   behind a common, validated adapter interface.
3. **Persistent candidate intelligence profile:** a durable, user-controlled
   profile of verified skills, experience and preferences, replacing pasted
   resume text.
4. **Evidence-based eligibility and suitability matching:** a match against
   stated requirements that cites the candidate evidence behind each
   conclusion.
5. **Tailored resumes, cover letters and outreach:** extends the current
   grounded drafting to full documents.
6. **Independent document quality assurance:** a separate review stage that
   checks factual grounding, tone and requirement coverage.
7. **DOCX/PDF exports and application tracking:** formatted exports and a
   durable tracker of each application's status.
8. **Human approval before external actions:** every submission or outreach
   stays behind an explicit human approval step.
