# Cloud Run + Direct IAP — Security and Cost Plan

## 1. Authority and status

Project: CrewAI Job Search System

Story: JOBSEARCH STORY 9

Planning baseline: 82e8a8554beef35d7a8f3711951865d0dd340057

Authoritative source: docs/DEPLOYMENT_PLAN.md

Status: PLANNING ONLY — NOT DEPLOYED

This document is a proposed deployment configuration and verification plan.

It does not authorize:
- Google Cloud provisioning or deployment.
- Billing changes or expenditure.
- IAM or organization-policy changes.
- Credential creation or modification.
- Remote Git pushes or repository publication.
- Production release.

The approved architecture direction is private, single-operator
Google Cloud Run with direct Identity-Aware Proxy (IAP).

## 2. Deployment architecture

Proposed request path:

Authorized operator
    |
    v
Google-managed HTTPS endpoint
    |
    v
Direct Identity-Aware Proxy (IAP)
    |
    v
Private Cloud Run service
    |
    v
Streamlit application
    |
    v
Session-isolated ephemeral storage

The architecture must be verified against current Google Cloud
documentation before any deployment authorization.

Direct IAP must enforce authenticated operator access.

No unauthenticated public application access is permitted.

The initial deployment is single-operator.

Application-level multi-user authentication is not introduced.

## 3. Proposed Cloud Run configuration

| Setting | Proposed configuration | Status |
|---|---|---|
| Deployment model | Cloud Run service | Approved direction |
| Access protection | Direct IAP | Approved direction |
| Ingress | Restrictive configuration compatible with direct IAP | Verify |
| Public access | Prohibited | Mandatory |
| Region | Select after pricing and availability verification | Open |
| Minimum instances | 0 | Proposed |
| Maximum instances | 1 | Proposed |
| Concurrency | 1 initially | Proposed |
| CPU | Smallest compatible allocation | Verify |
| Memory | Smallest allocation passing acceptance | Verify |
| Request timeout | Validate for Streamlit session behavior | Open |
| Container port | 8080 / PORT environment variable | Locally verified |
| Runtime identity | Nonroot UID 10001 | Locally verified |
| HTTPS | Provider-managed | Verify |
| Authentication | Explicit operator allowlist | Mandatory |
| Demo mode | Deterministic synthetic execution | Mandatory |
| Live mode | Disabled until separately authorized and accepted | Mandatory |

Proposed values are not verified provider settings.

Do not assume Cloud Run defaults satisfy private-access requirements.

## 4. Identity and access security

Before deployment:

1. Verify direct IAP availability for the selected Cloud Run region.
2. Determine the exact IAP enablement and authorization mechanism.
3. Identify the minimum IAM roles required for deployment and operation.
4. Restrict application access to the approved operator identity.
5. Prevent unauthenticated invocation.
6. Verify that the selected ingress configuration supports direct IAP.
7. Confirm that bypass routes cannot expose the application.
8. Define sanitized authentication-denial evidence.
9. Verify the ability to revoke operator access.
10. Preserve separation between deployment administration and application access.

No IAM changes are authorized by this plan.

## 5. Application and data security

The initial deployment uses synthetic demonstration data only.

Do not upload:
- Real resumes.
- Personal profiles.
- Private job-search histories.
- Production credentials.
- Sensitive personal information.

The accepted Streamlit implementation uses distinct temporary
directories for independent sessions.

Offline tests verify session isolation, rerun stability,
mode-switch stability, and sanitized storage errors.

Cloud Run behavior remains unverified.

Required deployment checks:

- Verify all application write paths.
- Confirm temporary-directory write permissions.
- Bound instance memory and temporary-storage consumption.
- Assess directory accumulation during instance lifetime.
- Document data loss after instance recycling.
- Verify isolation between independent browser sessions.
- Confirm deterministic mode makes no live-provider calls.
- Prevent secrets from appearing in logs or artifacts.

The application must not claim durable persistence.

## 6. Live-provider boundaries

The application preserves deterministic Demo and Live/BYOK modes.

Initial cloud execution must use deterministic Demo mode.

Live provider activation requires separate authorization and
independent verification of:

