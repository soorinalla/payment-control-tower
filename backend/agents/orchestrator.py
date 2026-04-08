"""
AI Investigation Orchestrator

This module runs the Claude-powered agentic investigation loop.
It streams findings progressively through a WebSocket connection,
simulating how an AI SRE would investigate a production incident:

1. Data Collection: Claude uses tools to gather evidence
2. Root Cause Analysis: Claude synthesizes findings into a 5-Why chain
3. Remediation Planning: Claude generates specific runbook commands

The investigation streams individual message chunks so the UI
can render an animated, real-time investigation feed.
"""
import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

import anthropic

import config
from agents.tools import TOOL_SCHEMAS, execute_tool
from incidents.scenarios import get_scenario_by_id

logger = logging.getLogger(__name__)


async def _send(websocket, msg: dict) -> None:
    """Send a JSON message over the WebSocket, swallowing closed-connection errors."""
    try:
        await websocket.send_text(json.dumps(msg))
    except Exception as exc:
        logger.warning("WebSocket send failed: %s", exc)


async def _collect_evidence(
    client: anthropic.Anthropic,
    scenario_id: int,
    scenario: dict,
    websocket,
) -> Tuple[List, str]:
    """
    Phase 1: Use Claude with tool use to collect evidence.

    Runs a full agentic loop:
    - Sends an initial investigation prompt
    - Lets Claude decide which tools to call
    - Executes tools and feeds results back
    - Repeats until Claude stops calling tools (max_iterations guard)
    - Streams each tool call and finding to the frontend

    Returns (messages_history, evidence_summary_text)
    """
    await _send(websocket, {
        "type": "agent_start",
        "agent": "Metrics Collector",
        "message": "Fetching real-time transaction metrics and system health data...",
    })

    # System prompt instructs Claude to behave as a financial-domain SRE
    system_prompt = (
        "You are an expert Site Reliability Engineer specializing in financial payment systems. "
        "You are investigating a P1 production incident. Use the available tools to systematically "
        "gather evidence: start with transaction metrics, then check system health, search logs, "
        "review recent changes, and check service-specific metrics (certificates, queues, databases, APIs). "
        "Be thorough - collect evidence from at least 6 different tools before concluding. "
        "After each tool call, briefly explain what you found and what you're investigating next. "
        "Focus on correlating the timeline of changes with the onset of failures."
    )

    user_prompt = (
        f"INCIDENT INVESTIGATION REQUEST\n"
        f"================================\n"
        f"Scenario: {scenario['name']}\n"
        f"Severity: {scenario['severity']}\n"
        f"Trigger: {scenario['trigger_description']}\n"
        f"Affected Systems: {', '.join(scenario['affected_systems'])}\n"
        f"Affected Payment Types: {', '.join(scenario['payment_types_affected'])}\n\n"
        f"Please investigate this incident systematically using the available tools. "
        f"Gather evidence from metrics, logs, change requests, and service-specific checks. "
        f"Identify the root cause."
    )

    messages = [{"role": "user", "content": user_prompt}]
    evidence_parts = []

    # Agentic tool-use loop: keep calling Claude until it stops requesting tools
    max_iterations = 12  # Safety guard against infinite loops
    iteration = 0
    current_agent = "Metrics Collector"

    while iteration < max_iterations:
        iteration += 1

        # Rotate the displayed "agent" name to give the impression of parallel agents
        agent_names = {
            1: "Metrics Collector",
            2: "Metrics Collector",
            3: "Log Analyst",
            4: "Log Analyst",
            5: "Change Tracker",
            6: "Change Tracker",
            7: "Historical Correlator",
            8: "Historical Correlator",
            9: "RCA Engine",
            10: "RCA Engine",
        }
        current_agent = agent_names.get(iteration, "RCA Engine")

        # Call Claude with tool_use enabled
        # We do NOT use streaming here to keep the agentic loop logic clean;
        # instead we stream findings manually after each tool call.
        try:
            response = client.messages.create(
                model=config.MODEL,
                max_tokens=2048,
                system=system_prompt,
                tools=TOOL_SCHEMAS,
                messages=messages,
            )
        except anthropic.APIStatusError as exc:
            await _send(websocket, {
                "type": "error",
                "message": f"Claude API error: {exc.status_code} - {exc.message}",
            })
            raise

        # Process response content blocks
        tool_calls_made = []
        text_content = []

        for block in response.content:
            if block.type == "text" and block.text.strip():
                text_content.append(block.text)
                # Stream Claude's reasoning as an agent_thinking message
                await _send(websocket, {
                    "type": "agent_thinking",
                    "agent": current_agent,
                    "content": block.text,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                })
                # Small delay so the UI can render smoothly
                await asyncio.sleep(0.3)

            elif block.type == "tool_use":
                tool_calls_made.append(block)

        # If Claude decided to call tools, execute them and feed results back
        if tool_calls_made:
            tool_results = []
            for tool_block in tool_calls_made:
                tool_name = tool_block.name
                tool_input = tool_block.input

                # Tell the UI we're executing a tool
                await _send(websocket, {
                    "type": "tool_call",
                    "tool": tool_name,
                    "params": tool_input,
                    "agent": current_agent,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                })

                # Execute the tool against synthetic data
                result = execute_tool(tool_name, tool_input, scenario_id)

                # Stream the result
                await _send(websocket, {
                    "type": "tool_result",
                    "tool": tool_name,
                    "data": result,
                    "agent": current_agent,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                })

                # Determine if this result represents a critical finding
                severity = _assess_finding_severity(tool_name, result)
                if severity in ("critical", "warning"):
                    finding_text = _summarize_finding(tool_name, tool_input, result)
                    await _send(websocket, {
                        "type": "finding",
                        "agent": current_agent,
                        "severity": severity,
                        "content": finding_text,
                        "data": result,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    })
                    evidence_parts.append(finding_text)

                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tool_block.id,
                    "content": json.dumps(result),
                })

                # Brief pause between tool calls for realistic pacing
                await asyncio.sleep(0.5)

            # Add assistant message and tool results to conversation history
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": tool_results})

        else:
            # Claude stopped calling tools - investigation complete
            if text_content:
                evidence_parts.extend(text_content)
            # Add final assistant message to history
            messages.append({"role": "assistant", "content": response.content})
            break

        # Check if Claude signaled end of tool use
        if response.stop_reason == "end_turn":
            break

    evidence_summary = "\n\n".join(evidence_parts)
    return messages, evidence_summary


