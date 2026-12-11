# Deployment Plan — CrewAI Job Search System

## 1. Status and authority

Status (2026-12-10, STEPS 248-249): DEPLOYED AND HOSTED-ACCEPTED (V1
DEMONSTRATION). Private Cloud Run plus direct IAP, revision
crewai-job-search-00014-tqp at 100% traffic. Production readiness NOT
ESTABLISHED. See section 17 for the current as-deployed record; sections
13-16 are dated checkpoints.

Historical status (before STEP 212): CLOUD RUN + DIRECT IAP ARCHITECTURE
APPROVED; LOCAL DOCKER VERIFIED; CLOUD DEPLOYMENT NOT AUTHORIZED.
Sections 2-9 and 11-12 preserve the historical plan. Use section 10
for the blocker history, section 13 for the reviewer procedure and section
17 for the deployed state. The historical commit-matching criterion predates
the accepted working-tree content binding documented in section 13.

This document describes a private, single-operator deployment of the
existing Streamlit application.

It does not itself authorize provisioning, deployment, cloud
expenditure, credential changes, publication changes, or production
release; each of those was, and remains, separately authorized.

Historical source baseline before cloud deployment:
69625ab78df31d8b500c8c7cefa5fa91f0099c45

This accepted baseline includes the independently reviewed Streamlit
session-isolation correction. It does not establish cloud deployment
acceptance, live-provider acceptance, or production readiness.

## 2. Deployment objective

Provide an access-restricted, reviewer-visible demonstration of the
existing application with deterministic Demo and Live/BYOK modes.

The deployment must not imply successful live Gemini acceptance,
complete external integration, or production readiness.

## 3. Application and runtime

Application entrypoint:
job_hunt_assistant/streamlit_app.py

Use the existing Python application and committed uv.lock.

The deployment implementation must verify the actual container
startup command, package installation method, Python compatibility,
and Streamlit runtime configuration before execution.

The local Windows Credential Manager launcher is excluded.

## 4. Hosting architecture

Target: private container-based hosting.

Provider: Google Cloud Run with direct Identity-Aware Proxy (IAP), selected as the intended private-access architecture. Actual provider configuration, access enforcement, compatibility, and costs remain unverified.

Required hosting capabilities:

- Provider-managed authenticated access.
- No unauthenticated public application endpoint.
- Restricted operator access.
- HTTPS access to the application.
- Reproducible deployment from an accepted commit.
- Controlled configuration and operational logs.
- Ability to disable or remove the deployment.

Google Cloud Run with direct IAP is the selected architecture.
Provider compatibility, access controls, configuration, and
costs must be independently verified before deployment.
Local Docker packaging is authorized and verified; cloud
provisioning, deployment, billing changes, and production
release require separate explicit owner authorization.

## 5. Reviewer execution mode

The application preserves two established execution modes:

- **Deterministic Demo:** Synthetic data, no provider credentials,
  no external provider calls, and reproducible reviewer workflows.
- **Live/BYOK:** Explicit operator selection, required credentials,
  validated provider boundaries, and existing application guardrails.

The proposed Cloud Run deployment must preserve both modes.
Cloud compatibility does not itself establish live readiness.
Live Gemini acceptance gates for Stories 3-6 remain open.

The initial deployment is private and single-operator through
direct IAP. No application-level multi-user authentication is
introduced in V1.

Before enabling cloud live operations, verify credential delivery,
session and data isolation, external-action boundaries, and cost
controls. Do not place BYOK secrets in source control, logs,
persistent application artifacts, or shared session storage.

Cloud provisioning, deployment, spending, and publication require
separate explicit human authorization.

## 6. Data and persistence

The initial deployment must not accept or persist real resumes,
personal profiles, private job-search histories, or other sensitive
user information.

Use synthetic demonstration data only.

Any filesystem-backed demonstration artifacts are ephemeral.
Durability, backup, and multi-instance consistency are not assumed.

The accepted Streamlit implementation uses distinct temporary storage
directories for independent Streamlit sessions, retained across reruns
and mode changes. Offline regression tests verify that saved history,
preparation artifacts, and rendered job titles are not exposed across
independent sessions. Storage-creation failures produce sanitized
application errors without exposing filesystem paths or OS diagnostics.

This is offline application-level acceptance, not evidence of Cloud Run
session behavior or deployed multi-instance isolation.

