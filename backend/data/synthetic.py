"""
Synthetic data loader for the Payment Control Tower.

All static data is stored in JSON files following real API response formats:
  - Datadog Metrics API format  (/api/v1/query)
  - Datadog Logs API format     (/api/v2/logs/events/search)
  - Datadog Monitors API format (/api/v1/monitor)
  - Datadog Service Checks format (/api/v1/check_run)
  - Datadog Events format       (/api/v1/events)
  - ServiceNow Change Request format (/api/now/table/change_request)
  - ServiceNow Incident format  (/api/now/table/incident)

This module loads those JSON files at import time and exposes the same
public function API that tools.py expects.  Scenario-specific data is
applied as an overlay on top of the baseline data.
"""
import json
import random
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# File loading helpers
# All paths are resolved relative to this file so the loader works regardless
# of the working directory.
# ---------------------------------------------------------------------------

_HERE = Path(__file__).parent


def _load(relative_path: str) -> dict | list:
    """Load a JSON file relative to this module's directory."""
    full_path = _HERE / relative_path
    with full_path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


# ---------------------------------------------------------------------------
# Pre-load all JSON files once at module init.
# This avoids repeated disk I/O on every function call.
# ---------------------------------------------------------------------------

# Loads from Datadog Metrics API format (/api/v1/query)
_METRICS_BASELINE = _load("datadog/metrics/baseline.json")
_METRICS_S1 = _load("datadog/metrics/scenario_1.json")
_METRICS_S2 = _load("datadog/metrics/scenario_2.json")
_METRICS_S3 = _load("datadog/metrics/scenario_3.json")

# Loads from Datadog Logs API format (/api/v2/logs/events/search)
_LOGS_S1 = _load("datadog/logs/scenario_1.json")
_LOGS_S2 = _load("datadog/logs/scenario_2.json")
_LOGS_S3 = _load("datadog/logs/scenario_3.json")

# Loads from Datadog Monitors API format (/api/v1/monitor)
_MONITORS_BASELINE = _load("datadog/monitors/baseline.json")
_MONITORS_S1 = _load("datadog/monitors/scenario_1.json")
_MONITORS_S2 = _load("datadog/monitors/scenario_2.json")
_MONITORS_S3 = _load("datadog/monitors/scenario_3.json")

# Loads from Datadog Service Checks format (/api/v1/check_run)
_SERVICE_CHECKS_BASELINE = _load("datadog/service_checks/baseline.json")
_SERVICE_CHECKS_S1 = _load("datadog/service_checks/scenario_1.json")
_SERVICE_CHECKS_S2 = _load("datadog/service_checks/scenario_2.json")
_SERVICE_CHECKS_S3 = _load("datadog/service_checks/scenario_3.json")

# Loads from Datadog Events format (/api/v1/events)
_EVENTS_S1 = _load("datadog/events/scenario_1.json")
_EVENTS_S2 = _load("datadog/events/scenario_2.json")
_EVENTS_S3 = _load("datadog/events/scenario_3.json")

# Loads from ServiceNow Change Request format (/api/now/table/change_request)
_CHANGE_REQUESTS = _load("servicenow/change_requests.json")

# Loads from ServiceNow Incident format (/api/now/table/incident)
_INCIDENTS = _load("servicenow/incidents.json")

# Mapping from scenario_id to scenario-specific overlay files
_SCENARIO_METRICS = {1: _METRICS_S1, 2: _METRICS_S2, 3: _METRICS_S3}
_SCENARIO_LOGS = {1: _LOGS_S1, 2: _LOGS_S2, 3: _LOGS_S3}
_SCENARIO_MONITORS = {1: _MONITORS_S1, 2: _MONITORS_S2, 3: _MONITORS_S3}
_SCENARIO_SERVICE_CHECKS = {
    1: _SERVICE_CHECKS_S1,
    2: _SERVICE_CHECKS_S2,
    3: _SERVICE_CHECKS_S3,
}
_SCENARIO_EVENTS = {1: _EVENTS_S1, 2: _EVENTS_S2, 3: _EVENTS_S3}


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _build_payment_type_map(metrics_doc: dict) -> dict:
    """
    Extract payment-type attributes from a Datadog Metrics API response
    and return a dict keyed by payment_type (ACH, RTP, Zelle, Wire).
    Only series entries that carry a 'payment_type' attribute are included.
    """
    result = {}
    for series in metrics_doc.get("series", []):
        attrs = series.get("attributes", {})
        pt = attrs.get("payment_type")
        if pt:
            result[pt] = {
                "volume": attrs.get("volume_1h"),
                "success_rate": attrs.get("success_rate") if "success_rate" in attrs else series["pointlist"][0][1],
                "avg_latency_ms": attrs.get("avg_latency_ms"),
                "error_rate": attrs.get("error_rate"),
                "tps": attrs.get("tps"),
                "p99_latency_ms": attrs.get("p99_latency_ms"),
            }
            if "error_breakdown" in attrs:
                result[pt]["error_breakdown"] = attrs["error_breakdown"]
    return result


