/**
 * ScenarioSimulator - The primary user interaction panel.
 * Displays 3 incident scenario cards that users can trigger.
 * When a scenario is active, that card is highlighted with animated border.
 */
import React from 'react'
import { ShieldAlert, Layers, RefreshCw, Play, Square, Loader2 } from 'lucide-react'
import { Scenario } from '../types'
import clsx from 'clsx'

interface ScenarioSimulatorProps {
  scenarios: Scenario[]
  activeScenario: number | null
  investigationStatus: 'idle' | 'running' | 'complete' | 'error'
  onSimulate: (scenarioId: number) => void
  onReset: () => void
}

const SCENARIO_ICONS = {
  'shield-alert': ShieldAlert,
  'layers': Layers,
  'refresh-cw': RefreshCw,
}

const SCENARIO_COLORS = [
  // Scenario 1: Certificate issue → amber/yellow
  { border: 'border-amber-500/30', bg: 'bg-amber-500/5', accent: 'text-amber-400', activeBorder: 'border-amber-400', badge: 'bg-amber-500/20 text-amber-300' },
  // Scenario 2: Queue saturation → blue
  { border: 'border-blue-500/30', bg: 'bg-blue-500/5', accent: 'text-blue-400', activeBorder: 'border-blue-400', badge: 'bg-blue-500/20 text-blue-300' },
  // Scenario 3: Rate limiting → violet
  { border: 'border-violet-500/30', bg: 'bg-violet-500/5', accent: 'text-violet-400', activeBorder: 'border-violet-400', badge: 'bg-violet-500/20 text-violet-300' },
]

export function ScenarioSimulator({
  scenarios,
  activeScenario,
  investigationStatus,
  onSimulate,
  onReset,
}: ScenarioSimulatorProps) {
  const isRunning = investigationStatus === 'running'

  return (
    <div className="bg-navy-900 border border-card-border rounded-xl p-5">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h2 className="text-sm font-bold text-text-primary">Incident Simulator</h2>
          <p className="text-xs text-text-secondary mt-0.5">Trigger an incident scenario to start AI investigation</p>
        </div>
        {activeScenario && (
          <button
            onClick={onReset}
            disabled={isRunning}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium text-text-secondary hover:text-text-primary border border-card-border hover:border-card-border-light transition-all disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <Square className="w-3 h-3" />
            Reset
          </button>
        )}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {scenarios.map((scenario, idx) => {
          const colors = SCENARIO_COLORS[idx] || SCENARIO_COLORS[0]
          const isActive = activeScenario === scenario.id
          const isDisabled = (activeScenario !== null && !isActive) || isRunning
          const Icon = SCENARIO_ICONS[scenario.icon as keyof typeof SCENARIO_ICONS] || ShieldAlert

          return (
            <div
              key={scenario.id}
              className={clsx(
                'relative border rounded-xl p-4 transition-all duration-300',
                isActive
                  ? clsx(colors.activeBorder, colors.bg, 'shadow-lg', 'warning-pulse')
                  : clsx(colors.border, 'bg-navy-900/50 hover:bg-navy-800/30'),
                isDisabled && !isActive && 'opacity-50',
              )}
            >
              {/* Active scenario pulsing indicator */}
              {isActive && (
                <span className="absolute top-3 right-3 flex h-2.5 w-2.5">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75" />
                  <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-red-400" />
                </span>
              )}

              {/* Scenario icon + severity badge */}
              <div className="flex items-start justify-between mb-3">
                <div className={clsx('w-9 h-9 rounded-lg flex items-center justify-center', colors.bg, 'border', colors.border)}>
                  <Icon className={clsx('w-5 h-5', colors.accent)} />
                </div>
                <span className={clsx('text-xs font-bold px-2 py-0.5 rounded', colors.badge)}>
                  {scenario.severity}
                </span>
              </div>

              {/* Scenario name and description */}
              <h3 className="text-sm font-semibold text-text-primary mb-1">{scenario.name}</h3>
              <p className="text-xs text-text-secondary leading-relaxed mb-3 line-clamp-3">
                {scenario.description}
              </p>

              {/* Affected systems */}
              <div className="flex flex-wrap gap-1 mb-4">
                {scenario.payment_types_affected.map(pt => (
                  <span
                    key={pt}
                    className={clsx('text-xs px-1.5 py-0.5 rounded font-mono font-medium', colors.badge)}
                  >
                    {pt}
                  </span>
                ))}
              </div>

              {/* Simulate button */}
              <button
                onClick={() => !isDisabled && !isActive && onSimulate(scenario.id)}
                disabled={isDisabled || isActive}
                className={clsx(
                  'w-full flex items-center justify-center gap-2 py-2 px-4 rounded-lg text-xs font-bold',
                  'transition-all duration-200',
                  isActive
                    ? 'bg-red-500/20 text-red-300 border border-red-500/30 cursor-default'
                    : isDisabled
                    ? 'bg-navy-700 text-text-muted cursor-not-allowed border border-card-border'
                    : clsx('border', colors.border, colors.accent, colors.bg, 'hover:opacity-80 cursor-pointer'),
                )}
              >
                {isActive && isRunning ? (
                  <>
                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                    Investigating...
                  </>
                ) : isActive ? (
                  <>
                    <span className="w-2 h-2 rounded-full bg-red-400 animate-pulse" />
                    Active
                  </>
                ) : (
                  <>
                    <Play className="w-3.5 h-3.5" />
                    SIMULATE
                  </>
                )}
              </button>
            </div>
          )
        })}
      </div>
    </div>
  )
}
