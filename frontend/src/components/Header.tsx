/**
 * Header - Fixed top navigation bar.
 * Shows logo, live clock, system status indicator, and Infosys branding.
 */
import React, { useState, useEffect } from 'react'
import { Shield, AlertTriangle, CheckCircle, Clock } from 'lucide-react'
import { LiveIndicator } from './LiveIndicator'

interface HeaderProps {
  activeScenario: number | null
  alertCount: number
}

export function Header({ activeScenario, alertCount }: HeaderProps) {
  const [currentTime, setCurrentTime] = useState(new Date())

  // Update clock every second
  useEffect(() => {
    const timer = setInterval(() => setCurrentTime(new Date()), 1000)
    return () => clearInterval(timer)
  }, [])

  // Determine overall system status based on active scenario
  const systemStatus = activeScenario
    ? { color: 'text-red-400', bg: 'bg-red-500/10', border: 'border-red-500/30', icon: AlertTriangle, label: 'INCIDENT ACTIVE' }
    : { color: 'text-emerald-400', bg: 'bg-emerald-500/10', border: 'border-emerald-500/30', icon: CheckCircle, label: 'ALL SYSTEMS NORMAL' }

  const StatusIcon = systemStatus.icon

  return (
    <header className="fixed top-0 left-0 right-0 z-50 h-16 bg-navy-900 border-b border-card-border flex items-center px-6">
      {/* Left: Logo + branding */}
      <div className="flex items-center gap-3 min-w-0">
        <div className="flex items-center justify-center w-9 h-9 rounded-lg bg-blue-600/20 border border-blue-600/30">
          <Shield className="w-5 h-5 text-blue-400" />
        </div>
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-sm font-bold text-text-primary tracking-tight whitespace-nowrap">
              Payment Control Tower
            </h1>
            <span className="hidden sm:inline-flex items-center px-1.5 py-0.5 rounded text-xs font-semibold bg-blue-600/20 text-blue-400 border border-blue-600/30">
              AI-Powered
            </span>
          </div>
          {/* Infosys Topaz Fabric branding */}
          <p className="text-xs text-text-muted">
            Infosys Topaz Fabric
          </p>
        </div>
      </div>

      {/* Center: Time + LIVE indicator */}
      <div className="flex-1 flex items-center justify-center gap-6">
        <div className="flex items-center gap-2 text-text-secondary">
          <Clock className="w-3.5 h-3.5" />
          <span className="font-mono text-sm">
            {currentTime.toISOString().replace('T', ' ').substring(0, 19)} UTC
          </span>
        </div>
        <LiveIndicator />
      </div>

      {/* Right: System status + alert count */}
      <div className="flex items-center gap-4">
        {/* Alert count badge */}
        {alertCount > 0 && (
          <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-red-500/10 border border-red-500/30">
            <AlertTriangle className="w-3.5 h-3.5 text-red-400" />
            <span className="text-xs font-bold text-red-400">{alertCount} ALERT{alertCount !== 1 ? 'S' : ''}</span>
          </div>
        )}

        {/* System status indicator */}
        <div className={`flex items-center gap-2 px-3 py-1.5 rounded-lg border ${systemStatus.bg} ${systemStatus.border}`}>
          <StatusIcon className={`w-4 h-4 ${systemStatus.color}`} />
          <span className={`text-xs font-semibold ${systemStatus.color} whitespace-nowrap`}>
            {systemStatus.label}
          </span>
        </div>
      </div>
    </header>
  )
}