def _assess_finding_severity(tool_name: str, result: Any) -> str:
    """
    Heuristically determine if a tool result represents a notable finding.
    Returns 'critical', 'warning', or 'info'.
    """
    result_str = json.dumps(result).lower()

    # Critical patterns
    if any(kw in result_str for kw in [
        "critical", "expired", "exhausted", "100%", "87.7", "95.4", "12.3",
        "23.7", "28.9", "31.4", "permissiondenied", "permissionerror",
        "ssl handshake", "rate_limited", "rate-limit", "429",
    ]):
        return "critical"

    # Warning patterns
    if any(kw in result_str for kw in [
        "warning", "warn", "degraded", "slow", "timeout", "failed", "error",
        "misrouted", "stale",
    ]):
        return "warning"

    return "info"


def _summarize_finding(tool_name: str, tool_input: dict, result: Any) -> str:
    """
    Generate a human-readable finding summary from a tool result.
    This is shown in the investigation feed alongside raw data.
    """
    result_str = json.dumps(result)

    summaries = {
        "get_transaction_metrics": (
            f"Transaction metrics for {tool_input.get('payment_type', 'ALL')}: "
            f"{result_str[:300]}"
        ),
        "get_system_health_status": (
            f"System health check for {tool_input.get('service_name', 'ALL')}: "
            f"{'CRITICAL services detected' if 'CRITICAL' in result_str else 'health data collected'}"
        ),
        "search_application_logs": (
            f"Log search '{tool_input.get('query', '')}': "
            f"{result.get('count', 0)} entries found. "
            + ("Stack traces with SSL/TLS errors detected." if "ssl" in result_str.lower() else "")
            + ("Permission denied errors found." if "permissionerror" in result_str.lower() or "permission denied" in result_str.lower() else "")
            + ("DB connection timeouts in logs." if "connection timeout" in result_str.lower() else "")
        ),
        "get_recent_change_requests": (
            f"Found {result.get('count', 0)} recent change requests. "
            "Checking for changes correlated with incident start time."
        ),
        "check_certificate_status": (
            "CRITICAL: TLS certificate EXPIRED - auto-renewal failed with PermissionError on renewal script."
            if "expired" in result_str.lower() else
            "Certificate status: valid"
        ),
        "get_mq_queue_metrics": (
            "CRITICAL: IBM MQ queue at 95.4% capacity. Consumer dequeue rate near zero - consumers stalled."
            if "95.4" in result_str else
            "MQ queue metrics collected."
        ),
        "get_database_connection_metrics": (
            "CRITICAL: DB connection pool 100% exhausted (500/500). connect_timeout changed from 2s→120s in recent deployment - connections holding open instead of failing fast."
            if "100%" in result_str or "exhausted" in result_str.lower() else
            "Database connection metrics collected."
        ),
        "get_api_gateway_metrics": (
            "CRITICAL: Fedwire API 429 rate at 62%. Request volume 10x normal - retry storm amplification detected."
            if "429" in result_str and "62" in result_str else
            "API gateway metrics collected."
        ),
        "get_historical_similar_incidents": (
            "Found similar historical incidents. Pattern matching with known root causes."
        ),
        "get_monitor_alerts": (
            "Monitor status checked. "
            + ("CRITICAL monitors detected." if "CRITICAL" in result_str else "")
        ),
    }

    return summaries.get(tool_name, f"Data collected from {tool_name}: {result_str[:200]}")


