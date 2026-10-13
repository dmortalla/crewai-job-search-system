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

Authoritative business logic remains outside the Streamlit layer.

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