def _build_queue_map(metrics_doc: dict) -> dict:
    """
    Extract MQ queue attributes from a Datadog Metrics API response.
    Returns a dict keyed by queue_name.
    """
    result = {}
    for series in metrics_doc.get("series", []):
        attrs = series.get("attributes", {})
        qname = attrs.get("queue_name")
        if qname:
            result[qname] = {
                "queue_depth": attrs.get("queue_depth"),
                "queue_capacity": attrs.get("queue_capacity"),
                "queue_depth_pct": attrs.get("depth_pct"),
                "enqueue_rate": attrs.get("enqueue_rate"),
                "dequeue_rate": attrs.get("dequeue_rate"),
                "consumer_count": attrs.get("consumer_count"),
                "oldest_message_age_sec": attrs.get("oldest_message_age_sec"),
                "status": attrs.get("status", "OK"),
            }
            if "consumer_lag" in attrs:
                result[qname]["consumer_lag"] = attrs["consumer_lag"]
            if "consumer_health" in attrs:
                result[qname]["consumer_health"] = attrs["consumer_health"]
    return result


def _build_db_map(metrics_doc: dict) -> dict:
    """
    Extract DB connection pool attributes from a Datadog Metrics API response.
    Returns a dict keyed by db_name.
    """
    result = {}
    for series in metrics_doc.get("series", []):
        attrs = series.get("attributes", {})
        db = attrs.get("db_name")
        if db:
            entry = {
                "connection_pool_used": attrs.get("connection_pool_used"),
                "connection_pool_max": attrs.get("connection_pool_max"),
                "connection_pool_pct": attrs.get("connection_pool_pct"),
                "avg_query_time_ms": attrs.get("avg_query_time_ms"),
                "active_queries": attrs.get("active_queries"),
                "idle_connections": attrs.get("idle_connections"),
                "waiting_connections": attrs.get("waiting_connections", 0),
                "status": attrs.get("status", "OK"),
                "connect_timeout_ms": attrs.get("connect_timeout_ms"),
            }
            if "timeout_change" in attrs:
                entry["timeout_change"] = attrs["timeout_change"]
            if "pool_exhaustion_cause" in attrs:
                entry["pool_exhaustion_cause"] = attrs["pool_exhaustion_cause"]
            result[db] = entry
    return result


def _build_api_map(metrics_doc: dict) -> dict:
    """
    Extract API gateway attributes from a Datadog Metrics API response.
    Returns a dict keyed by api_name.
    """
    result = {}
    for series in metrics_doc.get("series", []):
        attrs = series.get("attributes", {})
        api = attrs.get("api_name")
        if api:
            entry = {
                "rps": attrs.get("rps"),
                "success_rate": attrs.get("success_rate"),
                "http_429_rate": attrs.get("http_429_rate"),
                "http_5xx_rate": attrs.get("http_5xx_rate"),
                "avg_latency_ms": attrs.get("avg_latency_ms"),
                "p99_latency_ms": attrs.get("p99_latency_ms"),
                "rate_limit_quota": attrs.get("rate_limit_quota"),
                "rate_limit_used_pct": attrs.get("rate_limit_used_pct"),
                "status": attrs.get("status", "OK"),
            }
            if "retry_amplification_factor" in attrs:
                entry["retry_amplification_factor"] = attrs["retry_amplification_factor"]
            if "root_cause_hint" in attrs:
                entry["root_cause_hint"] = attrs["root_cause_hint"]
            result[api] = entry
    return result


