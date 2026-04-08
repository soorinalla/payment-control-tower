"""
Synthetic data generator for the Payment Control Tower.

Generates realistic financial metrics, logs, alerts, and system health data
for three incident scenarios. Data is deterministic enough to be useful
for demonstration but includes realistic variance.
"""
import random
import time
from datetime import datetime, timedelta, timezone
from typing import Optional


def _ts(offset_seconds: int = 0) -> str:
    """Return an ISO-8601 timestamp offset from now."""
    dt = datetime.now(timezone.utc) - timedelta(seconds=abs(offset_seconds))
    return dt.isoformat()


def get_current_metrics(scenario_id: Optional[int] = None) -> dict:
    """
    Returns current real-time metrics per payment type.
    scenario_id drives which payment type shows degradation:
      1 = ACH degraded (TLS cert expiry)
      2 = Wire degraded (MQ saturation)
      3 = Zelle + RTP degraded (rate-limit cascade)
    """
    base = {
        "ACH": {
            "volume": 14820,
            "success_rate": 99.2,
            "avg_latency_ms": 320,
            "error_rate": 0.8,
            "tps": 41.2,
            "p99_latency_ms": 780,
        },
        "RTP": {
            "volume": 6340,
            "success_rate": 99.5,
            "avg_latency_ms": 180,
            "error_rate": 0.5,
            "tps": 17.6,
            "p99_latency_ms": 420,
        },
        "Zelle": {
            "volume": 9210,
            "success_rate": 99.1,
            "avg_latency_ms": 240,
            "error_rate": 0.9,
            "tps": 25.6,
            "p99_latency_ms": 600,
        },
        "Wire": {
            "volume": 2180,
            "success_rate": 98.8,
            "avg_latency_ms": 1800,
            "error_rate": 1.2,
            "tps": 6.1,
            "p99_latency_ms": 4200,
        },
    }

    if scenario_id == 1:
        # TLS cert expiry: ACH transactions fail with SSL handshake errors
        base["ACH"].update({
            "success_rate": 12.3,
            "avg_latency_ms": 8500,
            "error_rate": 87.7,
            "tps": 5.1,
            "p99_latency_ms": 15000,
            "error_breakdown": {
                "SSL_HANDSHAKE_FAILURE": 82.4,
                "CONNECTION_TIMEOUT": 5.3,
                "OTHER": 0.0,
            },
        })
    elif scenario_id == 2:
        # MQ saturation: Wire transfers stuck in queue
        base["Wire"].update({
            "success_rate": 23.7,
            "avg_latency_ms": 45000,
            "error_rate": 76.3,
            "tps": 1.2,
            "p99_latency_ms": 120000,
            "queue_depth_pct": 95.4,
            "error_breakdown": {
                "QUEUE_TIMEOUT": 58.1,
                "CONSUMER_UNAVAILABLE": 14.6,
                "DB_CONNECTION_TIMEOUT": 3.6,
            },
        })
    elif scenario_id == 3:
        # Rate-limit cascade: Zelle + RTP getting 429s from Fedwire
        base["Zelle"].update({
            "success_rate": 31.4,
            "avg_latency_ms": 3200,
            "error_rate": 68.6,
            "tps": 8.1,
            "p99_latency_ms": 9000,
            "error_breakdown": {
                "HTTP_429_RATE_LIMITED": 59.2,
                "HTTP_503_SERVICE_UNAVAILABLE": 9.4,
            },
        })
        base["RTP"].update({
            "success_rate": 28.9,
            "avg_latency_ms": 4100,
            "error_rate": 71.1,
            "tps": 5.1,
            "p99_latency_ms": 12000,
            "error_breakdown": {
                "HTTP_429_RATE_LIMITED": 64.8,
                "HTTP_503_SERVICE_UNAVAILABLE": 6.3,
            },
        })

    return {
        "timestamp": _ts(),
        "scenario_id": scenario_id,
        "payment_types": base,
        "total_tps": sum(v["tps"] for v in base.values()),
    }