Session directories are allocated even for read-only sessions and have
no reliable application-level teardown guarantee. Directories can
accumulate during an instance lifetime. Their contents are ephemeral
and may be lost after instance recycling or session restart.

Before deployment, verify all application write paths against the
container runtime, bound instance memory and temporary-storage use,
assess lifecycle and cleanup controls, and independently verify session
isolation in the deployed environment. Use synthetic data only.

## 7. Security boundaries

- No application-level multi-user authentication is added to V1.
- Private access must be enforced by the hosting platform.
- No secrets are embedded in images, source files, or logs.
- No Windows Credential Manager dependency is permitted.
- No unauthenticated public application exposure is permitted.
- No automatic external outreach or application submission.
- Human review and approval boundaries remain authoritative.

## 8. Implementation sequence — proposed, not authorized

1. Select a hosting provider and verify private-access capabilities.
2. Confirm cost limits and the operator access mechanism.
3. Review the existing application's container/runtime compatibility.
4. Prepare minimal reproducible deployment configuration.
5. Run native quality gates and security acceptance checks.
6. Obtain explicit human authorization for provisioning/deployment.
7. Deploy the dual-mode reviewer application; keep cloud live operations disabled until their security and acceptance gates are verified and separately authorized.
8. Verify authentication, functionality, data handling, and rollback.
9. Capture sanitized deployment evidence.
10. Reconcile project status and release claims.

No step in this sequence authorizes execution by itself.

## 9. Deployment acceptance criteria

Deployment acceptance requires independent evidence that:

- The deployed commit matches the accepted candidate.
- Unauthenticated users cannot access the application.
- The authorized operator can access the application over HTTPS.
- The Streamlit interface runs successfully.
- Synthetic reviewer workflows produce visible results.
- No live-provider calls occur in deterministic mode.
- No real personal data or credentials are required.
- Ephemeral storage limitations, temporary-directory accumulation,
  session-restart data loss, and instance lifecycle controls are
  accurately documented and operationally assessed.
- Operational errors do not expose secrets.
- The deployment can be safely disabled or rolled back.

## 10. Open blockers and exclusions

Original status (kept for history):
- Stories 3–6 live Gemini acceptance: OPEN / UNWAIVED /
  EXTERNAL_PROVIDER_AVAILABILITY_BLOCK.
- Live messaging semantic acceptance: OPEN.
- Production readiness: NOT ESTABLISHED.
- Deployment: NOT STARTED.

Current status (STEP 227):
- Stories 3–6 live Gemini acceptance: human-accepted in the hosted
  session of STEP 225, covering one vacancy and a full three-agent
  generation. The direct probe succeeded after Tier 1 was enabled on
  the key's project (STEPS 223.5-223.7). The historical provider
  mechanism remains unverified.
- Live messaging semantic acceptance: human-reviewed in STEP 225.
- Deployment: COMPLETE (STEP 224, independently reviewed in STEP 224.1).
- Production readiness: NOT ESTABLISHED.

## 11. Release decision

A successful deterministic reviewer deployment may establish
deployment evidence for that limited mode only.

It must not be described as proof of live Gemini functionality,
complete end-to-end production operation, or production readiness.

Further implementation requires its own approved scope and
appropriate human authorization.

## 12. Approved hosting direction and local packaging evidence

The owner selected Google Cloud Run with direct IAP as the intended
private, single-operator deployment architecture. This selection
does not establish that the service is configured, deployed,
accessible only to authorized users, or production-ready.

The provisional operating-cost target is USD 5 per month.
This is a planning target, not a verified estimate, budget
authorization, spending approval, or guaranteed cost ceiling.

Local Docker packaging was verified and committed on
feature/jobsearch-cloud-run-container at
905eb39f56727539d5ff252d87b8f1b29501a0c0.

Verified local evidence includes:

- Successful Linux container image build.
- Nonroot application runtime (UID 10001).
- Streamlit health endpoint responding successfully.
- Deterministic synthetic job search returning five results.
- Selection of one job and generation of one draft result.
- Explicit save producing one preparation artifact.
- Application history retrieval returning one record.
- Successful standard-container storage write/read/cleanup.
- Network-isolated deterministic acceptance testing.
- Verified packaging file hashes and clean post-commit state.

These results establish local container functionality only.
The earlier local Docker acceptance exercised filesystem-backed
artifacts and history under /app/job_hunt_assistant/data. That
evidence establishes local container functionality, not the
subsequently accepted Streamlit session-isolation behavior.