- Credential delivery and isolation.
- Provider/model allowlists.
- Cost and request limits.
- External-action authorization.
- Session and data isolation.
- Failure handling.
- Live-provider acceptance.

Stories 3–6 live Gemini acceptance remains:

OPEN / UNWAIVED / EXTERNAL_PROVIDER_AVAILABILITY_BLOCK.

Live messaging semantic acceptance remains OPEN.

No live-provider readiness claim is permitted.

## 7. Monthly operating-cost plan

Provisional target: USD 5/month.

This is a planning target, not a verified estimate,
billing authorization, or guaranteed spending ceiling.

Cost categories requiring current provider-price verification:

| Category | Planning consideration |
|---|---|
| Cloud Run CPU | Request-based or selected billing model |
| Cloud Run memory | Allocated resources and execution duration |
| Cloud Run requests | Invocation volume and applicable free tier |
| IAP | Applicable direct-IAP pricing and eligibility |
| Artifact Registry | Stored image size and retention |
| Cloud Logging | Ingestion, retention, and exclusions |
| Network egress | Internet and cross-region traffic |
| Secret Manager | Only if later authorized and required |
| Build services | Build minutes and storage, if used |
| Taxes and other charges | Account-dependent |

No numeric monthly estimate is asserted until current pricing
and expected usage are verified.

Proposed cost controls:

1. Minimum instances: zero.
2. Maximum instances: one.
3. Use deterministic Demo mode by default.
4. Avoid unnecessary always-on infrastructure.
5. Apply conservative request and instance limits.
6. Configure budget alerts before deployment.
7. Review image retention and logging volume.
8. Record actual costs after authorized deployment.
9. Define a shutdown and resource-deletion procedure.

Budget alerts are notifications, not hard spending caps.

A USD 5/month target cannot be treated as an enforced maximum.

## 8. Deployment acceptance gates

Deployment acceptance requires evidence of:

- Exact accepted source and image identity.
- Successful container startup.
- Authenticated operator access over HTTPS.
- Rejection of unauthenticated access.
- Correct direct IAP enforcement.
- Restricted ingress and absence of bypass exposure.
- Working Streamlit interface.
- Deterministic synthetic job search.
- Job selection and draft generation.
- Explicit artifact save and history retrieval.
- Independent-session data isolation.
- Expected ephemeral storage behavior.
- No live-provider calls in Demo mode.
- Sanitized operational errors and logs.
- Verified cost controls.
- Safe rollback or service disablement.

Local Docker verification does not substitute for deployed acceptance.

## 9. Rollback and shutdown

Before deployment authorization, define:

- Accepted image rollback reference.
- Previous service revision handling.
- Operator-access revocation procedure.
- Service disablement procedure.
- Resource deletion and residual-cost review.
- Sanitized evidence capture.

Deletion must be separately authorized.

## 10. Open decisions and verification requirements

The following remain open:

1. Selected Google Cloud project.
2. Selected region.
3. Current direct IAP compatibility and setup procedure.
4. Exact ingress and IAM configuration.
5. Current provider pricing.
6. Expected monthly request and session volume.
7. CPU and memory allocation.
8. Streamlit request/session timeout compatibility.
9. Cost-alert thresholds.
10. Deployment and rollback authorization.

No credentials or cloud account identifiers are required
to complete this planning document.

## 11. Evidence classification

Verified locally:
- Accepted Streamlit source packaged in the Docker image.
- Python 3.12.16.
- Streamlit 1.65.0.
- Nonroot UID 10001.
- HTTP 200 health response.
- Temporary container cleanup.
- Clean repository.

Not yet verified:
- Cloud Run deployment.
- Direct IAP enforcement.
- Cloud ingress security.
- Deployed session isolation.
- Actual cloud operating cost.
- Live-provider acceptance.
- Production readiness.

## 12. Release boundary

This document is planning evidence only.

No cloud resources have been provisioned.

No cloud deployment has been performed.

Production readiness remains NOT ESTABLISHED.

The next authorization boundary is explicit owner approval
of a separately reviewed cloud deployment configuration
and cost exposure.

## Step 180-182: Cloud Run Region and Cost Research

### Research classification