def get_historical_metrics(hours: int = 24) -> list:
    """
    Returns hourly metrics for the past N hours.
    The last 2 hours show degradation to simulate an evolving incident.
    """
    history = []
    now = datetime.now(timezone.utc)

    # Randomize a seed so values are consistent within a session
    rng = random.Random(42)

    for h in range(hours, 0, -1):
        ts = now - timedelta(hours=h)
        # Slight degradation in the most recent 2 hours to show trend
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
    """Returns a list of active monitoring alerts for the current scenario."""
    base_alerts = []

    if scenario_id == 1:
        base_alerts = [
            {
                "id": "ALT-20240108-001",
                "severity": "P1",
                "title": "ACH Payment Gateway - SSL Handshake Failures",
                "message": "SSL/TLS handshake failures spiking: 87.7% of ACH connections rejected by payment-gateway-prod-01",
                "service": "payment-gateway",
                "source": "Datadog Synthetic Monitor",
                "timestamp": _ts(180),
                "error_code": "SSL_HANDSHAKE_FAILURE",
                "affected_count": 12940,
            },
            {
                "id": "ALT-20240108-002",
                "severity": "P1",
                "title": "TLS Certificate Expired - payment-gateway.prod.internal",
                "message": "Certificate CN=payment-gateway.prod.internal expired 2h 14m ago. Issuer: InternalCA-G2",
                "service": "cert-manager",
                "source": "cert-manager CertificateExpiry",
                "timestamp": _ts(420),
                "cert_subject": "CN=payment-gateway.prod.internal",
                "expiry": _ts(8040),  # expired ~2hrs ago
            },
            {
                "id": "ALT-20240108-003",
                "severity": "P2",
                "title": "ACH Transaction Success Rate < 15%",
                "message": "ACH success rate at 12.3% (SLA threshold: 99%). Revenue impact: ~$2.4M/hr",
                "service": "ach-processor",
                "source": "CloudWatch Alarm",
                "timestamp": _ts(160),
            },
            {
                "id": "ALT-20240108-004",
                "severity": "P2",
                "title": "cert-manager Auto-Renewal Job Failed",
                "message": "CertificateRenewalJob/payment-gateway-cert failed with: PermissionDenied on /etc/ssl/certs/renew.sh",
                "service": "cert-manager",
                "source": "Kubernetes Events",
                "timestamp": _ts(86400 * 2),  # 2 days ago - the silent failure
            },
        ]
    elif scenario_id == 2:
        base_alerts = [
            {
                "id": "ALT-20240108-010",
                "severity": "P1",
                "title": "IBM MQ Queue Depth Critical - WIRE.OUTBOUND.PROD",
                "message": "Queue WIRE.OUTBOUND.PROD at 95.4% capacity (9,540/10,000 messages). New enqueues being rejected.",
                "service": "mq-service",
                "source": "IBM MQ Health Monitor",
                "timestamp": _ts(300),
                "queue_name": "WIRE.OUTBOUND.PROD",
                "queue_depth_pct": 95.4,
            },
            {
                "id": "ALT-20240108-011",
                "severity": "P1",
                "title": "Wire Transfer Processing Latency > 45s",
                "message": "Wire transfer avg latency 45,230ms (SLA: 3,000ms). 2,178 transfers in PENDING state.",
                "service": "wire-processor",
                "source": "Datadog APM",
                "timestamp": _ts(240),
            },
            {
                "id": "ALT-20240108-012",
                "severity": "P1",
                "title": "DB Connection Pool Exhausted - wire-db-cluster-prod",
                "message": "PostgreSQL connection pool at 100% (500/500). New connection requests timing out after 120s.",
                "service": "db-cluster",
                "source": "PgBouncer Metrics",
                "timestamp": _ts(320),
                "connections_used": 500,
                "connections_max": 500,
            },
            {
                "id": "ALT-20240108-013",
                "severity": "P2",
                "title": "Wire Consumer Group Lag Increasing",
                "message": "Consumer group wire-processor-consumers lag: 8,940 messages, increasing at 120 msg/sec",
                "service": "mq-service",
                "source": "IBM MQ Consumer Monitor",
                "timestamp": _ts(280),
            },
        ]
    elif scenario_id == 3:
        base_alerts = [
            {
                "id": "ALT-20240108-020",
                "severity": "P1",
                "title": "Zelle API - HTTP 429 Rate Limit Cascade",
                "message": "Zelle processor receiving 429 from Fedwire API: 59.2% of requests rate-limited. Retry storm in progress.",
                "service": "api-gateway",
                "source": "API Gateway Metrics",
                "timestamp": _ts(200),
                "http_429_rate": 59.2,
            },
            {
                "id": "ALT-20240108-021",
                "severity": "P1",
                "title": "RTP Payments - Fedwire Rate Limit Exceeded",
                "message": "RTP processor: Fedwire API returning 429 for 64.8% of requests. Request volume 10x baseline.",
                "service": "api-gateway",
                "source": "API Gateway Metrics",
                "timestamp": _ts(195),
            },
            {
                "id": "ALT-20240108-022",
                "severity": "P1",
                "title": "DNS Resolution Anomaly - fedwire-api.prod.internal",
                "message": "30% of DNS queries for fedwire-api.prod.internal resolving to legacy endpoint 10.8.42.100 (decommissioned). Expected: 10.14.20.50",
                "service": "dns-service",
                "source": "CoreDNS Metrics",
                "timestamp": _ts(450),
                "misrouted_pct": 30,
            },
            {
                "id": "ALT-20240108-023",
                "severity": "P2",
                "title": "Fedwire API Request Volume Spike",
                "message": "Fedwire API request volume at 10x normal baseline. Retry amplification from downstream errors suspected.",
                "service": "api-gateway",
                "source": "Fedwire Partner Monitoring",
                "timestamp": _ts(210),
            },
        ]

    return base_alerts


