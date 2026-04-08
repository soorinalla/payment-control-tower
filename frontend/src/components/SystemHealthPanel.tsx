/**
 * SystemHealthPanel - Grid of service health status cards.
 * CRITICAL services pulse with a red glow animation.
 */
import React from 'react'
import { Server, Database, Shield, Globe, Layers, Wifi } from 'lucide-react'
import { SystemHealth } from '../types'
import clsx from 'clsx'
import { formatDistanceToNow } from 'date-fns'

interface SystemHealthPanelProps {
  health: SystemHealth | null
}

// Map service names to icons
const SERVICE_ICONS: Record<string, React.ComponentType<{ className?: string }>> = {
  'payment-gateway': Globe,
  'mq-service': Layers,
  'cert-manager': Shield,
  'api-gateway': Server,
  'db-cluster': Database,
  'dns-service': Wifi,
}

const STATUS_STYLES = {
  OK: {
    text: 'text-emerald-400',
    bg: 'bg-emerald-500/10',
    border: 'border-emerald-500/20',
    dot: 'bg-emerald-400',
    pulse: false,
  },
  WARNING: {
    text: 'text-amber-400',
    bg: 'bg-amber-500/10',
    border: 'border-amber-500/30',
    dot: 'bg-amber-400',
    pulse: false,
  },
  CRITICAL: {
    text: 'text-red-400',
    bg: 'bg-red-500/10',
    border: 'border-red-500/40',
    dot: 'bg-red-400',
    pulse: true,
  },
}

function formatTime(iso: string): string {
  try {
    return formatDistanceToNow(new Date(iso), { addSuffix: true })
  } catch {
    return 'recently'
  }
}

export function SystemHealthPanel({ health }: SystemHealthPanelProps) {
  if (!health) {
    return (
      <div className="space-y-2">
        {[...Array(6)].map((_, i) => (
          <div key={i} className="bg-navy-900 border border-card-border rounded-lg p-3 animate-pulse">
            <div className="h-4 bg-navy-700 rounded w-2/3 mb-2" />
            <div className="h-3 bg-navy-700 rounded w-1/2" />
          </div>
        ))}
      </div>
    )
  }

  return (
    <div className="space-y-2">
      {Object.entries(health).map(([serviceName, status]) => {
        const style = STATUS_STYLES[status.status as keyof typeof STATUS_STYLES] || STATUS_STYLES.OK
        const Icon = SERVICE_ICONS[serviceName] || Server
        const isCritical = status.status === 'CRITICAL'

        return (
          <div
            key={serviceName}
            className={clsx(
              'bg-navy-900 border rounded-lg p-3 transition-all duration-300',
              style.border,
              isCritical && 'critical-pulse',
            )}
          >
            <div className="flex items-center justify-between mb-1">
              <div className="flex items-center gap-2">
                <Icon className={clsx('w-3.5 h-3.5', style.text)} />
                <span className="text-xs font-semibold text-text-primary truncate max-w-28">
                  {serviceName}
                </span>
              </div>
              {/* Status badge */}
              <div className={clsx('flex items-center gap-1 px-1.5 py-0.5 rounded text-xs font-bold', style.bg, style.text)}>
                <span className={clsx('w-1.5 h-1.5 rounded-full', style.dot, isCritical && 'animate-pulse')} />
                {status.status}
              </div>
            </div>
            <p className="text-xs text-text-secondary truncate">{status.key_metric}</p>
            <p className="text-xs text-text-muted mt-0.5">Checked {formatTime(status.last_check)}</p>
          </div>
        )
      })}
    </div>
  )
}
