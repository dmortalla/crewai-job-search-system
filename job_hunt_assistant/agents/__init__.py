"""Source-defined agents with third-party CrewAI telemetry disabled by policy."""

import os

# Set before importing CrewAI: analysis data belongs only at the chosen provider.
os.environ["CREWAI_DISABLE_TELEMETRY"] = "true"