def get_system_health(scenario_id: Optional[int] = None) -> dict:
    """Returns health status of all core platform services."""
    # Default: everything healthy
    health = {
        "payment-gateway": {
            "status": "OK",
            "last_check": _ts(30),
            "latency_ms": 12,
            "uptime_pct": 99.97,
            "version": "v2.14.1",
            "instances": 3,
            "key_metric": "Connections: 1,240/5,000",
        },
        "mq-service": {
            "status": "OK",
            "last_check": _ts(25),
            "latency_ms": 8,
            "uptime_pct": 99.99,
            "version": "IBM MQ 9.3.4",
            "instances": 2,
            "key_metric": "Queue depth: 12%",
        },
        "cert-manager": {
            "status": "OK",
            "last_check": _ts(60),
            "latency_ms": 5,
            "uptime_pct": 99.95,
            "version": "cert-manager v1.14.2",
            "instances": 1,
            "key_metric": "Certs valid: 47/47",
        },
        "api-gateway": {
            "status": "OK",
            "last_check": _ts(15),
            "latency_ms": 22,
            "uptime_pct": 99.98,
            "version": "Kong 3.4.1",
            "instances": 4,
            "key_metric": "RPS: 1,840",
        },
        "db-cluster": {
            "status": "OK",
            "last_check": _ts(20),
            "latency_ms": 4,
            "uptime_pct": 99.99,
            "version": "PostgreSQL 15.4",
            "instances": 3,
            "key_metric": "Connections: 142/500",
        },
        "dns-service": {
            "status": "OK",
            "last_check": _ts(10),
            "latency_ms": 2,
            "uptime_pct": 100.0,
            "version": "CoreDNS 1.11.1",
            "instances": 3,
            "key_metric": "Queries/sec: 4,200",
        },
    }

    if scenario_id == 1:
        health["payment-gateway"]["status"] = "CRITICAL"
        health["payment-gateway"]["key_metric"] = "SSL failures: 87.7%"
        health["cert-manager"]["status"] = "CRITICAL"
        health["cert-manager"]["key_metric"] = "Certs valid: 46/47 (1 EXPIRED)"
    elif scenario_id == 2:
        health["mq-service"]["status"] = "CRITICAL"
        health["mq-service"]["key_metric"] = "Queue depth: 95.4% (CRITICAL)"
        health["db-cluster"]["status"] = "CRITICAL"
        health["db-cluster"]["key_metric"] = "Connections: 500/500 (EXHAUSTED)"
        health["payment-gateway"]["status"] = "WARNING"
        health["payment-gateway"]["key_metric"] = "Wire latency: 45,000ms"
    elif scenario_id == 3:
        health["api-gateway"]["status"] = "CRITICAL"
        health["api-gateway"]["key_metric"] = "429 rate: 62.0%"
        health["dns-service"]["status"] = "WARNING"
        health["dns-service"]["key_metric"] = "Misrouted: 30% to legacy"

    return health