def _build_cert_map(metrics_doc: dict) -> dict:
    """
    Extract TLS certificate attributes from a Datadog Metrics API response.
    Returns a dict keyed by cert subject (service.prod.internal convention).
    """
    result = {}
    for series in metrics_doc.get("series", []):
        if series.get("metric") != "tls.cert.days_to_expiry":
            continue
        attrs = series.get("attributes", {})
        subject = attrs.get("cert_subject", "")
        if subject:
            entry = {
                "subject": subject,
                "issuer": attrs.get("cert_issuer"),
                "valid_to": attrs.get("valid_to"),
                "status": attrs.get("status", "VALID"),
                "auto_renewal": attrs.get("renewal_status", "ENABLED"),
            }
            if "valid_from" in attrs:
                entry["valid_from"] = attrs["valid_from"]
            if "last_renewed" in attrs:
                entry["last_renewed"] = attrs["last_renewed"]
            if "renewal_error" in attrs:
                entry["renewal_error"] = attrs["renewal_error"]
            if "days_overdue" in attrs:
                entry["days_overdue"] = attrs["days_overdue"]
            if "hours_overdue" in attrs:
                entry["hours_overdue"] = attrs["hours_overdue"]
            # Derive the key from subject (CN=name -> name)
            key = subject.replace("CN=", "")
            result[key] = entry
    return result


def _merge_metrics(base_doc: dict, overlay_doc: dict) -> dict:
    """
    Merge an overlay Datadog Metrics response on top of a baseline.
    For each series in the overlay, replace or add the matching series
    in the baseline, matched by (metric, scope) or by payment_type/queue_name/db_name/api_name/cert_subject.
    Returns a new merged document (does not mutate inputs).
    """
    merged = deepcopy(base_doc)
    overlay_series = overlay_doc.get("series", [])

    # Index baseline series by a composite key for fast lookup
    def _series_key(s: dict) -> str:
        attrs = s.get("attributes", {})
        # Use the most specific identifier available
        for field in ("payment_type", "queue_name", "db_name", "api_name", "cert_subject"):
            if field in attrs:
                return f"{s['metric']}:{field}:{attrs[field]}"
        return f"{s['metric']}:{s.get('scope', '')}"

    base_index = {_series_key(s): i for i, s in enumerate(merged["series"])}

    for overlay_s in overlay_series:
        key = _series_key(overlay_s)
        if key in base_index:
            # Deep-merge attributes so only provided overlay fields override baseline
            base_s = merged["series"][base_index[key]]
            base_attrs = base_s.get("attributes", {})
            overlay_attrs = overlay_s.get("attributes", {})
            base_attrs.update(overlay_attrs)
            base_s["attributes"] = base_attrs
            # Update pointlist to reflect new primary value
            if overlay_s.get("pointlist"):
                base_s["pointlist"] = overlay_s["pointlist"]
        else:
            # New series not in baseline — append it
            merged["series"].append(deepcopy(overlay_s))

    return merged


def _merge_service_checks(base_doc: dict, overlay_doc: dict) -> dict:
    """
    Merge scenario service checks over the baseline.
    Overlay checks replace baseline checks with the same service_key.
    """
    merged = deepcopy(base_doc)
    base_index = {c["service_key"]: i for i, c in enumerate(merged["checks"])}
    for check in overlay_doc.get("checks", []):
        key = check["service_key"]
        if key in base_index:
            merged["checks"][base_index[key]].update(check)
        else:
            merged["checks"].append(deepcopy(check))
    return merged


def _get_merged_metrics(scenario_id: Optional[int]) -> dict:
    """Return the fully merged Datadog Metrics document for the given scenario."""
    if scenario_id and scenario_id in _SCENARIO_METRICS:
        return _merge_metrics(_METRICS_BASELINE, _SCENARIO_METRICS[scenario_id])
    return _METRICS_BASELINE


def _get_merged_service_checks(scenario_id: Optional[int]) -> dict:
    """Return the fully merged service checks document for the given scenario."""
    if scenario_id and scenario_id in _SCENARIO_SERVICE_CHECKS:
        return _merge_service_checks(
            _SERVICE_CHECKS_BASELINE, _SCENARIO_SERVICE_CHECKS[scenario_id]
        )
    return _SERVICE_CHECKS_BASELINE


