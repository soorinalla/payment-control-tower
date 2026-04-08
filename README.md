# Payment Control Tower — AI-Powered

A full-stack financial services monitoring dashboard with AI agents for real-time incident investigation. Built with FastAPI + React + Claude.

## Quick Start

### 1. Backend Setup

```bash
cd backend
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### 2. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

### 3. Open the dashboard

Navigate to http://localhost:5173

## Architecture

- **Frontend**: React + TypeScript + Vite + Tailwind CSS + Recharts
- **Backend**: FastAPI + WebSockets + Anthropic Claude API
- **Theme**: Dark professional financial dashboard

## Incident Scenarios

Click "SIMULATE" on any scenario card to trigger an AI investigation:

1. **TLS Certificate Expiry** — ACH failures from expired cert, silent auto-renewal failure
2. **Message Queue Saturation** — Wire transfers stuck, IBM MQ at 95%, DB connection pool exhausted
3. **API Rate Limiting Cascade** — Zelle/RTP 429 errors from DNS misconfiguration causing retry storm

## Features

- Real-time metric polling (5-second interval)
- WebSocket-streamed AI investigation feed
- 5-Why root cause cascade visualization
- Automated remediation runbook with command snippets
- Human-in-the-loop approval for high-risk steps
- Correlated change request highlighting

## Requirements

- Python 3.11+
- Node.js 18+
- Anthropic API key (get one at https://console.anthropic.com)
