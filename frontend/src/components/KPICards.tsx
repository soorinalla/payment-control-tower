/**
 * KPICards - Row of 6 top-level KPI metric cards.
 * Cards animate and show warning styling when values are anomalous.
 */
import React, { useEffect, useState } from 'react'
import { Activity, CheckCircle, XCircle, Clock, Bell, DollarSign } from 'lucide-react'
import { KPISummary } from '../types'
import clsx from 'clsx'

interface KPICardsProps {
  kpis: KPISummary | null
  activeScenario: number | null
}

interface KPICardDef {
  key: keyof KPISummary
  label: string
  icon: React.ComponentType<{ className?: string }>
  format: (v: number) => string
  isAnomaly: (v: number, scenario: number | null) => boolean
  trend?: 'up-good' | 'down-good' // Whether higher or lower is better
}

const CARD_DEFS: KPICardDef[] = [
  {
    key: 'total_tps',
    label: 'Transactions/sec',
    icon: Activity,
    format: (v) => v.toFixed(1),
    isAnomaly: (v, s) => s !== null && v < 50,
    trend: 'up-good',
  },
  {
    key: 'overall_success_rate',
    label: 'Success Rate',
    icon: CheckCircle,
    format: (v) => `${v.toFixed(1)}%`,
    isAnomaly: (v) => v < 90,
    trend: 'up-good',
  },
  {
    key: 'failed_transactions_1h',
    label: 'Failed (1h)',
    icon: XCircle,
    format: (v) => v.toLocaleString(),
    isAnomaly: (v) => v > 500,
    trend: 'down-good',
  },
  {
    key: 'avg_latency_ms',
    label: 'Avg Latency',
    icon: Clock,
    format: (v) => v >= 1000 ? `${(v / 1000).toFixed(1)}s` : `${v}ms`,
    isAnomaly: (v) => v > 2000,
    trend: 'down-good',
  },
  {
    key: 'active_alerts',
    label: 'Active Alerts',
    icon: Bell,
    format: (v) => v.toString(),
    isAnomaly: (v) => v > 0,
    trend: 'down-good',
  },
  {
    key: 'revenue_at_risk_usd',
    label: 'Revenue at Risk',
    icon: DollarSign,
    format: (v) => v === 0 ? '$0' : `$${(v / 1000000).toFixed(1)}M/hr`,
    isAnomaly: (v) => v > 0,
    trend: 'down-good',
  },
]

// Animated numeric counter that smoothly transitions to the new value
function AnimatedValue({ value, format }: { value: number; format: (v: number) => string }) {
  const [displayed, setDisplayed] = useState(value)

  useEffect(() => {
    // Simple linear interpolation over 600ms
    const start = displayed
    const end = value
    const startTime = performance.now()
    const duration = 600

    const step = (now: number) => {
      const elapsed = now - startTime
      const progress = Math.min(elapsed / duration, 1)
      // Ease out cubic
      const eased = 1 - Math.pow(1 - progress, 3)
      setDisplayed(start + (end - start) * eased)
      if (progress < 1) requestAnimationFrame(step)
    }
    requestAnimationFrame(step)
  }, [value]) // eslint-disable-line react-hooks/exhaustive-deps

  return <>{format(displayed)}</>
}

export function KPICards({ kpis, activeScenario }: KPICardsProps) {
  if (!kpis) {
    // Skeleton loading state
    return (
      <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-4 mb-6">
        {CARD_DEFS.map((def) => (
          <div key={def.key} className="bg-navy-900 border border-card-border rounded-xl p-4 animate-pulse">
            <div className="h-4 bg-navy-700 rounded w-3/4 mb-3" />
            <div className="h-8 bg-navy-700 rounded w-1/2" />
          </div>
        ))}
      </div>
    )
  }

  return (
    <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-4 mb-6">
      {CARD_DEFS.map((def) => {
        const value = kpis[def.key] as number
        const anomaly = def.isAnomaly(value, activeScenario)
        const Icon = def.icon

        return (
          <div
            key={def.key}
            className={clsx(
              'relative bg-navy-900 border rounded-xl p-4 transition-all duration-300',
              anomaly ? 'border-red-500/50 critical-pulse' : 'border-card-border',
            )}
          >
            {/* Anomaly indicator dot */}
            {anomaly && (
              <span className="absolute top-3 right-3 w-2 h-2 rounded-full bg-red-400 animate-ping" />
            )}

            <div className="flex items-center gap-2 mb-2">
              <Icon className={clsx('w-4 h-4', anomaly ? 'text-red-400' : 'text-blue-400')} />
              <span className="text-xs text-text-secondary font-medium truncate">{def.label}</span>
            </div>

            <div className={clsx(
              'text-2xl font-bold tracking-tight',
              anomaly ? 'text-red-300' : 'text-text-primary',
            )}>
              <AnimatedValue value={value} format={def.format} />
            </div>

            {/* Trend indicator */}
            {activeScenario && (
              <div className={clsx(
                'text-xs mt-1 font-medium',
                anomaly ? 'text-red-400' : 'text-emerald-400',
              )}>
                {anomaly ? '▼ Degraded' : '● Normal'}
              </div>
            )}
          </div>
        )
      })}
    </div>
  )
}