def get_logs(
    scenario_id: int,
    query: Optional[str] = None,
    severity: Optional[str] = None,
    limit: int = 50,
) -> list:
    """
    Returns realistic log entries for a given scenario.
    The logs tell the story of the incident from the system's perspective.
    """
    logs_by_scenario = {
        1: [
            {
                "timestamp": _ts(8100),
                "level": "ERROR",
                "service": "cert-manager",
                "pod": "cert-manager-7d9b4c-x8vqp",
                "message": "CertificateRequest failed: error executing renewal script",
                "stack_trace": "PermissionError: [Errno 13] Permission denied: '/etc/ssl/certs/renew.sh'\n  at cert_manager.renewer.execute_script:142\n  at cert_manager.controller.reconcile:88",
                "trace_id": "4a9f2b1c-8d3e-4f7a-9b2c-1d5e8f3a6b9c",
            },
            {
                "timestamp": _ts(7200),
                "level": "WARN",
                "service": "cert-manager",
                "pod": "cert-manager-7d9b4c-x8vqp",
                "message": "Certificate CN=payment-gateway.prod.internal will expire in 24h, renewal failed, retrying in 1h",
                "trace_id": "4a9f2b1c-8d3e-4f7a-9b2c-1d5e8f3a6b9c",
            },
            {
                "timestamp": _ts(3600),
                "level": "WARN",
                "service": "cert-manager",
                "pod": "cert-manager-7d9b4c-x8vqp",
                "message": "Certificate CN=payment-gateway.prod.internal will expire in 1h, renewal failed",
                "trace_id": "4a9f2b1c-8d3e-4f7a-9b2c-1d5e8f3a6b9c",
            },
            {
                "timestamp": _ts(8040),
                "level": "CRITICAL",
                "service": "cert-manager",
                "pod": "cert-manager-7d9b4c-x8vqp",
                "message": "Certificate EXPIRED: CN=payment-gateway.prod.internal. All TLS connections will fail.",
                "trace_id": "5b8c3d2e-9e4f-5a8b-0c3d-2e6f9a4b7d0e",
            },
            {
                "timestamp": _ts(7800),
                "level": "ERROR",
                "service": "payment-gateway",
                "pod": "payment-gateway-prod-01",
                "message": "SSL handshake failed: javax.net.ssl.SSLHandshakeException: PKIX path validation failed: java.security.cert.CertPathValidatorException: validity check failed",
                "stack_trace": "javax.net.ssl.SSLHandshakeException: PKIX path validation failed\n  at sun.security.ssl.Alerts.getSSLException:214\n  at sun.security.ssl.SSLSocketImpl.fatal:1972\n  at sun.security.ssl.Handshaker.fatalSE:330",
                "trace_id": "6c9d4e3f-0f5a-6b9c-1d4e-3f7a0b5c8e1f",
            },
            {
                "timestamp": _ts(7750),
                "level": "ERROR",
                "service": "ach-processor",
                "pod": "ach-processor-prod-02",
                "message": "ACH transaction TXN-ACH-20240108-048291 failed: upstream payment-gateway returned SSL error",
                "trace_id": "7d0e5f4a-1a6b-7c0d-2e5f-4a8b1c6d9f2a",
                "transaction_id": "TXN-ACH-20240108-048291",
                "amount": "$42,180.00",
            },
            {
                "timestamp": _ts(7700),
                "level": "ERROR",
                "service": "ach-processor",
                "pod": "ach-processor-prod-02",
                "message": "Batch ACH-BATCH-20240108-0147: 482 of 520 transactions failed with SSL_HANDSHAKE_FAILURE",
                "trace_id": "8e1f6a5b-2b7c-8d1e-3f6a-5b9c2d7e0a3b",
            },
            {
                "timestamp": _ts(86400 * 3),
                "level": "INFO",
                "service": "infra-automation",
                "pod": "terraform-runner-prod",
                "message": "Infrastructure change INC-2024-0105: Updated IAM roles for payment-gateway service account. cert-manager permissions may be affected.",
                "change_id": "CHG-2024-0105-IAM-001",
            },
        ],
        2: [
            {
                "timestamp": _ts(3600),
                "level": "INFO",
                "service": "deployment-pipeline",
                "pod": "jenkins-prod",
                "message": "Deployment wire-processor-v2.8.3 completed successfully to prod. DB timeout config: connect_timeout=120s (was 2s)",
                "change_id": "CHG-2024-0108-WIRE-003",
            },
            {
                "timestamp": _ts(3500),
                "level": "WARN",
                "service": "wire-processor",
                "pod": "wire-processor-prod-01",
                "message": "DB connection slow: waited 18,241ms for connection from pool (threshold: 5,000ms)",
                "trace_id": "1a2b3c4d-5e6f-7a8b-9c0d-1e2f3a4b5c6d",
            },
            {
                "timestamp": _ts(3200),
                "level": "ERROR",
                "service": "wire-processor",
                "pod": "wire-processor-prod-01",
                "message": "DB connection timeout after 120000ms waiting for pool. Pool size: 500/500 used.",
                "stack_trace": "com.zaxxer.hikari.pool.HikariPool$PoolInitializationException: Failed to obtain JDBC connection\n  at HikariPool.getConnection:213\n  at WireProcessor.processTransfer:88",
                "trace_id": "2b3c4d5e-6f7a-8b9c-0d1e-2f3a4b5c6d7e",
            },
            {
                "timestamp": _ts(3100),
                "level": "CRITICAL",
                "service": "db-cluster",
                "pod": "pgbouncer-prod-01",
                "message": "Connection pool exhausted: 500/500 connections in use. New requests queued (queue depth: 1,240). Effective timeout 120s causing stall.",
                "trace_id": "3c4d5e6f-7a8b-9c0d-1e2f-3a4b5c6d7e8f",
            },
            {
                "timestamp": _ts(3000),
                "level": "ERROR",
                "service": "mq-service",
                "pod": "mq-manager-prod-01",
                "message": "Queue WIRE.OUTBOUND.PROD depth: 7,840 messages (78.4%). Consumer group wire-processor-consumers processing at 0.8 msg/sec (normal: 45 msg/sec)",
                "trace_id": "4d5e6f7a-8b9c-0d1e-2f3a-4b5c6d7e8f9a",
            },
            {
                "timestamp": _ts(2800),
                "level": "CRITICAL",
                "service": "mq-service",
                "pod": "mq-manager-prod-01",
                "message": "WIRE.OUTBOUND.PROD at 95.4% capacity (9,540/10,000). Putting to queue will fail at 100%.",
            },
        ],
        3: [
            {
                "timestamp": _ts(5400),
                "level": "INFO",
                "service": "network-ops",
                "pod": "terraform-runner-prod",
                "message": "Network change NET-2024-0108: DNS record update for fedwire-api.prod.internal applied. Propagation may take up to 10 minutes.",
                "change_id": "CHG-2024-0108-DNS-007",
            },
            {
                "timestamp": _ts(5200),
                "level": "WARN",
                "service": "dns-service",
                "pod": "coredns-prod-02",
                "message": "Stale cache entry for fedwire-api.prod.internal: 30% of queries still resolving to 10.8.42.100 (legacy, decommissioned at 09:00)",
                "trace_id": "5e6f7a8b-9c0d-1e2f-3a4b-5c6d7e8f9a0b",
            },
            {
                "timestamp": _ts(5000),
                "level": "ERROR",
                "service": "zelle-processor",
                "pod": "zelle-proc-prod-03",
                "message": "HTTP 403 from 10.8.42.100 (fedwire-api legacy): endpoint decommissioned. Request routing error.",
                "trace_id": "6f7a8b9c-0d1e-2f3a-4b5c-6d7e8f9a0b1c",
            },
            {
                "timestamp": _ts(4800),
                "level": "ERROR",
                "service": "zelle-processor",
                "pod": "zelle-proc-prod-03",
                "message": "Retry logic triggered: 3 retries for TXN-ZELLE-20240108-029847. All retries hitting fedwire-api. Compounding volume.",
                "transaction_id": "TXN-ZELLE-20240108-029847",
            },
            {
                "timestamp": _ts(4600),
                "level": "CRITICAL",
                "service": "api-gateway",
                "pod": "kong-prod-02",
                "message": "Fedwire API rate limit triggered: returning HTTP 429 to all callers. Request volume: 48,200 RPS (10x normal baseline of 4,820 RPS). Retry amplification detected.",
                "trace_id": "7a8b9c0d-1e2f-3a4b-5c6d-7e8f9a0b1c2d",
            },
            {
                "timestamp": _ts(4400),
                "level": "ERROR",
                "service": "rtp-processor",
                "pod": "rtp-proc-prod-01",
                "message": "HTTP 429 received from fedwire-api.prod.internal. Applying exponential backoff. Current retry queue: 12,840 transactions.",
                "trace_id": "8b9c0d1e-2f3a-4b5c-6d7e-8f9a0b1c2d3e",
            },
        ],
    }

    entries = logs_by_scenario.get(scenario_id, [])

    # Filter by severity if specified
    if severity:
        entries = [e for e in entries if e["level"] == severity.upper()]

    # Simple keyword filter for query
    if query:
        entries = [
            e for e in entries
            if query.lower() in e["message"].lower()
            or query.lower() in e.get("service", "").lower()
        ]

    return entries[:limit]


