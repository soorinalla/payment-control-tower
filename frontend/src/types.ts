// Core domain types for the Payment Control Tower frontend.
// These mirror the data shapes returned by the FastAPI backend.

export interface PaymentTypeMetrics {
  volume: number
  success_rate: number
  avg_latency_ms: number
  error_rate: number
  tps: number
  p99_latency_ms: number
  queue_depth_pct?: number
  error_breakdown?: Record<string, number>
}

export interface PaymentMetrics {
  timestamp: string
  scenario_id: number | null
  payment_types: {
    ACH: PaymentTypeMetrics
    RTP: PaymentTypeMetrics
    Zelle: PaymentTypeMetrics
    Wire: PaymentTypeMetrics
  }
  total_tps: number
}

export interface HistoricalDataPoint {
  timestamp: string
  hour: string
  ACH: { volume: number; success_rate: number; avg_latency_ms: number }
  RTP: { volume: number; success_rate: number; avg_latency_ms: number }
  Zelle: { volume: number; success_rate: number; avg_latency_ms: number }
  Wire: { volume: number; success_rate: number; avg_latency_ms: number }
}

export interface ServiceHealth {
  status: 'OK' | 'WARNING' | 'CRITICAL'
  last_check: string
  latency_ms: number
  uptime_pct: number
  version: string
  instances: number
  key_metric: string
}

export type SystemHealth = Record<string, ServiceHealth>

export interface Alert {
  id: string
  severity: 'P1' | 'P2' | 'P3'
  title: string
  message: string
  service: string
  source: string
  timestamp: string
  [key: string]: unknown
}

export interface ChangeRequest {
  id: string
  title: string
  description: string
  deployed_by: string
  deployed_at: string
  status: string
  environment: string
  risk: 'LOW' | 'MEDIUM' | 'HIGH'
  ticket?: string
  correlated_scenario?: number | null
}

export interface Scenario {
  id: number
  name: string
  description: string
  severity: string
  affected_systems: string[]
  payment_types_affected: string[]
  icon: string
}

export interface KPISummary {
  total_tps: number
  overall_success_rate: number
  failed_transactions_1h: number
  avg_latency_ms: number
  active_alerts: number
  revenue_at_risk_usd: number
  sla_compliance_pct: number
}

// WebSocket message types for the investigation stream

export interface PhaseStartMessage {
  type: 'phase_start'
  phase: 'data_collection' | 'five_why' | 'remediation'
  message: string
  scenario?: string
  severity?: string
}

export interface AgentStartMessage {
  type: 'agent_start'
  agent: string
  message: string
}

export interface AgentThinkingMessage {
  type: 'agent_thinking'
  agent: string
  content: string
  timestamp: string
}

export interface ToolCallMessage {
  type: 'tool_call'
  tool: string
  params: Record<string, unknown>
  agent: string
  timestamp: string
}

export interface ToolResultMessage {
  type: 'tool_result'
  tool: string
  data: unknown
  agent: string
  timestamp: string
}

export interface FindingMessage {
  type: 'finding'
  agent: string
  severity: 'critical' | 'warning' | 'info'
  content: string
  data: unknown
  timestamp: string
}

export interface FiveWhyStepMessage {
  type: 'five_why_step'
  step: number
  question: string
  answer: string
  evidence: string[]
  is_root_cause: boolean
  timestamp: string
}

export interface RemediationStepMessage {
  type: 'remediation_step'
  step: number
  action: string
  command: string
  risk: 'low' | 'medium' | 'high'
  estimated_minutes: number
  requires_approval: boolean
  status: 'pending' | 'executing' | 'complete' | 'failed'
  timestamp: string
}

export interface InvestigationCompleteMessage {
  type: 'investigation_complete'
  root_cause: string
  confidence: number
  mttr_estimate: string
  timestamp: string
}

export interface ErrorMessage {
  type: 'error'
  error_type?: string
  message: string
}

export type WebSocketMessage =
  | PhaseStartMessage
  | AgentStartMessage
  | AgentThinkingMessage
  | ToolCallMessage
  | ToolResultMessage
  | FindingMessage
  | FiveWhyStepMessage
  | RemediationStepMessage
  | InvestigationCompleteMessage
  | ErrorMessage

// Investigation state types for UI rendering

export interface InvestigationStep {
  id: string
  type: string
  agent?: string
  content: string
  severity?: string
  data?: unknown
  timestamp: string
}

export type InvestigationStatus = 'idle' | 'running' | 'complete' | 'error'
