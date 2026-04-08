/**
 * LiveIndicator - Pulsing green dot with "LIVE" text.
 * Used in the header to indicate the dashboard is receiving real-time data.
 */
import React from 'react'

interface LiveIndicatorProps {
  className?: string
}

export function LiveIndicator({ className = '' }: LiveIndicatorProps) {
  return (
    <div className={`flex items-center gap-2 ${className}`}>
      {/* Outer ring pulse */}
      <div className="relative flex items-center justify-center">
        <span className="absolute inline-flex h-3 w-3 rounded-full bg-emerald-400 opacity-40 animate-ping" />
        <span className="live-dot relative inline-flex h-2.5 w-2.5 rounded-full bg-emerald-400" />
      </div>
      <span className="text-xs font-semibold tracking-widest text-emerald-400 uppercase">
        Live
      </span>
    </div>
  )
}