def get_change_requests(days: int = 7) -> list:
    """Returns recent change requests/deployments, including ones correlated with incidents."""
    return [
        {
            "id": "CHG-2024-0108-DNS-007",
            "title": "DNS record migration: fedwire-api.prod.internal to new IP",
            "description": "Network infrastructure upgrade - moved fedwire-api.prod.internal from 10.8.42.100 to 10.14.20.50. Old endpoint decommissioned.",
            "deployed_by": "network-ops-svc-account",
            "deployed_at": _ts(5400),
            "status": "DEPLOYED",
            "environment": "production",
            "risk": "MEDIUM",
            "rollback_plan": "Revert DNS record via Terraform",
            "ticket": "JIRA-NET-4821",
            "correlated_scenario": 3,
        },
        {
            "id": "CHG-2024-0108-WIRE-003",
            "title": "wire-processor v2.8.3: DB connection pool config update",
            "description": "Updated DB connection timeout from 2s to 120s to handle slow queries during month-end reconciliation. Pool size unchanged.",
            "deployed_by": "platform-eng-auto",
            "deployed_at": _ts(3600),
            "status": "DEPLOYED",
            "environment": "production",
            "risk": "LOW",
            "rollback_plan": "Deploy wire-processor v2.8.2",
            "ticket": "JIRA-WIRE-2914",
            "correlated_scenario": 2,
        },
        {
            "id": "CHG-2024-0105-IAM-001",
            "title": "IAM role update: payment-gateway service account permissions",
            "description": "Refactored IAM roles as part of security hardening. payment-gateway service account updated. cert-manager renewal script may require re-permission.",
            "deployed_by": "infra-sec-team",
            "deployed_at": _ts(86400 * 3),
            "status": "DEPLOYED",
            "environment": "production",
            "risk": "MEDIUM",
            "rollback_plan": "Revert IAM policy via Terraform",
            "ticket": "JIRA-SEC-1047",
            "correlated_scenario": 1,
        },
        {
            "id": "CHG-2024-0104-ACH-011",
            "title": "ach-processor v3.1.4: Performance improvements",
            "description": "ACH batch processing optimizations. No config changes.",
            "deployed_by": "payment-squad-auto",
            "deployed_at": _ts(86400 * 4),
            "status": "DEPLOYED",
            "environment": "production",
            "risk": "LOW",
            "rollback_plan": "Deploy ach-processor v3.1.3",
            "ticket": "JIRA-ACH-8821",
            "correlated_scenario": None,
        },
        {
            "id": "CHG-2024-0103-INFRA-005",
            "title": "Kubernetes node pool scaling: payment-prod cluster",
            "description": "Added 4 nodes to payment-prod cluster worker pool for capacity.",
            "deployed_by": "infra-auto",
            "deployed_at": _ts(86400 * 5),
            "status": "DEPLOYED",
            "environment": "production",
            "risk": "LOW",
            "ticket": "JIRA-INFRA-3301",
            "correlated_scenario": None,
        },
    ]