The accepted Streamlit application now explicitly routes its
preparation artifacts and history to session-scoped temporary
directories. Offline tests establish independent-session isolation,
rerun stability, mode-switch stability, and sanitized storage
failure behavior.

Container-local storage remains ephemeral. Durability, backup,
cross-instance consistency, deployed session isolation, and
instance-level resource lifecycle behavior are not established.

Before cloud deployment, independently verify direct IAP
availability and configuration, authenticated-only access,
Cloud Run ingress restrictions, Streamlit session behavior,
ephemeral data isolation, cost controls, and rollback.

The deployment target preserves deterministic Demo and Live/BYOK
capabilities. Cloud live execution remains gated. Live Gemini
acceptance for Stories 3-6
remains OPEN / UNWAIVED, and live messaging semantic
acceptance remains OPEN.

No cloud resources, credentials, billing changes, remote
publication, or production release are authorized by this
documentation update.

## 13. As-deployed record (STEPS 224-226)

Dated checkpoint; section 17 records the current deployment.

Target:
- the dedicated hosting project (identifier withheld from the repository)
- region us-south1
- service crewai-job-search
- the IAP-protected Cloud Run service URL (withheld from the repository)

Revision crewai-job-search-00008-44h serves 100% of traffic. Revisions
00001-9l5 through 00007-s2q are retained for rollback.

Image and provenance:
- Private Artifact Registry repository jobsearch-containers, tag
  crewai-job-search-step224-a299e6c51069.
- OCI index
  sha256:c01bbbf5a7ddbb0490f549e6e75dd9a0fa32c00d115ce32d33350cc379b3ec12
  and linux/amd64 manifest
  sha256:f7cfb299248e2eb9ac0fa4e2adad6006979cf7d97fa61b968816fc26ea3b9576.
- Built locally from an 18-file context (manifest a4221542...) that is
  SHA-256-bound to the accepted, uncommitted working-tree candidate
  a299e6c5....
- Not commit-bound. No SLSA attestation. Base images pulled by tag
  (python:3.12-slim resolved to sha256:5b5fe805...).

Runtime configuration:
- 1 CPU, 1 GiB memory, concurrency 80, request timeout 3600 s
- revision maxScale 1, service maxScale 20, no minScale
- CPU throttling and startup boost on; no volumes
- the project's default Compute Engine runtime service account (identifier withheld)
- GEMINI_AUTH_MODE=api_key
- GEMINI_API_KEY, USAJOBS_API_KEY and USAJOBS_USER_AGENT as Secret
  Manager references pinned to version 1
- application settings: gemini-3.8-flash, 60-second timeout,
  3 application attempts

Access and security:
- IAP enabled, ingress all. Unauthenticated requests are redirected to
  Google sign-in (HTTP 302).
- Cloud Run invoker: IAP service agent only. IAP accessor: one authorized
  human.
- No public principals; the registry is private.
- The runtime service account keeps an inherited project-level Editor
  role. This is a documented limitation and was not changed.

Reviewer procedure:
1. The authorized reviewer signs in through IAP.
2. Use deterministic Demo mode with synthetic data. Demo requires no
   USAJOBS or Gemini credentials or calls.