# ---------------------------------------------------------------------------
# Public API — same signatures as before, keeping tools.py unchanged
# ---------------------------------------------------------------------------

def get_current_metrics(scenario_id: Optional[int] = None) -> dict:
    """
    Returns current real-time metrics per payment type.
    Loads from Datadog Metrics API format; applies scenario overlay when set.
      1 = ACH degraded (TLS cert expiry)
      2 = Wire degraded (MQ saturation)
      3 = Zelle + RTP degraded (rate-limit cascade)
    """
    merged = _get_merged_metrics(scenario_id)
    payment_types = _build_payment_type_map(merged)

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "scenario_id": scenario_id,
        "payment_types": payment_types,
        "total_tps": round(sum(v["tps"] for v in payment_types.values() if v.get("tps")), 1),
    }


def get_historical_metrics(hours: int = 24) -> list:
    """
    Returns hourly metrics for the past N hours.
    Historical time-series are generated dynamically (not stored as static JSON)
    because they represent continuous trends, not a fixed snapshot.
    The last 2 hours show degradation to simulate an evolving incident.
    """
    history = []
    now = datetime.now(timezone.utc)
    rng = random.Random(42)

    for h in range(hours, 0, -1):
        ts = now - timedelta(hours=h)
        degradation = 1.0 if h > 2 else (0.7 if h > 1 else 0.5)
        history.append({
            "timestamp": ts.isoformat(),
            "hour": ts.strftime("%H:%M"),
            "ACH": {
                "volume": int(rng.gauss(14800, 600) * degradation),
                "success_rate": round(rng.gauss(99.1, 0.2) * degradation, 2),
                "avg_latency_ms": int(rng.gauss(320, 20) / degradation),
            },
            "RTP": {
                "volume": int(rng.gauss(6300, 300) * degradation),
                "success_rate": round(rng.gauss(99.4, 0.15) * degradation, 2),
                "avg_latency_ms": int(rng.gauss(180, 10) / degradation),
            },
            "Zelle": {
                "volume": int(rng.gauss(9200, 400) * degradation),
                "success_rate": round(rng.gauss(99.0, 0.25) * degradation, 2),
                "avg_latency_ms": int(rng.gauss(240, 15) / degradation),
            },
            "Wire": {
                "volume": int(rng.gauss(2200, 150) * degradation),
                "success_rate": round(rng.gauss(98.7, 0.3) * degradation, 2),
                "avg_latency_ms": int(rng.gauss(1800, 100) / degradation),
            },
        })
    return history


def get_active_alerts(scenario_id: Optional[int] = None) -> list:
    """
    Returns active monitoring alerts for the current scenario.
    Loads from Datadog Events format (/api/v1/events).
    """
    if scenario_id not in _SCENARIO_EVENTS:
        return []

    events_doc = _SCENARIO_EVENTS[scenario_id]
    alerts = []
    for event in events_doc.get("events", []):
        # Map from Datadog Events format to the flat alert dict tools.py expects
        alert = {
            "id": event.get("internal_id", str(event.get("id", ""))),
            "severity": event.get("severity", "P2"),
            "title": event["title"],
            "message": event["text"],
            "service": event.get("resource", ""),
            "source": event.get("source_type_name", "Datadog"),
            "timestamp": datetime.fromtimestamp(
                event["date_happened"], tz=timezone.utc
            ).isoformat(),
        }
        # Carry through any extra diagnostic fields present in the event
        for extra_field in (
            "error_code", "affected_count", "cert_subject", "expiry",
            "queue_name", "queue_depth_pct", "connections_used", "connections_max",
            "http_429_rate", "misrouted_pct",
        ):
            if extra_field in event:
                alert[extra_field] = event[extra_field]
        alerts.append(alert)
    return alerts