def get_certificate_status(scenario_id: Optional[int] = None) -> dict:
    """Returns TLS certificate status for key services."""
    certs = {
        "payment-gateway.prod.internal": {
            "subject": "CN=payment-gateway.prod.internal",
            "issuer": "InternalCA-G2",
            "valid_from": (datetime.now(timezone.utc) - timedelta(days=365)).isoformat(),
            "valid_to": (datetime.now(timezone.utc) + timedelta(days=90)).isoformat(),
            "status": "VALID",
            "auto_renewal": "ENABLED",
            "last_renewed": (datetime.now(timezone.utc) - timedelta(days=275)).isoformat(),
        },
        "ach-api.prod.internal": {
            "subject": "CN=ach-api.prod.internal",
            "status": "VALID",
            "valid_to": (datetime.now(timezone.utc) + timedelta(days=180)).isoformat(),
            "auto_renewal": "ENABLED",
        },
        "wire-api.prod.internal": {
            "subject": "CN=wire-api.prod.internal",
            "status": "VALID",
            "valid_to": (datetime.now(timezone.utc) + timedelta(days=120)).isoformat(),
            "auto_renewal": "ENABLED",
        },
    }

    if scenario_id == 1:
        # Certificate expired about 2 hours ago, auto-renewal silently failed 2 days ago
        certs["payment-gateway.prod.internal"].update({
            "valid_to": _ts(8040),  # Expired ~2hrs ago
            "status": "EXPIRED",
            "auto_renewal": "FAILED",
            "renewal_error": "PermissionDenied: /etc/ssl/certs/renew.sh (errno 13). Last successful renewal: 275d ago.",
            "days_overdue": 0,
            "hours_overdue": 2,
        })

    return certs