This section records public-documentation findings and offline cost
calculations. It is not evidence of cloud deployment, account-specific
configuration, verified billing, or production readiness.

### Provisional deployment region

- Preferred region: Dallas (`us-south1`).
- Comparison regions: Iowa (`us-central1`) and Northern Virginia (`us-east4`).
- These regions were identified as supported Cloud Run Tier 1 locations.
- Actual latency, regional availability, billing eligibility, and total
  operating cost have not been measured or independently accepted.

### Proposed Cloud Run configuration

| Setting | Provisional value |
| --- | --- |
| Platform | Google Cloud Run |
| Region | `us-south1` |
| Application | Streamlit |
| CPU | 1 vCPU |
| Memory | 1 GiB |
| Minimum instances | 0 |
| Maximum instances | 1 |
| Concurrency | 1 |
| Billing model | Request-based |
| Authentication | Direct Cloud Run IAP |
| Operator access | One explicitly authorized identity |
| Initial application mode | Deterministic synthetic demo |
| Monthly cost target | USD 5, provisional |

Individual configuration settings were identified as supported through
public documentation. Combined application behavior remains untested.

### Offline monthly cost calculations

Assumptions:

- One vCPU and one GiB of memory.
- Reference CPU price: USD 0.000024 per vCPU-second.
- Reference memory price: USD 0.0000025 per GiB-second.
- Reference request price: USD 0.40 per million requests.
- No free-tier benefits applied to the conservative sensitivity estimates.
- Ancillary charges are hypothetical allowances, not provider quotations.

| Scenario | Active hours | Requests | Gross estimate | With hypothetical USD 2 ancillary allowance |
| --- | ---: | ---: | ---: | ---: |
| Light | 5 | 1,000 | USD 0.48 | USD 2.48 |
| Moderate | 30 | 10,000 | USD 2.87 | USD 4.87 |
| Heavy | 100 | 100,000 | USD 9.58 | USD 11.58 |

The light and moderate scenarios remain below the provisional USD 5
monthly target under these assumptions. Heavy usage exceeds the target.

Actual billable duration for Streamlit has not been measured. The
calculations exclude independently unverified charges for image storage,
builds, logging, network egress, taxes, and other services.

The published Cloud Run free tier may reduce qualifying costs, but
availability of the allowance for a particular billing account is
unverified. Budget alerts do not establish a hard spending cap.

### Security and runtime considerations

1. Direct IAP requires correctly configured access policies, service
   permissions, and compatible ingress restrictions.
2. Organization and OAuth configuration may introduce additional
   requirements for direct IAP.
3. Streamlit WebSocket connections require deployed timeout and
   reconnection testing.
4. Concurrency of one limits simultaneous HTTP requests, not the number
   of authenticated users.
5. Maximum instances of one is not an absolute guarantee against
   temporary instance-count exceedance.
6. Session-local temporary files remain ephemeral and require lifecycle
   validation.
7. Live/BYOK execution remains separately gated and is not accepted
   through these offline calculations.

### Public documentation references

- https://cloud.google.com/run/docs/locations
- https://cloud.google.com/run/pricing
- https://cloud.google.com/run/docs/configuring/services/cpu
- https://cloud.google.com/run/docs/configuring/concurrency
- https://cloud.google.com/run/docs/configuring/max-instances
- https://cloud.google.com/run/docs/configuring/billing-settings
- https://cloud.google.com/run/docs/triggering/websockets
- https://docs.cloud.google.com/run/docs/securing/identity-aware-proxy-cloud-run
- https://docs.cloud.google.com/run/docs/securing/ingress
- https://cloud.google.com/iap/pricing

### Outstanding acceptance requirements

- Confirm exact Google Cloud project and billing account.
- Validate regional pricing and actual free-tier eligibility.
- Establish an acceptable cost-control and alerting configuration.
- Verify IAP, OAuth, IAM, ingress, and operator access together.
- Validate Streamlit performance, WebSockets, and session isolation.
- Obtain separate authorization before cloud account access,
  provisioning, deployment, billing changes, or publication.

Status: PUBLIC_RESEARCH_DOCUMENTED.
Cloud deployment: NOT_STARTED.
Production readiness: NOT_ESTABLISHED.