3. With separate authorization for live calls and cost, complete the
   [provider readiness preflight](../README.md#provider-readiness-preflight)
   before using Live mode. See [requirements](REQUIREMENTS.md#engineering-requirements)
   (E-025).
4. Every action is explicit, every result is a draft, and nothing is
   submitted or sent.

Rollback: route 100% of traffic to a retained Ready revision (for
example 00007-s2q) under separate authorization.

Costs:
- Cloud Run scales to zero.
- Artifact Registry holds about 5.8 GB (the STEP 224 image added about
  981 MB, roughly USD 0.10/month).
- Gemini is billed per token on Tier 1 Prepay in the separate Gemini
  provider project that owns the API key.
- Budgets (alerts only, not caps): USD 20 for the hosting project, USD 5
  for the Gemini project, and a USD 10 account-wide alert. The USD 5
  Gemini spend cap has enforcement latency.
- Actual spend and prepaid balance are unverified.

Data: preparation history and artifacts use per-session temporary
storage inside the container. They are not proven durable across instance
replacement. The section 6 rule still applies: use synthetic
demonstration data only.

Hosted acceptance (STEP 225, human, 2026-11-30): 11/11 checks passed,
including:
- live USAJOBS retrieval of 2 of 2 vacancies
- announcement 894538900, Program Analyst, Veterans Health
  Administration
- a full live three-agent generation
- four downloads received and reviewed
- a live preparation record at 22:23:45Z
- Demo/Live reset and history isolation
- no manual retries or external submissions reported

Hosted procedure for the final refinement (written before its deployment;
since completed, see section 17): it is verified with the updated
procedure: the four preparation-material downloads and
the combined "Download All Preparation Materials" ZIP replace the saved-
record and history-isolation checks (the manual save control and the
history interface no longer exist); the automatic course-required
persistence writes report.md, resume_agent_output.txt, the cover-letter
artifact, and one applications_log.csv record into the session's
ephemeral storage after each successful generation (never the raw resume
or bio); and the approved personal branding header/footer render with
the three functional footer links (GitHub, LinkedIn, Portfolio) at
desktop and mobile widths without distortion. All prior boundaries
(synthetic data only, provider preflight, spending controls, sanitized
diagnostics) continue to apply.

STEP 226 read-only diagnostics found zero HTTP 4xx/5xx responses, zero
WARNING-or-higher entries and zero Gemini failure markers for the
revision in that window. Request and WebSocket timings did not establish
generation latency or the number of automatic provider retries. The
historical HTTP 504s remain unverified per attempt.

## 14. Dependency-remediation redeployment (STEP 231)

Accepted candidate: manifest
a2d62951f6199e79402ba764091133a853748154e1752fca6daf317bf19f9e4f over
Dockerfile, pyproject.toml, uv.lock and tests/test_jd_analyst.py
(independently reviewed and accepted in STEP 230.1). The remediation
resolves 77 unique locked-dependency advisories (STEP 229 baseline,
9 CRITICAL / 33 HIGH / 31 MODERATE / 4 LOW) to 0, verified against the
2026-12-03 public OSV PyPI snapshot with local PEP 440 matching over the
production closure; chromadb is absent from the lockfile. Ruff,
compileall and 506 Windows-native tests pass with 1014 inherited
warnings; a real-browser regression (mocked providers) confirmed the
suppressed input hints, keyboard/multiline input, the mode reset and
vacancy presentation.

Image and provenance:
- The locally built, independently verified image was reused (no
  rebuild): OCI index
  sha256:dddfad4414574f65a506ac05afb9a998b1e3e5ddf6985fe4c7fe5e1d661cbd27,
  whose in-image application source hash equals the accepted candidate.
- Published privately to Artifact Registry as tag
  crewai-job-search-step231-a2d62951f619; the registry digest equals the
  verified image digest. Not commit-bound; no SLSA attestation.

Deployment:
- Revision crewai-job-search-00009-8s7 serves 100% of traffic from
  us-south1-docker.pkg.dev/.../crewai-job-search@sha256:dddfad44...
  (immutable digest).
- Runtime configuration, the runtime service account, the pinned Secret
  Manager references (version 1), ports, resource limits, startup probe,
  concurrency, timeout, CPU throttling, startup boost and maxScale
  settings are unchanged from the STEP 224 revision.
- IAP remains enabled and unauthenticated requests still redirect to
  Google sign-in (HTTP 302, verified after deployment).
- Revisions 00001-9l5 through 00008-44h are retained; rollback is
  routing traffic back to a retained Ready revision under separate
  authorization.

Container security state (indicative, no scanner installed):
- 97 unique recorded Debian 13 advisories across the deployed image's
  source packages (2026-12-04 public OSV data, source-mapped).
  46 record no fixed version; 33 record a fix Debian has not yet
  published for Debian 13; 18 record fixes Debian has already published
  in its security repository (openssl 3.5.10-1~deb13u1, libzstd
  1.5.7+dfsg-1+deb13u1, shadow 1:4.17.4-2+deb13u1). The pulled base
  image has not been refreshed, so the deployed image still carries the
  affected versions. These are pre-existing base-image states, not
  introduced by this project.
- The Python dependency closure of the deployed image carries 0
  advisories against the audited snapshot.
- A scanner-grade OS audit and a base-image refresh + redeploy remain
  open items for the public-release decision.

## 15. OS base-layer remediation candidate (STEP 232, deployed at STEP 233)

A targeted Dockerfile correction was added: one signed-repository
update pass (`apt-get update` plus `apt-get install --only-upgrade`)
upgrades exactly the six affected binary packages - passwd, login.defs,
openssl, libssl3t64, openssl-provider-legacy, libzstd1 - in place to
openssl 3.5.10-1~deb13u1, libzstd1 1.5.7+dfsg-1+deb13u1 and shadow
1:4.17.4-2+deb13u1 from Debian's trixie-security repository. Signature
verification and normal package-manager controls are preserved; no
distribution upgrade, no added or removed packages (87 -> 87, six
upgrades), and apt lists are cleaned in the same layer.

Local verification: the corrected image (local OCI index
sha256:c34ed564b0abab969f1d62e31291df09e12a64ad508332264d6544a91d997e79
, 994 MB, one build) preserves the Python dependency closure and
application source byte-for-byte, starts offline (`--network none`),
serves HTTP 200 and a healthy `/_stcore/health`, and runs non-root as
uid 10001. Ruff, compileall and the container-entrypoint tests pass.
The source-mapped OSV re-audit of its inventory reports 97 -> 79
unique Debian:13 advisories: all 18 targeted advisories are no longer
applicable; the remaining 79 are 46 without any recorded fixed version
and 33 whose fixes Debian has not yet published for Debian 13.

Status at this checkpoint: the corrected candidate was built and locally
verified only. It was later accepted, deployed (STEP 233) and
independently verified (STEP 233.1).

Not established at this checkpoint: live Gemini/USAJOBS compatibility with
the upgraded CrewAI runtime (established later; see section 17),
production readiness, and public-release readiness. The 2026-11-30 11/11 acceptance (STEP 225)
belongs to the retained previous revision.

## 16. Final application refinement candidate (STEP 236, deployed at STEP 237)

The STEP 236 candidate restores the course-required post-crew outputs
(report.md, resume_agent_output.txt, the cover-letter artifact, and one
applications_log.csv record with provenance) into the existing
per-session ephemeral storage, removes the manual save control and the
history interface, groups the four downloads under a labeled section
with an in-memory "Download All Preparation Materials" ZIP, and adds the
owner-supplied original WebP branding assets
(job_hunt_assistant/assets/branding/{header,footer}.webp, present
unmodified as untracked working-tree files - no commit or push has been
made; the header banner region is cropped in memory at presentation
time per the STEP 235.1 measurement; the footer banner carries the three
verified link overlays). No Dockerfile, dependency, or configuration
change is required. Verification at the builder checkpoint: Ruff clean,
512 Windows-native tests passed (accepted 506 baseline preserved with
updated manual-to-automatic persistence expectations and new coverage),
compileall clean, and a real-browser headless-Edge check of a local
deterministic server confirmed the branding presentation, the three
functional footer links, the absence of save/history surfaces, and
responsive behavior at desktop and mobile widths. At this checkpoint the
candidate awaited independent technical acceptance; publication, redeployment, hosted
human acceptance (with the updated procedure above) and private GitHub
synchronization were deferred chunk gates. All but private GitHub
synchronization have since completed (section 17).

## 17. Final as-deployed record (STEPS 248-249)

Image and provenance:
- Private Artifact Registry repository jobsearch-containers, tag
  step248-0c65d79a775c.
- OCI index
  sha256:ec90ebbf0c641a22b93dac807f8a3c81ded9b09bf61643b9a7ae23652026ffb2
  and linux/amd64 manifest
  sha256:a466ae7445e5b53ddd8a39588eff5a4a76e8ba3c233af60362240225480e7a40.
- Content-bound to candidate 0c65d79a775c106981dc22c4d58e1aa7824cfe57abc41eceeb1b6172e94ccd83.
  Not commit-bound; no SLSA attestation; base images pulled by tag.

Deployment:
- Revision crewai-job-search-00014-tqp, Ready, 100% traffic, deployed by
  immutable digest (image-only change).
- IAP, IAM, ingress, runtime service account, version-1 secret references,
  resource limits, probe and scaling are preserved. Unauthenticated requests
  redirect to Google sign-in (HTTP 302).
- crewai-job-search-00013-5d4 is Ready and retained for rollback, with
  earlier revisions.

Verification and acceptance:
- Independent operational acceptance: STEP 248.1.
- Human hosted visual acceptance: STEP 249, 6 of 6 checks passed.
- Debian package versions and Python distributions match the previous
  accepted image; no fresh vulnerability audit was run.

Limitations: persistence is temporary; the runtime service account keeps an
inherited project-level Editor role; budgets are alerts, not caps;
production readiness is not established.
