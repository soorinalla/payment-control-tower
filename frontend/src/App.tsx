/**
 * App.tsx - Root component and state orchestrator.
 *
 * Manages:
 * - Active scenario selection
 * - Investigation lifecycle (idle → running → complete)
 * - WebSocket message routing and state accumulation
 * - API polling for metrics, alerts, system health, KPIs
 * - Layout: fixed header, left sidebar, main content, right investigation panel
 */
import React, { useState, useEffect, useCallback, useRef } from 'react'
import { Header } from './components/Header'
import { KPICards } from './components/KPICards'
import { TransactionChart } from './components/TransactionChart'
import { SystemHealthPanel } from './components/SystemHealthPanel'
import { AlertsPanel } from './components/AlertsPanel'
import { ChangeRequestsPanel } from './components/ChangeRequestsPanel'
import { ScenarioSimulator } from './components/ScenarioSimulator'
import { InvestigationPanel } from './components/InvestigationPanel'
import { FiveWhyAnalysis } from './components/FiveWhyAnalysis'
import { RemediationPanel } from './components/RemediationPanel'
import { useWebSocket } from './hooks/useWebSocket'
import { useMetrics } from './hooks/useMetrics'
import {
  Alert, ChangeRequest, FiveWhyStepMessage, InvestigationStatus,
  KPISummary, RemediationStepMessage, Scenario, SystemHealth,
  WebSocketMessage
} from './types'

