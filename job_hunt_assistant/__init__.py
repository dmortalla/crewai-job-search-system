"""Human-in-the-loop job-search assistant.

Third-party CrewAI telemetry is disabled here, at the package root, so the
policy holds for every entry point: importing any ``job_hunt_assistant``
module precedes CrewAI's own initialization, including the orchestration
module that imports CrewAI directly. CrewAI must never receive this
application's job, resume, bio, or model traffic.
"""

import os

# Set before importing CrewAI: analysis data belongs only at the chosen provider.
os.environ["CREWAI_DISABLE_TELEMETRY"] = "true"
