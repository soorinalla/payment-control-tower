#!/bin/bash
# Start the Payment Control Tower backend
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Create .env from example if it doesn't exist
if [ ! -f .env ]; then
  echo "Creating .env from .env.example - please add your ANTHROPIC_API_KEY"
  cp .env.example .env
fi

pip install -r requirements.txt
uvicorn main:app --reload --port 8000