def get_system_health(scenario_id: Optional[int] = None) -> dict:
    """
    Returns health status of all core platform services.
    Loads from Datadog Service Checks format (/api/v1/check_run).
    Baseline is overridden by scenario-specific check results.
    """
    merged = _get_merged_service_checks(scenario_id)

    health = {}
    for check in merged.get("checks", []):
        key = check["service_key"]
        # Map Datadog status codes: 0=OK, 1=WARNING, 2=CRITICAL, 3=UNKNOWN
        status_map = {0: "OK", 1: "WARNING", 2: "CRITICAL", 3: "UNKNOWN"}
        health[key] = {
            "status": check.get("status_label") or status_map.get(check.get("status", 0), "UNKNOWN"),
            "last_check": datetime.now(timezone.utc).isoformat(),
            "latency_ms": check.get("latency_ms", 0),
            "uptime_pct": check.get("uptime_pct", 100.0),
            "version": check.get("version", ""),
            "instances": check.get("instances", 1),
            "key_metric": check.get("key_metric", check.get("message", "")),
        }
    return health


def get_logs(
    scenario_id: int,
    query: Optional[str] = None,
    severity: Optional[str] = None,
    limit: int = 50,
) -> list:
    """
    Returns log entries for a given scenario.
    Loads from Datadog Logs API format (/api/v2/logs/events/search).
    Filters by severity and keyword query when provided.
    """
    if scenario_id not in _SCENARIO_LOGS:
        return []

    logs_doc = _SCENARIO_LOGS[scenario_id]
    entries = []

    for log_entry in logs_doc.get("data", []):
        attrs = log_entry.get("attributes", {})
        inner = attrs.get("attributes", {})

        # Map from Datadog Logs API format to the flat log dict tools.py expects
        entry = {
            "timestamp": attrs.get("timestamp", ""),
            "level": inner.get("level", attrs.get("status", "INFO")).upper(),
            "service": attrs.get("service", ""),
            "pod": inner.get("pod", attrs.get("host", "")),
            "message": attrs.get("message", ""),
        }
        if inner.get("trace_id"):
            entry["trace_id"] = inner["trace_id"]
        if inner.get("stack_trace"):
            entry["stack_trace"] = inner["stack_trace"]
        if inner.get("transaction_id"):
            entry["transaction_id"] = inner["transaction_id"]
        if inner.get("amount"):
            entry["amount"] = inner["amount"]
        if inner.get("change_id"):
            entry["change_id"] = inner["change_id"]

        entries.append(entry)

    # Filter by severity level (matches against the 'level' field)
    if severity:
        entries = [e for e in entries if e["level"] == severity.upper()]

    # Simple keyword filter applied to message and service fields
    if query:
        entries = [
            e for e in entries
            if query.lower() in e["message"].lower()
            or query.lower() in e.get("service", "").lower()
        ]

    return entries[:limit]


def get_change_requests(days: int = 7) -> list:
    """
    Returns recent change requests.
    Loads from ServiceNow Change Request format (/api/now/table/change_request).
    Parses the ServiceNow display_value/value envelope into a flat dict.
    """
    # The 'days' parameter is accepted for API compatibility; the JSON contains
    # all CRs and we return them all (real impl would filter by date).
    results = []
    for cr in _CHANGE_REQUESTS.get("result", []):

        def _val(field: str) -> str:
            """Extract the plain value from a ServiceNow field envelope."""
            f = cr.get(field, {})
            return f.get("display_value", "") if isinstance(f, dict) else str(f)

        correlated_raw = _val("u_correlated_scenario")
        correlated = int(correlated_raw) if correlated_raw.isdigit() else None

        results.append({
            "id": _val("u_internal_id"),
            "title": _val("short_description"),
            "description": _val("description"),
            "deployed_by": _val("assigned_to"),
            "deployed_at": _val("start_date"),
            "status": "DEPLOYED",
            "environment": _val("environment"),
            "risk": _val("risk").upper(),
            "rollback_plan": _val("u_rollback_plan"),
            "ticket": _val("correlation_id"),
            "correlated_scenario": correlated,
        })
    return results


def get_certificate_status(scenario_id: Optional[int] = None) -> dict:
    """
    Returns TLS certificate status for key services.
    Loads from Datadog Metrics API format (tls.cert.days_to_expiry series).
    Scenario overlay replaces certificate fields for affected services.
    """
    merged = _get_merged_metrics(scenario_id)
    return _build_cert_map(merged)


def get_mq_metrics(scenario_id: Optional[int] = None) -> dict:
    """
    Returns IBM MQ queue metrics.
    Loads from Datadog Metrics API format (mq.queue.depth_pct series).
    """
    merged = _get_merged_metrics(scenario_id)
    return _build_queue_map(merged)


