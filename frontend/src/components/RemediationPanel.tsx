/**
 * RemediationPanel - Automated remediation runbook.
 *
 * Displays remediation steps with:
 * - Pending / Executing / Complete status states
 * - Command code snippets in monospace
 * - "Human approval required" badge for high-risk steps
 * - Per-step Execute buttons and an Execute All option
 *
 * NOTE: "Execute" is purely simulated - this is a demo dashboard.
 * Real execution would require integration with automation platforms.
 */
import React, { useState } from 'react'
import { Play, Loader2, CheckCircle, AlertTriangle, Terminal, Users } from 'lucide-react'
import { RemediationStepMessage } from '../types'
import clsx from 'clsx'

interface RemediationPanelProps {
  steps: RemediationStepMessage[]
}

type StepStatus = 'pending' | 'executing' | 'complete' | 'failed'

export function RemediationPanel({ steps }: RemediationPanelProps) {
  // Local state tracks execution status per step (purely UI - no real execution)
  const [stepStatuses, setStepStatuses] = useState<Record<number, StepStatus>>({})
  const [isExecutingAll, setIsExecutingAll] = useState(false)

  const simulateExecution = async (stepNum: number, delayMs = 2000) => {
    setStepStatuses(prev => ({ ...prev, [stepNum]: 'executing' }))
    await new Promise(r => setTimeout(r, delayMs))
    setStepStatuses(prev => ({ ...prev, [stepNum]: 'complete' }))
  }

  const handleExecuteAll = async () => {
    setIsExecutingAll(true)
    for (const step of steps) {
      // Skip steps that require human approval (they need explicit individual action)
      if (!step.requires_approval) {
        await simulateExecution(step.step, 1500)
      }
    }
    setIsExecutingAll(false)
  }

  if (steps.length === 0) {
    return (
      <div className="bg-navy-900 border border-card-border rounded-xl p-6">
        <h3 className="text-sm font-bold text-text-primary mb-2">Remediation Plan</h3>
        <p className="text-xs text-text-secondary">
          Remediation steps will appear here after the 5-Why analysis completes.
        </p>
      </div>
    )
  }

  const completedCount = Object.values(stepStatuses).filter(s => s === 'complete').length
  const totalExecutable = steps.filter(s => !s.requires_approval).length

  return (
    <div className="bg-navy-900 border border-card-border rounded-xl overflow-hidden">
      {/* Header */}
      <div className="px-5 py-4 border-b border-card-border">
        <div className="flex items-center justify-between mb-2">
          <div className="flex items-center gap-2">
            <Terminal className="w-4 h-4 text-blue-400" />
            <h3 className="text-sm font-bold text-text-primary">Automated Remediation Plan</h3>
          </div>
          <button
            onClick={handleExecuteAll}
            disabled={isExecutingAll || completedCount === totalExecutable}
            className={clsx(
              'flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold transition-all',
              completedCount === totalExecutable
                ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 cursor-default'
                : 'bg-blue-600/20 text-blue-300 border border-blue-600/30 hover:bg-blue-600/30',
            )}
          >
            {isExecutingAll ? (
              <><Loader2 className="w-3.5 h-3.5 animate-spin" /> Executing...</>
            ) : completedCount === totalExecutable && totalExecutable > 0 ? (
              <><CheckCircle className="w-3.5 h-3.5" /> All Complete</>
            ) : (
              <><Play className="w-3.5 h-3.5" /> Execute All (Auto)</>
            )}
          </button>
        </div>

        {/* Progress bar */}
        {totalExecutable > 0 && (
          <div>
            <div className="flex justify-between text-xs text-text-muted mb-1">
              <span>{completedCount}/{totalExecutable} steps completed</span>
              <span>{Math.round((completedCount / totalExecutable) * 100)}%</span>
            </div>
            <div className="h-1 bg-navy-950 rounded-full overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-blue-500 to-emerald-500 rounded-full transition-all duration-500"
                style={{ width: `${(completedCount / totalExecutable) * 100}%` }}
              />
            </div>
          </div>
        )}

        {/* Human in the loop notice */}
        <div className="flex items-center gap-2 mt-3 px-2 py-1.5 bg-amber-500/10 border border-amber-500/20 rounded-lg">
          <Users className="w-3.5 h-3.5 text-amber-400 flex-shrink-0" />
          <p className="text-xs text-amber-300">
            <span className="font-bold">HUMAN IN THE LOOP:</span> Steps marked "Approval Required" need manual review before execution.
          </p>
        </div>
      </div>

      {/* Steps list */}
      <div className="p-4 space-y-3">
        {steps.map((step, idx) => {
          const localStatus = stepStatuses[step.step] || step.status
          const isComplete = localStatus === 'complete'
          const isExecuting = localStatus === 'executing'

          return (
            <div
              key={step.step}
              className={clsx(
                'border rounded-lg p-3 transition-all duration-300 slide-up-fade',
                isComplete
                  ? 'border-emerald-500/30 bg-emerald-500/5'
                  : isExecuting
                  ? 'border-blue-500/30 bg-blue-500/5'
                  : 'border-card-border bg-navy-900/50',
              )}
              style={{ animationDelay: `${idx * 100}ms` }}
            >
              {/* Step header */}
              <div className="flex items-start justify-between gap-3 mb-2">
                <div className="flex items-center gap-2 min-w-0">
                  {/* Step number */}
                  <div className={clsx(
                    'w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold flex-shrink-0',
                    isComplete ? 'bg-emerald-500/20 text-emerald-300' : 'bg-blue-500/10 text-blue-300',
                  )}>
                    {isComplete ? <CheckCircle className="w-4 h-4" /> : step.step}
                  </div>

                  <p className={clsx(
                    'text-xs font-semibold leading-tight',
                    isComplete ? 'text-emerald-300' : 'text-text-primary',
                  )}>
                    {step.action}
                  </p>
                </div>

                {/* Status + execute button */}
                <div className="flex items-center gap-2 flex-shrink-0">
                  {/* Risk badge */}
                  <span className={clsx(
                    'text-xs px-1.5 py-0.5 rounded font-medium',
                    step.risk === 'high' ? 'text-red-400 bg-red-500/10' :
                    step.risk === 'medium' ? 'text-amber-400 bg-amber-500/10' :
                    'text-emerald-400 bg-emerald-500/10',
                  )}>
                    {step.risk.toUpperCase()}
                  </span>

                  {/* Human approval badge */}
                  {step.requires_approval && (
                    <span className="flex items-center gap-1 text-xs text-amber-400 bg-amber-500/10 px-1.5 py-0.5 rounded border border-amber-500/20">
                      <AlertTriangle className="w-3 h-3" />
                      Approval
                    </span>
                  )}

                  {/* Execute button */}
                  {!step.requires_approval && (
                    <button
                      onClick={() => simulateExecution(step.step)}
                      disabled={isComplete || isExecuting || isExecutingAll}
                      className={clsx(
                        'flex items-center gap-1 px-2 py-1 rounded text-xs font-medium transition-all',
                        isComplete
                          ? 'text-emerald-400 cursor-default'
                          : isExecuting
                          ? 'text-blue-400 cursor-wait'
                          : 'text-blue-400 hover:bg-blue-500/10 border border-blue-500/20',
                      )}
                    >
                      {isExecuting ? (
                        <><Loader2 className="w-3 h-3 animate-spin" /> Running...</>
                      ) : isComplete ? (
                        <><CheckCircle className="w-3 h-3" /> Done</>
                      ) : (
                        <><Play className="w-3 h-3" /> Run</>
                      )}
                    </button>
                  )}
                </div>
              </div>

              {/* Command snippet */}
              <pre className="code-block text-emerald-300 whitespace-pre-wrap">
                {step.command}
              </pre>

              {/* Estimated time */}
              <p className="text-xs text-text-muted mt-1.5">
                Est. {step.estimated_minutes} min{step.estimated_minutes !== 1 ? 's' : ''}
              </p>
            </div>
          )
        })}
      </div>
    </div>
  )
}
