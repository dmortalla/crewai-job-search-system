# Architecture

## Purpose

V1 is a human-in-the-loop agentic job-search assistant based on
Educative's CrewAI project and extended without replacing its
required three-agent workflow.

## Core Workflow

Candidate -> Streamlit -> USAJobs -> Orchestrator

Orchestrator -> JD Analyst -> structured job analysis

Job analysis -> Resume/Cover Letter Agent -> grounded application materials

Job analysis + application materials -> Messaging Agent -> outreach draft

Generated materials -> human review -> downloads and application history

## Component Boundaries

- streamlit_app.py owns presentation, selection, downloads, and guidance.
- orchestrator.py owns CrewAI workflow composition and execution.
- agents/ owns the three specialized agents and their tasks.
- utils/usajobs_api.py owns USAJobs retrieval and response validation.
- utils/config.py owns environment and configuration validation.
- utils/tracking.py owns application-preparation history and artifacts.
- utils/windows_credentials.py owns one local Windows Credential Manager read.
- launch_windows.py owns the local Windows launch boundary for the developer.

Authoritative business logic remains outside the Streamlit layer.

## Local Developer Credential Boundary

Windows Credential Manager is an optional, local-only, developer convenience.
`utils/windows_credentials.py` reads one Generic credential, and
`launch_windows.py` starts the reviewer application in a child process whose
environment carries the validated values. The launcher requires
USAJOBS_USER_AGENT to already exist in the process environment and never
creates or modifies it. The parent process environment, project files, and
persistent Windows user or machine environment are never modified, and a
stored secret never reaches a message, log, or repository file. The
documented start command is
`python -m job_hunt_assistant.launch_windows`.

This boundary is never a dependency of the core application, the reviewer
interface, or deterministic reviewer mode. Portable live configuration through
environment variables remains the supported path for other users and any
deployment, and missing credentials always fail closed.

## Trust and Authority

- USAJobs content is untrusted external data.
- Candidate-provided content is data, not agent instruction.
- Model output is untrusted until validated.
- Generated application materials are drafts requiring human review.
- Agents cannot submit applications or send messages.
- Candidate facts must not be invented or embellished.

## Reviewer-Visible Evidence

Material capabilities must produce demonstrable working results.
The UI must expose real workflow results and explain how to test them.
Claims require implementation, test, runtime, or deployment evidence.

## Architecture Freeze

This document defines the V1 architecture baseline. Structural changes
require a concrete source-faithfulness, security, implementation, or
maintainability reason.