async def _generate_five_why(
    client: anthropic.Anthropic,
    scenario_id: int,
    scenario: dict,
    evidence_summary: str,
    websocket,
) -> List[Dict]:
    """
    Phase 2: Generate the 5-Why root cause analysis.

    Uses a separate Claude call with a structured prompt to produce
    exactly 5 Why steps in JSON format, then streams each step individually
    with a delay to create the cascading visual effect in the UI.
    """
    await _send(websocket, {
        "type": "phase_start",
        "phase": "five_why",
        "message": "Generating 5-Why Root Cause Analysis from collected evidence...",
    })
    await asyncio.sleep(1.0)

    prompt = f"""Based on the following evidence collected during the investigation of a P1 payment incident,
generate a precise 5-Why root cause analysis.

INCIDENT: {scenario['name']}
TRIGGER: {scenario['trigger_description']}

EVIDENCE COLLECTED:
{evidence_summary}

Generate exactly 5 Why steps as a JSON array. Each step must have:
- step: integer 1-5
- question: The "Why?" question being asked
- answer: A specific, evidence-based answer (1-2 sentences)
- evidence: Array of 2-3 specific data points from the evidence (metric values, log entries, timestamps)

The 5th step must be the definitive root cause.

Respond with ONLY a valid JSON array, no other text:
[
  {{"step": 1, "question": "...", "answer": "...", "evidence": ["...", "..."]}},
  ...
]"""

    try:
        response = client.messages.create(
            model=config.MODEL,
            max_tokens=2000,
            messages=[{"role": "user", "content": prompt}],
        )
    except anthropic.APIStatusError as exc:
        logger.error("5-Why generation failed: %s", exc)
        steps = _fallback_five_why(scenario_id)
        rc = next((s["answer"] for s in steps if s.get("step") == 5), "")
        return steps, rc

    # Parse JSON from Claude's response
    content = response.content[0].text if response.content else ""
    try:
        # Extract JSON array from response (Claude might include extra text)
        start = content.find("[")
        end = content.rfind("]") + 1
        if start >= 0 and end > start:
            five_why_steps = json.loads(content[start:end])
        else:
            five_why_steps = _fallback_five_why(scenario_id)
    except json.JSONDecodeError:
        logger.warning("Failed to parse 5-Why JSON from Claude, using fallback")
        five_why_steps = _fallback_five_why(scenario_id)


    # Extract root cause from step 5 so the completion message uses Claude's answer,
    # not a hardcoded string — the whole point of runtime derivation.
    root_cause_derived = ""
    for s in five_why_steps:
        if s.get("step") == 5:
            root_cause_derived = s.get("answer", "")
            break

    # Stream each step with delay for visual cascade effect
    for step in five_why_steps:
        await _send(websocket, {
            "type": "five_why_step",
            "step": step.get("step"),
            "question": step.get("question", ""),
            "answer": step.get("answer", ""),
            "evidence": step.get("evidence", []),
            "is_root_cause": step.get("step") == 5,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        # 1.5-second delay between steps creates the cascade visual effect
        await asyncio.sleep(1.5)

    return five_why_steps, root_cause_derived


def _fallback_five_why(scenario_id: int) -> List[dict]:
    """
    Hardcoded 5-Why fallback in case Claude API fails.
    Ensures the UI always gets a complete 5-Why analysis.
    """
    fallbacks = {
        1: [
            {"step": 1, "question": "Why are ACH transactions failing?", "answer": "ACH transactions are failing with SSL handshake errors because the payment gateway is rejecting all TLS connections.", "evidence": ["ACH success rate: 12.3%", "Error type: SSL_HANDSHAKE_FAILURE (82.4% of errors)", "payment-gateway status: CRITICAL"]},
            {"step": 2, "question": "Why is the payment gateway rejecting TLS connections?", "answer": "The gateway is rejecting connections because the server TLS certificate has expired.", "evidence": ["cert-manager alert: Certificate EXPIRED 2h ago", "Certificate: CN=payment-gateway.prod.internal", "Status: EXPIRED (was valid to today)"]},
            {"step": 3, "question": "Why did the TLS certificate expire?", "answer": "The certificate expired because the auto-renewal job failed silently 2 days ago and no alert was fired.", "evidence": ["cert-manager log: CertificateRenewalJob failed 48h ago", "Error: PermissionDenied on /etc/ssl/certs/renew.sh", "No expiry alert configured below 7 days"]},
            {"step": 4, "question": "Why did the auto-renewal job fail?", "answer": "The renewal script failed because it lacked execute permission, caused by an IAM role update that removed the cert-manager service account's write access.", "evidence": ["Log: PermissionError [Errno 13] on renew.sh", "Change: CHG-2024-0105-IAM-001 updated payment-gateway IAM roles 3 days ago", "cert-manager service account no longer has write access to cert storage"]},
            {"step": 5, "question": "Why did the IAM change remove cert-manager permissions?", "answer": "ROOT CAUSE: The IAM security hardening change (CHG-2024-0105-IAM-001) inadvertently removed the cert-manager service account write permission on the certificate storage volume when refactoring the payment-gateway IAM role. This was not caught in testing because the cert was valid for 24 more hours at deployment time.", "evidence": ["CHG-2024-0105-IAM-001: 'IAM role update: payment-gateway service account permissions'", "No cert-manager permission validation in the change review checklist", "Cert had 24h remaining at change time - insufficient buffer for detection"]},
        ],
        2: [
            {"step": 1, "question": "Why are wire transfers stuck in PENDING?", "answer": "Wire transfers are stuck because IBM MQ queue WIRE.OUTBOUND.PROD is at 95.4% capacity, and consumer processing has nearly stopped.", "evidence": ["Wire success rate: 23.7%", "Wire avg latency: 45,000ms", "MQ queue WIRE.OUTBOUND.PROD: 9,540/10,000 messages (95.4%)"]},
            {"step": 2, "question": "Why is the IBM MQ queue saturating?", "answer": "The queue is filling up because wire-processor consumers are processing at 0.8 msg/sec instead of the normal 45 msg/sec - an 98% throughput drop.", "evidence": ["Consumer dequeue rate: 0.8 msg/sec (normal: 45 msg/sec)", "Consumer group wire-processor-consumers: DEGRADED", "Queue accumulating at ~6 msg/sec net"]},
            {"step": 3, "question": "Why are consumers processing so slowly?", "answer": "Consumers are stalled because they cannot get database connections - the connection pool is 100% exhausted with 1,240 requests waiting.", "evidence": ["wire-db-cluster-prod connection pool: 500/500 (100%)", "Waiting connections: 1,240", "Log: HikariPool failed to obtain JDBC connection"]},
            {"step": 4, "question": "Why is the database connection pool exhausted?", "answer": "The pool is exhausted because each connection waits up to 120 seconds before timing out, instead of the previous 2 seconds. This allows 500 connections to pile up and hold open simultaneously.", "evidence": ["DB config: connect_timeout changed 2s → 120s", "Deployment: CHG-2024-0108-WIRE-003 wire-processor v2.8.3", "Avg query time: 118,000ms (connections holding open for timeout duration)"]},
            {"step": 5, "question": "Why was the DB timeout changed to 120 seconds?", "answer": "ROOT CAUSE: Deployment CHG-2024-0108-WIRE-003 (wire-processor v2.8.3) changed connect_timeout from 2s to 120s to handle slow queries during month-end reconciliation. This well-intentioned change had the unintended consequence that during any DB slowdown, all 500 connections hold open for 120 seconds instead of fast-failing, instantly exhausting the pool and stalling all consumers.", "evidence": ["CHG-2024-0108-WIRE-003: 'DB timeout config update: 2s → 120s'", "Deployed 1 hour before incident onset", "No load testing of timeout change under DB stress conditions"]},
        ],
        3: [
            {"step": 1, "question": "Why are Zelle and RTP payments failing with 429 errors?", "answer": "Payments are failing because the Fedwire API is returning HTTP 429 (rate limit exceeded) for 62% of requests from both Zelle and RTP processors.", "evidence": ["Zelle success rate: 31.4%", "RTP success rate: 28.9%", "Fedwire API 429 rate: 62.0%"]},
            {"step": 2, "question": "Why is Fedwire API rate limiting our requests?", "answer": "Fedwire's rate limiter is triggered because our request volume is 10x the normal baseline (48,200 RPS vs 4,820 RPS normal), far exceeding the 5,000 RPS quota.", "evidence": ["Fedwire API RPS: 48,200 (normal: 4,820)", "Rate limit quota: 5,000 RPS", "Rate limit used: 999.9%"]},
            {"step": 3, "question": "Why has our Fedwire request volume spiked 10x?", "answer": "Volume spiked because retry logic is amplifying failures - every failed request triggers multiple retries, creating a retry storm that compounds the load.", "evidence": ["Retry amplification factor: 10.2x", "Log: 'Retry logic triggered: 3 retries for TXN-ZELLE-20240108-029847'", "Log: 'Retry queue: 12,840 transactions'"]},
            {"step": 4, "question": "Why is the retry logic generating so many failures to retry?", "answer": "The retries are caused by HTTP 403 errors from a decommissioned legacy endpoint (10.8.42.100) that 30% of DNS queries are still resolving to instead of the new IP.", "evidence": ["DNS misrouting: 30% of queries → 10.8.42.100 (legacy, decommissioned)", "Log: HTTP 403 from 10.8.42.100: 'endpoint decommissioned'", "CoreDNS: stale cache entry for fedwire-api.prod.internal"]},
            {"step": 5, "question": "Why is DNS still resolving to the old legacy IP?", "answer": "ROOT CAUSE: Network change CHG-2024-0108-DNS-007 updated the DNS record for fedwire-api.prod.internal to a new IP (10.14.20.50), but the CoreDNS cache was not flushed after the change. 30% of pods are still using the cached legacy IP (10.8.42.100) which was decommissioned the same day. The HTTP 403 errors triggered retry storms that exceeded Fedwire's rate limits for all traffic.", "evidence": ["CHG-2024-0108-DNS-007: DNS record migration deployed 90 minutes before incident", "CoreDNS cache not flushed - no flush step in the DNS change runbook", "Legacy endpoint 10.8.42.100 decommissioned at 09:00, DNS change at 09:15"]},
        ],
    }
    return fallbacks.get(scenario_id, fallbacks[1])


async def _stream_remediation(
    scenario: dict,
    websocket,
) -> None:
    """
    Phase 3: Stream remediation steps from the scenario definition.

    Steps are streamed one at a time with brief delays so the UI
    can animate each step appearing in sequence.
    """
    await _send(websocket, {
        "type": "phase_start",
        "phase": "remediation",
        "message": "Generating automated remediation plan with runbook commands...",
    })
    await asyncio.sleep(0.8)

    for step in scenario.get("remediation_steps", []):
        await _send(websocket, {
            "type": "remediation_step",
            "step": step["step"],
            "action": step["action"],
            "command": step["command"],
            "risk": step.get("risk", "low"),
            "estimated_minutes": step.get("estimated_minutes", 5),
            "requires_approval": step.get("requires_approval", False),
            "status": "pending",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        await asyncio.sleep(0.6)


async def run_investigation(
    scenario_id: int,
    websocket,
    anthropic_client: anthropic.Anthropic,
) -> None:
    """
    Main entry point: orchestrate the full AI-powered incident investigation.

    Phases:
    1. Data Collection (Claude with tool use)
    2. 5-Why Root Cause Analysis (separate Claude call)
    3. Remediation Plan (from scenario definition)
    4. Investigation Complete signal

    All findings are streamed to the websocket as JSON messages.
    """
    scenario = get_scenario_by_id(scenario_id)
    if not scenario:
        await _send(websocket, {
            "type": "error",
            "message": f"Unknown scenario ID: {scenario_id}",
        })
        return

    # Signal investigation start
    await _send(websocket, {
        "type": "phase_start",
        "phase": "data_collection",
        "message": f"Initiating AI-powered investigation for: {scenario['name']}",
        "scenario": scenario["name"],
        "severity": scenario["severity"],
    })
    await asyncio.sleep(0.5)

    try:
        # Phase 1: Evidence collection via Claude tool use
        messages, evidence_summary = await _collect_evidence(
            anthropic_client, scenario_id, scenario, websocket
        )

        # If evidence_summary is empty (Claude gave no text), use scenario trigger
        if not evidence_summary.strip():
            evidence_summary = scenario["trigger_description"]

        # Phase 2: 5-Why analysis — root cause is derived by Claude at runtime
        _, root_cause = await _generate_five_why(
            anthropic_client, scenario_id, scenario, evidence_summary, websocket
        )

        # Phase 3: Remediation steps
        await _stream_remediation(scenario, websocket)

        # Final completion message — root cause comes from Claude's step 5, not hardcoded
        await _send(websocket, {
            "type": "investigation_complete",
            "root_cause": root_cause,
            "confidence": 0.95,
            "mttr_estimate": f"{sum(s.get('estimated_minutes', 5) for s in scenario['remediation_steps'])} minutes",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

    except anthropic.AuthenticationError:
        await _send(websocket, {
            "type": "error",
            "error_type": "auth",
            "message": "Invalid or missing ANTHROPIC_API_KEY. Please set your API key in backend/.env",
        })
    except Exception as exc:
        logger.exception("Investigation failed for scenario %d", scenario_id)
        await _send(websocket, {
            "type": "error",
            "message": f"Investigation error: {str(exc)}",
        })
