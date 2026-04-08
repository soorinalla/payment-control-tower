/**
 * AlertsPanel - List of active monitoring alerts.
 * P1 alerts are highlighted with red styling.
 * New alerts animate in with a slide-up effect.
 */
import React from 'react'
import { AlertTriangle, AlertOctagon, Info } from 'lucide-react'
import { Alert } from '../types'
import clsx from 'clsx'
import { formatDistanceToNow } from 'date-fns'

interface AlertsPanelProps {
  alerts: Alert[]
}

const SEVERITY_STYLES = {
  P1: {
    bg: 'bg-red-500/10',
    border: 'border-red-500/30',
    text: 'text-red-400',
    badge: 'bg-red-500/20 text-red-300',
    icon: AlertOctagon,
  },
  P2: {
    bg: 'bg-amber-500/10',
    border: 'border-amber-500/30',
    text: 'text-amber-400',
    badge: 'bg-amber-500/20 text-amber-300',
    icon: AlertTriangle,
  },
  P3: {
    bg: 'bg-blue-500/10',
    border: 'border-blue-500/30',
    text: 'text-blue-400',
    badge: 'bg-blue-500/20 text-blue-300',
    icon: Info,
  },
}

function formatTime(iso: string): string {
  try {
    return formatDistanceToNow(new Date(iso), { addSuffix: true })
  } catch {
    return 'recently'
  }
}

export function AlertsPanel({ alerts }: AlertsPanelProps) {
  if (alerts.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-8 text-center">
        <div className="w-10 h-10 rounded-full bg-emerald-500/10 flex items-center justify-center mb-3">
          <span className="text-emerald-400 text-xl">✓</span>
        </div>
        <p className="text-sm text-emerald-400 font-medium">No Active Alerts</p>
        <p className="text-xs text-text-muted mt-1">All systems operating normally</p>
      </div>
    )
  }

  return (
    <div className="space-y-2">
      {alerts.map((alert, idx) => {
        const style = SEVERITY_STYLES[alert.severity] || SEVERITY_STYLES.P3
        const Icon = style.icon

        return (
          <div
            key={alert.id}
            className={clsx(
              'border rounded-lg p-3 slide-up-fade',
              style.bg,
              style.border,
            )}
            style={{ animationDelay: `${idx * 80}ms` }}
          >
            <div className="flex items-start gap-2">
              <Icon className={clsx('w-4 h-4 mt-0.5 flex-shrink-0', style.text)} />
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2 mb-1">
                  <span className={clsx('text-xs font-bold px-1.5 py-0.5 rounded', style.badge)}>
                    {alert.severity}
                  </span>
                  <span className="text-xs text-text-muted truncate">{alert.service}</span>
                </div>
                <p className="text-xs text-text-primary font-medium leading-tight line-clamp-2">
                  {alert.title}
                </p>
                <div className="flex items-center justify-between mt-1.5">
                  <span className="text-xs text-text-muted">{alert.source}</span>
                  <span className="text-xs text-text-muted">{formatTime(alert.timestamp)}</span>
                </div>
              </div>
            </div>
          </div>
        )
      })}
    </div>
  )
}
