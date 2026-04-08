/**
 * FiveWhyAnalysis - The key visual component of the dashboard.
 *
 * Renders a vertical cascade of Why? cards that animate in one-by-one
 * as they stream from the backend. The final (root cause) card has
 * special red-glow styling with a "ROOT CAUSE" badge.
 *
 * Each card includes: question, evidence-based answer, and supporting
 * evidence data points from the AI investigation.
 */
import React from 'react'
import { FiveWhyStepMessage } from '../types'
import clsx from 'clsx'

interface FiveWhyAnalysisProps {
  steps: FiveWhyStepMessage[]
  rootCause?: string
  confidence?: number
}

export function FiveWhyAnalysis({ steps, rootCause, confidence }: FiveWhyAnalysisProps) {
  if (steps.length === 0) {
    return (
      <div className="bg-navy-900 border border-card-border rounded-xl p-6">
        <h3 className="text-sm font-bold text-text-primary mb-2">5-Why Root Cause Analysis</h3>
        <p className="text-xs text-text-secondary">
          The 5-Why cascade will appear here once the AI completes the analysis phase.
        </p>
      </div>
    )
  }

  return (
    <div className="bg-navy-900 border border-card-border rounded-xl p-5">
      <div className="flex items-center gap-2 mb-5">
        <span className="text-lg">🔍</span>
        <h3 className="text-sm font-bold text-text-primary">5-Why Root Cause Analysis</h3>
        {confidence && (
          <span className="ml-auto text-xs text-emerald-400 font-bold">
            {Math.round(confidence * 100)}% confidence
          </span>
        )}
      </div>

      <div className="space-y-0">
        {steps.map((step, idx) => {
          const isRootCause = step.is_root_cause || step.step === 5
          const isVisible = true  // All steps have already been gated by streaming delay

          return (
            <div
              key={step.step}
              className="cascade-in"
              style={{ animationDelay: `${idx * 0.1}s` }}
            >
              {/* The Why card */}
              <div
                className={clsx(
                  'border rounded-xl p-4 transition-all duration-500',
                  isRootCause
                    ? 'border-red-500/60 bg-red-500/5 root-cause-glow'
                    : 'border-card-border bg-navy-900/80',
                )}
              >
                {/* Card header: WHY number + badge */}
                <div className="flex items-center gap-2 mb-2">
                  <div className={clsx(
                    'w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold flex-shrink-0',
                    isRootCause
                      ? 'bg-red-500/30 text-red-300'
                      : 'bg-blue-500/20 text-blue-300',
                  )}>
                    {step.step}
                  </div>

                  {isRootCause ? (
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-bold text-red-400 bg-red-500/20 px-2 py-0.5 rounded-full border border-red-500/30">
                        🎯 ROOT CAUSE
                      </span>
                    </div>
                  ) : (
                    <span className="text-xs font-semibold text-blue-400">WHY #{step.step}</span>
                  )}
                </div>

                {/* Question */}
                <p className={clsx(
                  'text-sm font-semibold mb-2 leading-tight',
                  isRootCause ? 'text-red-200' : 'text-text-primary',
                )}>
                  {step.question}
                </p>

                {/* Answer */}
                <p className={clsx(
                  'text-xs leading-relaxed mb-3',
                  isRootCause ? 'text-red-100/80' : 'text-text-secondary',
                )}>
                  {step.answer}
                </p>

                {/* Evidence chips */}
                {step.evidence && step.evidence.length > 0 && (
                  <div className="space-y-1">
                    <p className="text-xs text-text-muted font-medium">Evidence:</p>
                    <div className="flex flex-wrap gap-1.5">
                      {step.evidence.map((ev, eIdx) => (
                        <span
                          key={eIdx}
                          className={clsx(
                            'text-xs font-mono px-2 py-1 rounded border',
                            isRootCause
                              ? 'bg-red-500/10 border-red-500/20 text-red-300'
                              : 'bg-navy-950 border-card-border text-emerald-300',
                          )}
                        >
                          {ev}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {/* Confidence bar for root cause */}
                {isRootCause && confidence && (
                  <div className="mt-3 pt-3 border-t border-red-500/20">
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-xs text-red-400 font-medium">AI Confidence</span>
                      <span className="text-xs font-bold text-red-300">{Math.round(confidence * 100)}%</span>
                    </div>
                    <div className="h-1.5 bg-navy-950 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-gradient-to-r from-red-500 to-amber-500 rounded-full transition-all duration-1000"
                        style={{ width: `${confidence * 100}%` }}
                      />
                    </div>
                  </div>
                )}
              </div>

              {/* Animated connector arrow between cards (not after last card) */}
              {idx < steps.length - 1 && (
                <div className="flex justify-center py-1">
                  <div className="flex flex-col items-center">
                    <div className="w-px h-3 bg-card-border" />
                    <svg width="12" height="8" viewBox="0 0 12 8" className="text-card-border">
                      <path d="M6 8L0 0h12z" fill="currentColor" />
                    </svg>
                  </div>
                </div>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}
