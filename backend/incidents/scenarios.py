"""
Incident scenario definitions for the Payment Control Tower.
Each scenario represents a realistic production incident with
a 5-Why root cause chain and remediation runbook.
"""

INCIDENT_SCENARIOS = [
    {
        "id": 1,
        "name": "TLS Certificate Expiry",
        "description": "ACH payment gateway rejecting all connections with SSL handshake failures. "
                       "Auto-renewal silently failed 2 days ago after infrastructure IAM change.",
        "severity": "P1",
        "affected_systems": ["payment-gateway", "cert-manager", "ach-processor"],
        "payment_types_affected": ["ACH"],
        "icon": "shield-alert",
        "trigger_description": (
            "ACH transaction success rate has dropped to 12.3%. "
            "SSL handshake failures detected on payment-gateway. "
            "Investigate root cause and provide remediation steps."
        ),
        "expected_root_cause": (
            "Permission error on cert-manager's renewal script (/etc/ssl/certs/renew.sh) "
            "caused auto-renewal to silently fail 2 days ago. This was triggered by an IAM "
            "role update (CHG-2024-0105-IAM-001) that inadvertently removed the write "
            "permission for the cert-manager service account. The certificate expired "
            "2 hours ago, causing all TLS connections to fail."
        ),
        "remediation_steps": [
            {
                "step": 1,
                "action": "Immediate: Manually renew TLS certificate for payment-gateway",
                "command": "kubectl exec -n cert-manager $(kubectl get pods -n cert-manager -o jsonpath='{.items[0].metadata.name}') -- certbot renew --cert-name payment-gateway.prod.internal --force-renewal",
                "risk": "low",
                "estimated_minutes": 2,
            },
            {
                "step": 2,
                "action": "Fix IAM permissions: Restore write access to renewal script",
                "command": "terraform apply -target=aws_iam_role_policy.cert_manager_renew_policy -var='allow_script_write=true'",
                "risk": "medium",
                "estimated_minutes": 5,
                "requires_approval": True,
            },
            {
                "step": 3,
                "action": "Restart payment-gateway pods to load renewed certificate",
                "command": "kubectl rollout restart deployment/payment-gateway -n payments",
                "risk": "low",
                "estimated_minutes": 3,
            },
            {
                "step": 4,
                "action": "Verify ACH transactions resuming - check success rate > 99%",
                "command": "kubectl exec -n monitoring $(kubectl get pods -n monitoring -l app=prometheus -o jsonpath='{.items[0].metadata.name}') -- promtool query instant 'rate(ach_transactions_success_total[5m]) / rate(ach_transactions_total[5m])'",
                "risk": "low",
                "estimated_minutes": 2,
            },
            {
                "step": 5,
                "action": "Add cert-manager renewal monitoring alert for 30-day expiry warning",
                "command": "kubectl apply -f cert-manager-expiry-alert-30d.yaml",
                "risk": "low",
                "estimated_minutes": 1,
            },
        ],
    },
    {
        "id": 2,
        "name": "Message Queue Saturation",
        "description": "Wire transfers stuck in PENDING with 45-second latency. IBM MQ at 95% capacity. "
                       "Consumers stalled due to DB connection pool exhaustion from misconfigured timeout.",
        "severity": "P1",
        "affected_systems": ["mq-service", "wire-processor", "db-cluster"],
        "payment_types_affected": ["Wire"],
        "icon": "layers",
        "trigger_description": (
            "Wire transfer latency has spiked to 45,000ms (SLA: 3,000ms). "
            "2,178 wire transfers are in PENDING state. IBM MQ queue at 95% capacity. "
            "Investigate root cause and provide remediation steps."
        ),
        "expected_root_cause": (
            "A deployment (CHG-2024-0108-WIRE-003) changed the DB connection timeout from 2s to 120s "
            "in wire-processor. This caused all 500 DB connections to hold open for 120s during a "
            "period of slow DB queries, exhausting the connection pool. With no available DB connections, "
            "wire-processor consumers stalled, causing IBM MQ queue (WIRE.OUTBOUND.PROD) to back up "
            "to 95.4% capacity."
        ),
        "remediation_steps": [
            {
                "step": 1,
                "action": "Rollback wire-processor to v2.8.2 (previous stable version with 2s timeout)",
                "command": "kubectl set image deployment/wire-processor wire-processor=payments-registry.internal/wire-processor:v2.8.2 -n payments",
                "risk": "low",
                "estimated_minutes": 3,
            },
            {
                "step": 2,
                "action": "Kill long-running DB connections to free connection pool",
                "command": "psql -h wire-db-cluster-prod -U admin -c \"SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE wait_event_type = 'Lock' AND query_start < NOW() - INTERVAL '30 seconds';\"",
                "risk": "medium",
                "estimated_minutes": 1,
                "requires_approval": True,
            },
            {
                "step": 3,
                "action": "Scale wire-processor consumers to clear queue backlog faster",
                "command": "kubectl scale deployment/wire-processor --replicas=24 -n payments",
                "risk": "low",
                "estimated_minutes": 2,
            },
            {
                "step": 4,
                "action": "Monitor queue depth until below 20% (estimated 18 minutes)",
                "command": "watch -n 5 'mqsc -x -m QMGR.PROD \"DISPLAY QSTATUS(WIRE.OUTBOUND.PROD) CURDEPTH\"'",
                "risk": "low",
                "estimated_minutes": 18,
            },
            {
                "step": 5,
                "action": "Update deployment pipeline to gate on DB timeout config review",
                "command": "# Add to .github/workflows/deploy.yml:\n# - name: Validate DB timeout config\n#   run: scripts/validate-db-timeout.sh --max-connect-timeout 5000",
                "risk": "low",
                "estimated_minutes": 30,
            },
        ],
    },
    {
        "id": 3,
        "name": "API Rate Limiting Cascade",
        "description": "Zelle and RTP payments failing with HTTP 429 from Fedwire API. Retry storm "
                       "amplifying traffic 10x. Root cause: DNS misconfiguration routing 30% of "
                       "requests to decommissioned legacy endpoint.",
        "severity": "P1",
        "affected_systems": ["api-gateway", "dns-service", "zelle-processor", "rtp-processor"],
        "payment_types_affected": ["Zelle", "RTP"],
        "icon": "refresh-cw",
        "trigger_description": (
            "Zelle success rate: 31.4%, RTP success rate: 28.9%. "
            "HTTP 429 rate limit errors from Fedwire API at 62%. "
            "Request volume to Fedwire API is 10x normal baseline. "
            "Investigate root cause and provide remediation steps."
        ),
        "expected_root_cause": (
            "DNS change (CHG-2024-0108-DNS-007) updated fedwire-api.prod.internal to a new IP, "
            "but DNS cache was not flushed. 30% of pods still resolving to the decommissioned legacy "
            "endpoint (10.8.42.100) which returns HTTP 403. This triggered retry logic, amplifying "
            "Fedwire API traffic 10x. The massive retry storm exceeded Fedwire's rate limits, "
            "causing HTTP 429 responses for ALL Zelle and RTP transactions."
        ),
        "remediation_steps": [
            {
                "step": 1,
                "action": "Flush CoreDNS cache to force re-resolution to new IP",
                "command": "kubectl rollout restart deployment/coredns -n kube-system",
                "risk": "low",
                "estimated_minutes": 2,
            },
            {
                "step": 2,
                "action": "Verify all pods resolving fedwire-api.prod.internal to correct IP (10.14.20.50)",
                "command": "kubectl run dns-check --image=busybox --restart=Never --rm -it -- nslookup fedwire-api.prod.internal",
                "risk": "low",
                "estimated_minutes": 1,
            },
            {
                "step": 3,
                "action": "Temporarily reduce retry attempts to stop amplification (circuit breaker)",
                "command": "kubectl patch configmap zelle-processor-config -n payments --patch '{\"data\": {\"FEDWIRE_MAX_RETRIES\": \"1\", \"FEDWIRE_RETRY_BACKOFF_MS\": \"5000\"}}'",
                "risk": "medium",
                "estimated_minutes": 2,
                "requires_approval": True,
            },
            {
                "step": 4,
                "action": "Contact Fedwire partner to reset rate limit counters",
                "command": "# Call Fedwire NOC: +1-888-FEDWIRE (option 2: API support)\n# Request emergency rate limit reset for client-id: payment-tower-prod-001",
                "risk": "low",
                "estimated_minutes": 10,
            },
            {
                "step": 5,
                "action": "Add post-deployment DNS flush to all network change runbooks",
                "command": "# Update CHG runbook template:\n# After DNS record changes, always run:\n# kubectl rollout restart deployment/coredns -n kube-system\n# Verify: kubectl exec -it test-pod -- nslookup <hostname>",
                "risk": "low",
                "estimated_minutes": 5,
            },
        ],
    },
]


def get_scenario_by_id(scenario_id: int):
    """Returns a scenario dict by its integer ID, or None if not found."""
    for scenario in INCIDENT_SCENARIOS:
        if scenario["id"] == scenario_id:
            return scenario
    return None