def get_mq_metrics(scenario_id: Optional[int] = None) -> dict:
    """Returns IBM MQ queue metrics."""
    metrics = {
        "WIRE.OUTBOUND.PROD": {
            "queue_depth": 1240,
            "queue_capacity": 10000,
            "queue_depth_pct": 12.4,
            "enqueue_rate": 45.2,
            "dequeue_rate": 44.8,
            "consumer_count": 12,
            "oldest_message_age_sec": 42,
            "status": "OK",
        },
        "ACH.OUTBOUND.PROD": {
            "queue_depth": 820,
            "queue_capacity": 50000,
            "queue_depth_pct": 1.6,
            "enqueue_rate": 41.2,
            "dequeue_rate": 41.0,
            "consumer_count": 24,
            "status": "OK",
        },
    }

    if scenario_id == 2:
        metrics["WIRE.OUTBOUND.PROD"].update({
            "queue_depth": 9540,
            "queue_depth_pct": 95.4,
            "enqueue_rate": 6.1,
            "dequeue_rate": 0.8,  # Consumers stalled due to DB exhaustion
            "consumer_count": 12,
            "oldest_message_age_sec": 43800,  # 12+ hours oldest message
            "status": "CRITICAL",
            "consumer_lag": 8940,
            "consumer_health": "DEGRADED - DB connections exhausted",
        })

    return metrics


def get_database_metrics(scenario_id: Optional[int] = None) -> dict:
    """Returns PostgreSQL / PgBouncer connection pool metrics."""
    metrics = {
        "wire-db-cluster-prod": {
            "connection_pool_used": 142,
            "connection_pool_max": 500,
            "connection_pool_pct": 28.4,
            "avg_query_time_ms": 24,
            "active_queries": 38,
            "idle_connections": 104,
            "waiting_connections": 0,
            "status": "OK",
            "connect_timeout_ms": 2000,  # Default healthy timeout
        },
        "ach-db-cluster-prod": {
            "connection_pool_used": 89,
            "connection_pool_max": 300,
            "connection_pool_pct": 29.7,
            "avg_query_time_ms": 18,
            "status": "OK",
        },
    }

    if scenario_id == 2:
        # The new deployment changed connect_timeout from 2s to 120s.
        # This means when DB is slow, 500 connections all wait 120s instead of failing fast.
        # This causes pool exhaustion and cascading stall.
        metrics["wire-db-cluster-prod"].update({
            "connection_pool_used": 500,
            "connection_pool_pct": 100.0,
            "avg_query_time_ms": 118000,  # Queries taking ~2 minutes
            "waiting_connections": 1240,
            "status": "CRITICAL",
            "connect_timeout_ms": 120000,  # CHANGED: was 2000ms, now 120000ms
            "timeout_change": "2s → 120s (deployed CHG-2024-0108-WIRE-003)",
            "pool_exhaustion_cause": "High connect_timeout prevents fast-fail; connections pile up",
        })

    return metrics


def get_api_metrics(scenario_id: Optional[int] = None) -> dict:
    """Returns external API call stats for the API gateway."""
    metrics = {
        "fedwire-api": {
            "rps": 4820,
            "success_rate": 99.2,
            "http_429_rate": 0.1,
            "http_5xx_rate": 0.7,
            "avg_latency_ms": 48,
            "p99_latency_ms": 120,
            "rate_limit_quota": 5000,
            "rate_limit_used_pct": 96.4,
            "status": "OK",
        },
        "swift-gpi": {
            "rps": 820,
            "success_rate": 99.8,
            "avg_latency_ms": 220,
            "status": "OK",
        },
    }

    if scenario_id == 3:
        metrics["fedwire-api"].update({
            "rps": 48200,  # 10x normal due to retry storm
            "success_rate": 32.1,
            "http_429_rate": 62.0,
            "http_5xx_rate": 5.9,
            "avg_latency_ms": 3400,
            "rate_limit_used_pct": 999.9,  # Way over quota
            "status": "CRITICAL",
            "retry_amplification_factor": 10.2,
            "root_cause_hint": "30% of requests misrouted to legacy endpoint; downstream errors trigger retries",
        })

    return metrics