def get_database_metrics(scenario_id: Optional[int] = None) -> dict:
    """
    Returns PostgreSQL / PgBouncer connection pool metrics.
    Loads from Datadog Metrics API format (db.connection_pool.used_pct series).
    """
    merged = _get_merged_metrics(scenario_id)
    return _build_db_map(merged)


def get_api_metrics(scenario_id: Optional[int] = None) -> dict:
    """
    Returns external API call stats for the API gateway.
    Loads from Datadog Metrics API format (api.gateway.rps series).
    """
    merged = _get_merged_metrics(scenario_id)
    return _build_api_map(merged)


def get_similar_incidents() -> list:
    """
    Returns historical incidents from the knowledge base for correlation.
    Loads from ServiceNow Incident format (/api/now/table/incident).
    Parses the ServiceNow display_value/value envelope into a flat dict.
    """
    results = []
    for inc in _INCIDENTS.get("result", []):

        def _val(field: str) -> str:
            """Extract the plain value from a ServiceNow field envelope."""
            f = inc.get(field, {})
            return f.get("display_value", "") if isinstance(f, dict) else str(f)

        payment_types_str = _val("u_payment_types_affected")
        payment_types = [pt.strip() for pt in payment_types_str.split(",") if pt.strip()]

        results.append({
            "id": _val("u_internal_id"),
            "title": _val("u_incident_title"),
            "similarity": float(_val("u_similarity_score") or 0),
            "date": _val("u_incident_date"),
            "root_cause": _val("u_root_cause"),
            "resolution": _val("close_notes"),
            "mttr_minutes": int(_val("u_mttr_minutes") or 0),
            "payment_types_affected": payment_types,
        })
    return results


def get_monitor_statuses(scenario_id: Optional[int] = None) -> list:
    """
    Returns Datadog monitor statuses.
    Loads from Datadog Monitors API format (/api/v1/monitor).
    Baseline monitor list is overlaid with scenario-specific state changes.
    """
    # Build baseline monitor list indexed by monitor id for fast overlay
    monitors = deepcopy(_MONITORS_BASELINE)
    monitor_index = {m["id"]: i for i, m in enumerate(monitors)}

    # Apply scenario overlay: update overall_state and current_value for affected monitors
    if scenario_id and scenario_id in _SCENARIO_MONITORS:
        for overlay_m in _SCENARIO_MONITORS[scenario_id]:
            mid = overlay_m.get("id")
            if mid in monitor_index:
                monitors[monitor_index[mid]].update(overlay_m)

    # Return the simplified flat format that tools.py / the frontend expects
    return [
        {
            "name": m["name"],
            "status": m.get("overall_state", "OK"),
            "value": m.get("current_value", ""),
            "threshold": m.get("threshold_display", ""),
        }
        for m in monitors
    ]


def get_kpi_summary(scenario_id: Optional[int] = None) -> dict:
    """
    Returns top-level KPI numbers for the dashboard header cards.
    Computed from the merged metrics data; scenario overrides drive the values.
    """
    # KPI values are derived from the current metrics state, same as before.
    # They are not stored in JSON because they are aggregations of other metrics.
    base = {
        "total_tps": 90.5,
        "overall_success_rate": 99.2,
        "failed_transactions_1h": 142,
        "avg_latency_ms": 685,
        "active_alerts": 0,
        "revenue_at_risk_usd": 0,
        "sla_compliance_pct": 99.97,
    }

    if scenario_id == 1:
        base.update({
            "overall_success_rate": 74.8,
            "failed_transactions_1h": 12940,
            "avg_latency_ms": 2840,
            "active_alerts": 4,
            "revenue_at_risk_usd": 2400000,
        })
    elif scenario_id == 2:
        base.update({
            "overall_success_rate": 81.2,
            "failed_transactions_1h": 1662,
            "avg_latency_ms": 9840,
            "active_alerts": 4,
            "revenue_at_risk_usd": 890000,
        })
    elif scenario_id == 3:
        base.update({
            "overall_success_rate": 68.4,
            "failed_transactions_1h": 14820,
            "avg_latency_ms": 3650,
            "active_alerts": 4,
            "revenue_at_risk_usd": 3100000,
        })

    return base
