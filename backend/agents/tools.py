"""
Tool definitions and execution functions for the AI investigation agent.

This module defines:
1. TOOL_SCHEMAS: The JSON schema list passed to the Claude API for tool_use
2. execute_tool(): Dispatches tool calls to the appropriate synthetic data functions

The tools mirror what a real SRE would query during incident investigation:
metrics, logs, health checks, change records, certs, queues, databases, and APIs.
"""
import json
from typing import Any, Dict

from data.synthetic import (
    get_active_alerts,
    get_api_metrics,
    get_certificate_status,
    get_current_metrics,
    get_database_metrics,
    get_historical_metrics,
    get_logs,
    get_mq_metrics,
    get_monitor_statuses,
    get_similar_incidents,
    get_system_health,
    get_change_requests,
)

# Claude API tool schema definitions
# Each entry follows the Anthropic tool_use format:
# { "name": str, "description": str, "input_schema": { "type": "object", "properties": {...}, "required": [...] } }
TOOL_SCHEMAS = [
    {
        "name": "get_transaction_metrics",
        "description": (
            "Fetch real-time transaction metrics for a specific payment type (ACH, RTP, Zelle, Wire). "
            "Returns success rate, TPS, latency, and error breakdown. Use this first to identify which "
            "payment type is degraded."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "payment_type": {
                    "type": "string",
                    "enum": ["ACH", "RTP", "Zelle", "Wire", "ALL"],
                    "description": "Payment type to query. Use ALL for overview.",
                },
                "time_window": {
                    "type": "string",
                    "description": "Time window for metrics, e.g. '5m', '1h', '24h'",
                },
            },
            "required": ["payment_type", "time_window"],
        },
    },
    {
        "name": "get_system_health_status",
        "description": (
            "Check health status of a platform service. Returns OK/WARNING/CRITICAL status, "
            "latency, uptime, and a key diagnostic metric. Use to identify which services are degraded."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "service_name": {
                    "type": "string",
                    "description": "Service name (e.g., 'payment-gateway', 'mq-service', 'cert-manager', 'api-gateway', 'db-cluster', 'dns-service', 'ALL')",
                },
            },
            "required": ["service_name"],
        },
    },
    {
        "name": "search_application_logs",
        "description": (
            "Search application logs for error patterns, stack traces, and events. "
            "Returns log entries with timestamps, severity, and stack traces. "
            "Use to find the specific error messages and sequence of events."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query keyword (e.g., 'SSL', 'timeout', 'permission', '429')",
                },
                "severity": {
                    "type": "string",
                    "enum": ["ERROR", "CRITICAL", "WARN", "INFO"],
                    "description": "Filter by log severity level",
                },
                "time_window": {
                    "type": "string",
                    "description": "Time window to search, e.g. '1h', '6h', '24h'",
                },
            },
            "required": ["query"],
        },
    },
    {
        "name": "get_recent_change_requests",
        "description": (
            "Retrieve recent change requests and deployments. Critical for identifying "
            "changes that correlate with incident start time. Returns CR number, description, "
            "deployed by, time, and risk level."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "days_back": {
                    "type": "integer",
                    "description": "Number of days back to search for changes (default: 7)",
                    "minimum": 1,
                    "maximum": 30,
                },
            },
            "required": ["days_back"],
        },
    },
    {
        "name": "check_certificate_status",
        "description": (
            "Check TLS certificate validity and auto-renewal status for a service. "
            "Returns expiry date, renewal status, and any renewal errors. "
            "Use when SSL/TLS errors are present."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "service_name": {
                    "type": "string",
                    "description": "Service hostname to check (e.g., 'payment-gateway.prod.internal')",
                },
            },
            "required": ["service_name"],
        },
    },
    {
        "name": "get_mq_queue_metrics",
        "description": (
            "Get IBM MQ queue depth, consumer lag, enqueue/dequeue rates, and consumer health. "
            "Use when wire transfer delays or message processing issues are present."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "queue_name": {
                    "type": "string",
                    "description": "Queue name (e.g., 'WIRE.OUTBOUND.PROD', 'ACH.OUTBOUND.PROD', 'ALL')",
                },
            },
            "required": ["queue_name"],
        },
    },
    {
        "name": "get_database_connection_metrics",
        "description": (
            "Get PostgreSQL/PgBouncer connection pool utilization, active queries, "
            "wait times, and configuration. Use when consumers or services report DB timeouts."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "db_name": {
                    "type": "string",
                    "description": "Database cluster name (e.g., 'wire-db-cluster-prod', 'ach-db-cluster-prod', 'ALL')",
                },
            },
            "required": ["db_name"],
        },
    },
    {
        "name": "get_api_gateway_metrics",
        "description": (
            "Get external API call statistics including request rate, 429 rate-limit errors, "
            "5xx errors, and rate limit quota usage. Use when external API errors (429, 503) are present."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "api_name": {
                    "type": "string",
                    "description": "API name (e.g., 'fedwire-api', 'swift-gpi', 'ALL')",
                },
            },
            "required": ["api_name"],
        },
    },
    {
        "name": "get_historical_similar_incidents",
        "description": (
            "Search the historical incident knowledge base for similar past incidents. "
            "Returns past incidents with root causes and MTTR. Useful for pattern recognition "
            "and applying known remediation patterns."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "description": {
                    "type": "string",
                    "description": "Description of the current incident to find similar historical cases",
                },
            },
            "required": ["description"],
        },
    },
    {
        "name": "get_monitor_alerts",
        "description": (
            "Get current monitoring alerts (Datadog/CloudWatch style) for a service or all services. "
            "Returns alert name, status (OK/WARNING/CRITICAL), current value vs threshold."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "service_name": {
                    "type": "string",
                    "description": "Service name or 'ALL' for all monitors",
                },
            },
            "required": ["service_name"],
        },
    },
]


