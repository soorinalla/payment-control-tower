"""
Configuration module for the Payment Control Tower backend.
Loads environment variables and sets application-wide constants.
"""
import os
from dotenv import load_dotenv

# Load .env file if present (useful for local development)
load_dotenv()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

# Model to use for all Claude API calls
MODEL = "claude-opus-4-6"

# WebSocket heartbeat interval in seconds
WS_HEARTBEAT_INTERVAL = 30

# How often the frontend should poll for metrics (in seconds) - informational constant
METRICS_POLL_INTERVAL = 5