export default function App() {
  // ─── Scenario & investigation state ───────────────────────────────────────
  const [activeScenario, setActiveScenario] = useState<number | null>(null)
  const [investigationStatus, setInvestigationStatus] = useState<InvestigationStatus>('idle')
  const [investigationMessages, setInvestigationMessages] = useState<WebSocketMessage[]>([])
  const [fiveWhySteps, setFiveWhySteps] = useState<FiveWhyStepMessage[]>([])
  const [remediationSteps, setRemediationSteps] = useState<RemediationStepMessage[]>([])
  const [rootCause, setRootCause] = useState<string>('')
  const [confidence, setConfidence] = useState<number>(0)

  // ─── API data ─────────────────────────────────────────────────────────────
  const [scenarios, setScenarios] = useState<Scenario[]>([])
  const [alerts, setAlerts] = useState<Alert[]>([])
  const [systemHealth, setSystemHealth] = useState<SystemHealth | null>(null)
  const [changes, setChanges] = useState<ChangeRequest[]>([])
  const [kpis, setKpis] = useState<KPISummary | null>(null)

  // Track activeScenario in a ref so WebSocket callbacks can read the latest value
  // without needing to be recreated on every scenario change
  const activeScenarioRef = useRef(activeScenario)
  useEffect(() => { activeScenarioRef.current = activeScenario }, [activeScenario])

  // ─── Metrics (polled every 5s) ────────────────────────────────────────────
  const { metrics } = useMetrics(activeScenario)

  // ─── WebSocket message handler ────────────────────────────────────────────
  const handleWsMessage = useCallback((msg: WebSocketMessage) => {
    // All messages go into the investigation feed
    setInvestigationMessages(prev => [...prev, msg])

    // Route specific message types to dedicated state slices
    if (msg.type === 'five_why_step') {
      setFiveWhySteps(prev => [...prev, msg as FiveWhyStepMessage])
    } else if (msg.type === 'remediation_step') {
      setRemediationSteps(prev => [...prev, msg as RemediationStepMessage])
    } else if (msg.type === 'investigation_complete') {
      const completeMsg = msg as any
      setRootCause(completeMsg.root_cause || '')
      setConfidence(completeMsg.confidence || 0)
      setInvestigationStatus('complete')
    } else if (msg.type === 'error') {
      setInvestigationStatus('error')
    }
  }, [])

  const { connect, disconnect } = useWebSocket({
    onMessage: handleWsMessage,
    onConnect: () => setInvestigationStatus('running'),
    onDisconnect: () => {
      // Only mark complete if not already in error state
      setInvestigationStatus(prev => prev === 'running' ? 'complete' : prev)
    },
  })

  // ─── Fetch static/semi-static data ───────────────────────────────────────
  useEffect(() => {
    fetch('/api/incidents/scenarios')
      .then(r => r.json())
      .then(d => setScenarios(d.scenarios || []))
      .catch(console.error)

    fetch('/api/change-requests')
      .then(r => r.json())
      .then(d => setChanges(d.changes || []))
      .catch(console.error)
  }, [])

  // Re-fetch scenario-dependent data when active scenario changes
  useEffect(() => {
    const qp = activeScenario ? `?scenario_id=${activeScenario}` : ''

    fetch(`/api/alerts/active${qp}`)
      .then(r => r.json())
      .then(d => setAlerts(d.alerts || []))
      .catch(console.error)

    fetch(`/api/system-health${qp}`)
      .then(r => r.json())
      .then(d => setSystemHealth(d.health || null))
      .catch(console.error)

    fetch(`/api/kpis${qp}`)
      .then(r => r.json())
      .then(d => setKpis(d))
      .catch(console.error)
  }, [activeScenario])

  // ─── Handlers ─────────────────────────────────────────────────────────────
  const handleSimulate = useCallback((scenarioId: number) => {
    // Reset investigation state before starting new scenario
    setActiveScenario(scenarioId)
    setInvestigationMessages([])
    setFiveWhySteps([])
    setRemediationSteps([])
    setRootCause('')
    setConfidence(0)
    setInvestigationStatus('idle')

    // Small delay to let state reset propagate before connecting WebSocket
    setTimeout(() => {
      connect(scenarioId)
    }, 200)
  }, [connect])

  const handleReset = useCallback(() => {
    disconnect()
    setActiveScenario(null)
    setInvestigationMessages([])
    setFiveWhySteps([])
    setRemediationSteps([])
    setRootCause('')
    setConfidence(0)
    setInvestigationStatus('idle')
  }, [disconnect])

  // ─── Derived values ────────────────────────────────────────────────────────
  const showRightPanel = fiveWhySteps.length > 0 || remediationSteps.length > 0
  const hasActiveInvestigation = investigationStatus !== 'idle'

  return (
    <div className="min-h-screen" style={{ backgroundColor: '#060d1a' }}>
      {/* Fixed 64px header */}
      <Header activeScenario={activeScenario} alertCount={alerts.length} />

      {/* Main layout below header */}
      <div className="pt-16 flex h-screen overflow-hidden">

        {/* ── Left Sidebar (280px) ─────────────────────────────────────────── */}
        <aside className="w-72 flex-shrink-0 border-r border-card-border overflow-y-auto p-4 space-y-5">
          {/* System Health */}
          <section>
            <h2 className="text-xs font-bold text-text-muted uppercase tracking-widest mb-3">
              System Health
            </h2>
            <SystemHealthPanel health={systemHealth} />
          </section>

          {/* Active Alerts */}
          <section>
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-xs font-bold text-text-muted uppercase tracking-widest">
                Active Alerts
              </h2>
              {alerts.length > 0 && (
                <span className="text-xs font-bold text-red-400 bg-red-500/10 px-2 py-0.5 rounded-full">
                  {alerts.length}
                </span>
              )}
            </div>
            <AlertsPanel alerts={alerts} />
          </section>

          {/* Change Requests */}
          <section>
            <h2 className="text-xs font-bold text-text-muted uppercase tracking-widest mb-3">
              Recent Changes
            </h2>
            <ChangeRequestsPanel changes={changes} activeScenario={activeScenario} />
          </section>
        </aside>

        {/* ── Main Content ─────────────────────────────────────────────────── */}
        <main className="flex-1 overflow-y-auto p-5">
          {/* KPI Cards row */}
          <KPICards kpis={kpis} activeScenario={activeScenario} />

          {/* Transaction Charts */}
          <TransactionChart metrics={metrics} activeScenario={activeScenario} />

          {/* Scenario Simulator */}
          <div className="mb-5">
            <ScenarioSimulator
              scenarios={scenarios}
              activeScenario={activeScenario}
              investigationStatus={investigationStatus}
              onSimulate={handleSimulate}
              onReset={handleReset}
            />
          </div>

          {/* Investigation Feed (shown when investigation is active) */}
          {hasActiveInvestigation && (
            <div className="mb-5">
              <InvestigationPanel
                messages={investigationMessages}
                investigationStatus={investigationStatus}
              />
            </div>
          )}
        </main>

        {/* ── Right Panel (appears when 5-Why / Remediation data arrives) ─── */}
        {showRightPanel && (
          <aside className="w-[420px] flex-shrink-0 border-l border-card-border overflow-y-auto p-4 space-y-5">
            {/* 5-Why Analysis */}
            {fiveWhySteps.length > 0 && (
              <FiveWhyAnalysis
                steps={fiveWhySteps}
                rootCause={rootCause}
                confidence={confidence || 0.95}
              />
            )}

            {/* Remediation Plan */}
            {remediationSteps.length > 0 && (
              <RemediationPanel steps={remediationSteps} />
            )}
          </aside>
        )}
      </div>
    </div>
  )
}
