/**
 * ChangeRequestsPanel - Recent change requests table.
 * Changes that correlate with the active incident are highlighted.
 */
import React from 'react'
import { GitBranch, AlertTriangle } from 'lucide-react'
import { ChangeRequest } from '../types'
import clsx from 'clsx'
import { formatDistanceToNow } from 'date-fns'

interface ChangeRequestsPanelProps {
  changes: ChangeRequest[]
  activeScenario: number | null
}

const RISK_STYLES = {
  LOW: 'text-emerald-400 bg-emerald-500/10',
  MEDIUM: 'text-amber-400 bg-amber-500/10',
  HIGH: 'text-red-400 bg-red-500/10',
}

function formatTime(iso: string): string {
  try {
    return formatDistanceToNow(new Date(iso), { addSuffix: true })
  } catch {
    return 'recently'
  }
}

export function ChangeRequestsPanel({ changes, activeScenario }: ChangeRequestsPanelProps) {
  return (
    <div className="space-y-2">
      {changes.map((cr, idx) => {
        // A change is correlated if it matches the active incident scenario
        const isCorrelated = activeScenario !== null && cr.correlated_scenario === activeScenario

        return (
          <div
            key={cr.id}
            className={clsx(
              'border rounded-lg p-3 transition-all duration-300',
              isCorrelated
                ? 'bg-amber-500/10 border-amber-500/40 warning-pulse'
                : 'bg-navy-900 border-card-border',
            )}
          >
            <div className="flex items-start gap-2">
              <div className={clsx(
                'mt-0.5 flex-shrink-0 w-5 h-5 rounded flex items-center justify-center',
                isCorrelated ? 'bg-amber-500/20' : 'bg-blue-500/10',
              )}>
                {isCorrelated
                  ? <AlertTriangle className="w-3 h-3 text-amber-400" />
                  : <GitBranch className="w-3 h-3 text-blue-400" />
                }
              </div>

              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-xs font-mono text-text-muted">{cr.id}</span>
                  {isCorrelated && (
                    <span className="text-xs font-bold text-amber-400 bg-amber-500/20 px-1.5 py-0.5 rounded">
                      CORRELATED
                    </span>
                  )}
                </div>

                <p className={clsx(
                  'text-xs font-medium leading-tight line-clamp-2',
                  isCorrelated ? 'text-amber-200' : 'text-text-primary',
                )}>
                  {cr.title}
                </p>

                <div className="flex items-center justify-between mt-1.5 gap-2">
                  <div className="flex items-center gap-2">
                    <span className={clsx('text-xs px-1.5 py-0.5 rounded font-medium', RISK_STYLES[cr.risk])}>
                      {cr.risk}
                    </span>
                    <span className="text-xs text-text-muted truncate max-w-20">{cr.deployed_by}</span>
                  </div>
                  <span className="text-xs text-text-muted flex-shrink-0">{formatTime(cr.deployed_at)}</span>
                </div>
              </div>
            </div>
          </div>
        )
      })}
    </div>
  )
}