def execute_tool(tool_name: str, tool_input: Dict[str, Any], scenario_id: int) -> Any:
    """
    Dispatch a tool call from the Claude agent to the appropriate synthetic data function.

    Each tool maps to one or more synthetic data generators, with scenario_id
    injected so the data reflects the active incident.

    Returns a dict/list that will be serialized as the tool result for Claude.
    """
    if tool_name == "get_transaction_metrics":
        payment_type = tool_input.get("payment_type", "ALL")
        metrics = get_current_metrics(scenario_id=scenario_id)
        if payment_type == "ALL":
            return metrics
        # Return just the requested payment type's metrics
        payment_data = metrics["payment_types"].get(payment_type, {})
        return {
            "payment_type": payment_type,
            "metrics": payment_data,
            "timestamp": metrics["timestamp"],
            "scenario_id": scenario_id,
        }

    elif tool_name == "get_system_health_status":
        service_name = tool_input.get("service_name", "ALL")
        health = get_system_health(scenario_id=scenario_id)
        if service_name == "ALL":
            return health
        return {service_name: health.get(service_name, {"status": "UNKNOWN"})}

    elif tool_name == "search_application_logs":
        query = tool_input.get("query")
        severity = tool_input.get("severity")
        logs = get_logs(scenario_id=scenario_id, query=query, severity=severity)
        return {"logs": logs, "count": len(logs), "query": query}

    elif tool_name == "get_recent_change_requests":
        days_back = tool_input.get("days_back", 7)
        changes = get_change_requests(days=days_back)
        return {"change_requests": changes, "count": len(changes)}

    elif tool_name == "check_certificate_status":
        cert_status = get_certificate_status(scenario_id=scenario_id)
        service_name = tool_input.get("service_name", "")
        # Try to find the specific cert, or return all
        for key, val in cert_status.items():
            if service_name.lower() in key.lower():
                return {key: val}
        return cert_status

    elif tool_name == "get_mq_queue_metrics":
        queue_name = tool_input.get("queue_name", "ALL")
        mq_data = get_mq_metrics(scenario_id=scenario_id)
        if queue_name == "ALL":
            return mq_data
        return {queue_name: mq_data.get(queue_name, {"status": "UNKNOWN"})}

    elif tool_name == "get_database_connection_metrics":
        db_name = tool_input.get("db_name", "ALL")
        db_data = get_database_metrics(scenario_id=scenario_id)
        if db_name == "ALL":
            return db_data
        return {db_name: db_data.get(db_name, {"status": "UNKNOWN"})}

    elif tool_name == "get_api_gateway_metrics":
        api_name = tool_input.get("api_name", "ALL")
        api_data = get_api_metrics(scenario_id=scenario_id)
        if api_name == "ALL":
            return api_data
        return {api_name: api_data.get(api_name, {"status": "UNKNOWN"})}

    elif tool_name == "get_historical_similar_incidents":
        return {"similar_incidents": get_similar_incidents()}

    elif tool_name == "get_monitor_alerts":
        monitors = get_monitor_statuses(scenario_id=scenario_id)
        service_name = tool_input.get("service_name", "ALL").lower()
        if service_name == "all":
            return {"monitors": monitors}
        # Filter monitors related to the requested service
        filtered = [m for m in monitors if service_name in m["name"].lower()]
        return {"monitors": filtered}

    else:
        return {"error": f"Unknown tool: {tool_name}"}
