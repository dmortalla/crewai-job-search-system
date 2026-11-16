# Deployment Plan — CrewAI Job Search System

## 1. Status and authority

Status: CLOUD RUN + DIRECT IAP ARCHITECTURE APPROVED; LOCAL DOCKER VERIFIED; CLOUD DEPLOYMENT NOT AUTHORIZED.

This document describes a proposed private, single-operator deployment
of the existing Streamlit application.

It does not authorize provisioning, deployment, cloud expenditure,
credential changes, publication changes, or production release.

Accepted source baseline:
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

Stories 3–6 live Gemini acceptance:
OPEN / UNWAIVED / EXTERNAL_PROVIDER_AVAILABILITY_BLOCK.

Live messaging semantic acceptance:
OPEN.

Production readiness:
NOT ESTABLISHED.

Deployment:
NOT STARTED.

This plan does not resolve or waive those conditions.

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