def get_similar_incidents() -> list:
    """Returns historical incidents from the knowledge base for correlation."""
    return [
        {
            "id": "INC-2023-0914",
            "title": "TLS Certificate Expiry - Internal PKI rotation failure",
            "similarity": 0.94,
            "date": "2023-09-14",
            "root_cause": "cert-manager renewal job had insufficient permissions on cert storage volume after Kubernetes RBAC update",
            "resolution": "Granted cert-manager service account write permission to cert volume; manually renewed cert; fixed auto-renewal",
            "mttr_minutes": 22,
            "payment_types_affected": ["ACH", "RTP"],
        },
        {
            "id": "INC-2023-0612",
            "title": "IBM MQ queue saturation - Wire transfer delays",
            "similarity": 0.91,
            "date": "2023-06-12",
            "root_cause": "Consumer processing rate dropped when DB migration caused slow queries; queue filled up",
            "resolution": "Increased consumer count; optimized DB queries; queue cleared after 45 minutes",
            "mttr_minutes": 45,
            "payment_types_affected": ["Wire"],
        },
        {
            "id": "INC-2023-1122",
            "title": "Fedwire API rate limiting - Retry storm from BGP route change",
            "similarity": 0.89,
            "date": "2023-11-22",
            "root_cause": "BGP route change caused packet loss; retry logic amplified traffic 8x; rate limits triggered",
            "resolution": "Fixed BGP routes; added circuit breaker to Fedwire API client; mttr 18 minutes",
            "mttr_minutes": 18,
            "payment_types_affected": ["Zelle", "RTP", "Wire"],
        },
        {
            "id": "INC-2022-0803",
            "title": "DNS misconfiguration after network migration",
            "similarity": 0.87,
            "date": "2022-08-03",
            "root_cause": "DNS cache not flushed after IP migration; 25% traffic misrouted to old endpoint",
            "resolution": "Flushed CoreDNS cache; reduced TTL; verified all pods using new IP",
            "mttr_minutes": 12,
            "payment_types_affected": ["Zelle", "RTP"],
        },
    ]


def get_monitor_statuses(scenario_id: Optional[int] = None) -> list:
    """Returns Datadog/CloudWatch-style synthetic monitor statuses."""
    monitors = [
        {"name": "ACH Success Rate", "status": "OK", "value": "99.2%", "threshold": ">95%"},
        {"name": "RTP Success Rate", "status": "OK", "value": "99.5%", "threshold": ">95%"},
        {"name": "Zelle Success Rate", "status": "OK", "value": "99.1%", "threshold": ">95%"},
        {"name": "Wire Success Rate", "status": "OK", "value": "98.8%", "threshold": ">95%"},
        {"name": "payment-gateway TLS cert", "status": "OK", "value": "90d to expiry", "threshold": ">7d"},
        {"name": "WIRE.OUTBOUND queue depth", "status": "OK", "value": "12.4%", "threshold": "<85%"},
        {"name": "wire-db connection pool", "status": "OK", "value": "28.4%", "threshold": "<90%"},
        {"name": "Fedwire API 429 rate", "status": "OK", "value": "0.1%", "threshold": "<5%"},
        {"name": "DNS resolution accuracy", "status": "OK", "value": "100%", "threshold": "100%"},
    ]

    if scenario_id == 1:
        monitors[0].update({"status": "CRITICAL", "value": "12.3%"})
        monitors[4].update({"status": "CRITICAL", "value": "EXPIRED (2h ago)"})
    elif scenario_id == 2:
        monitors[3].update({"status": "CRITICAL", "value": "23.7%"})
        monitors[5].update({"status": "CRITICAL", "value": "95.4%"})
        monitors[6].update({"status": "CRITICAL", "value": "100%"})
    elif scenario_id == 3:
        monitors[1].update({"status": "CRITICAL", "value": "28.9%"})
        monitors[2].update({"status": "CRITICAL", "value": "31.4%"})
        monitors[7].update({"status": "CRITICAL", "value": "62.0%"})
        monitors[8].update({"status": "WARNING", "value": "70% (30% misrouted)"})

    return monitors


def get_kpi_summary(scenario_id: Optional[int] = None) -> dict:
    """Returns top-level KPI numbers for the dashboard header cards."""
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
            "revenue_at_risk_usd": 2400000,  # $2.4M/hr
        })
    elif scenario_id == 2:
        base.update({
            "overall_success_rate": 81.2,
            "failed_transactions_1h": 1662,
            "avg_latency_ms": 9840,
            "active_alerts": 4,
            "revenue_at_risk_usd": 890000,  # $890K/hr
        })
    elif scenario_id == 3:
        base.update({
            "overall_success_rate": 68.4,
            "failed_transactions_1h": 14820,
            "avg_latency_ms": 3650,
            "active_alerts": 4,
            "revenue_at_risk_usd": 3100000,  # $3.1M/hr
        })

    return base
