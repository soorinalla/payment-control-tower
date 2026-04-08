/**
 * InvestigationPanel - The real-time AI investigation feed.
 * Renders a timeline of agent actions, tool calls, and findings
 * as they stream in from the backend WebSocket.
 */
import React, { useRef, useEffect, useState } from 'react'
import { BarChart2, FileText, RefreshCw, BookOpen, Brain, Wrench, Search, Zap } from 'lucide-react'
import { WebSocketMessage } from '../types'
import clsx from 'clsx'

interface InvestigationPanelProps {
  messages: WebSocketMessage[]
  investigationStatus: 'idle' | 'running' | 'complete' | 'error'
}

// Map agent names to icons and colors
const AGENT_META: Record<string, { icon: React.ComponentType<{ className?: string }>; color: string; bgColor: string }> = {
  'Metrics Collector': { icon: BarChart2, color: 'text-blue-400', bgColor: 'bg-blue-500/10' },
  'Log Analyst': { icon: FileText, color: 'text-violet-400', bgColor: 'bg-violet-500/10' },
  'Change Tracker': { icon: RefreshCw, color: 'text-amber-400', bgColor: 'bg-amber-500/10' },
  'Historical Correlator': { icon: BookOpen, color: 'text-emerald-400', bgColor: 'bg-emerald-500/10' },
  'RCA Engine': { icon: Brain, color: 'text-red-400', bgColor: 'bg-red-500/10' },
}

const DEFAULT_AGENT = { icon: Search, color: 'text-text-secondary', bgColor: 'bg-navy-700' }

// Format JSON data for display in expandable blocks
function DataPreview({ data }: { data: unknown }) {
  const [expanded, setExpanded] = useState(false)
  const jsonStr = JSON.stringify(data, null, 2)
  const preview = jsonStr.substring(0, 200) + (jsonStr.length > 200 ? '...' : '')

  return (
    <div className="mt-2">
      <button
        onClick={() => setExpanded(!expanded)}
        className="text-xs text-blue-400 hover:text-blue-300 flex items-center gap-1"
      >
        <span className="font-mono">{expanded ? '▼' : '▶'}</span>
        {expanded ? 'Hide data' : 'View data'}
      </button>
      {expanded && (
        <pre className="code-block mt-2 text-xs text-emerald-300 max-h-48 overflow-y-auto">
          {jsonStr}
        </pre>
      )}
    </div>
  )
}

function InvestigationItem({ msg, index }: { msg: WebSocketMessage; index: number }) {
  const agentName = (msg as any).agent || 'System'
  const meta = AGENT_META[agentName] || DEFAULT_AGENT
  const AgentIcon = meta.icon

  if (msg.type === 'phase_start') {
    return (
      <div className="flex items-center gap-3 py-2">
        <div className="flex-shrink-0 w-6 h-6 rounded-full bg-blue-600/20 border border-blue-600/30 flex items-center justify-center">
          <Zap className="w-3 h-3 text-blue-400" />
        </div>
        <div className="flex-1 h-px bg-card-border" />
        <span className="text-xs text-blue-400 font-semibold whitespace-nowrap">{(msg as any).message}</span>
        <div className="flex-1 h-px bg-card-border" />
      </div>
    )
  }

  if (msg.type === 'agent_start') {
    return (
      <div
        className="slide-up-fade"
        style={{ animationDelay: `${index * 50}ms` }}
      >
        <div className="flex items-center gap-2 py-1.5">
          <div className={clsx('w-6 h-6 rounded-full flex items-center justify-center', meta.bgColor)}>
            <AgentIcon className={clsx('w-3.5 h-3.5', meta.color)} />
          </div>
          <span className={clsx('text-xs font-semibold', meta.color)}>{agentName}</span>
          <span className="text-xs text-text-muted">{(msg as any).message}</span>
        </div>
      </div>
    )
  }

  if (msg.type === 'agent_thinking') {
    return (
      <div className="slide-up-fade pl-8" style={{ animationDelay: `${index * 50}ms` }}>
        <div className="flex items-start gap-2 py-1">
          <div className={clsx('mt-0.5 w-5 h-5 rounded flex items-center justify-center flex-shrink-0', meta.bgColor)}>
            <AgentIcon className={clsx('w-3 h-3', meta.color)} />
          </div>
          <p className="text-xs text-text-secondary italic leading-relaxed">
            {(msg as any).content}
          </p>
        </div>
      </div>
    )
  }

  if (msg.type === 'tool_call') {
    return (
      <div className="slide-up-fade pl-8" style={{ animationDelay: `${index * 50}ms` }}>
        <div className="flex items-center gap-2 py-1">
          <Wrench className="w-3.5 h-3.5 text-text-muted flex-shrink-0" />
          <span className="text-xs text-text-muted">Calling </span>
          <code className="text-xs font-mono text-amber-400">{(msg as any).tool}</code>
          <span className="text-xs text-text-muted truncate">
            ({Object.entries((msg as any).params || {}).map(([k, v]) => `${k}=${JSON.stringify(v)}`).join(', ')})
          </span>
        </div>
      </div>
    )
  }

  if (msg.type === 'tool_result') {
    return (
      <div className="slide-up-fade pl-8" style={{ animationDelay: `${index * 50}ms` }}>
        <div className="py-1">
          <div className="flex items-center gap-2">
            <span className="text-xs text-emerald-400 font-mono">✓</span>
            <code className="text-xs font-mono text-emerald-400">{(msg as any).tool}</code>
            <span className="text-xs text-text-muted">returned data</span>
          </div>
          <DataPreview data={(msg as any).data} />
        </div>
      </div>
    )
  }

  if (msg.type === 'finding') {
    const findingMsg = msg as any
    const isCritical = findingMsg.severity === 'critical'
    return (
      <div
        className={clsx(
          'slide-up-fade border rounded-lg p-3 my-2',
          isCritical
            ? 'bg-red-500/10 border-red-500/30'
            : 'bg-amber-500/10 border-amber-500/30',
        )}
        style={{ animationDelay: `${index * 50}ms` }}
      >
        <div className="flex items-center gap-2 mb-1">
          <div className={clsx('w-5 h-5 rounded flex items-center justify-center', meta.bgColor)}>
            <AgentIcon className={clsx('w-3 h-3', meta.color)} />
          </div>
          <span className={clsx('text-xs font-semibold', meta.color)}>{agentName}</span>
          <span className={clsx(
            'text-xs font-bold px-1.5 py-0.5 rounded',
            isCritical ? 'bg-red-500/20 text-red-300' : 'bg-amber-500/20 text-amber-300',
          )}>
            {isCritical ? 'CRITICAL FINDING' : 'WARNING'}
          </span>
        </div>
        <p className="text-xs text-text-primary leading-relaxed">{findingMsg.content}</p>
        {findingMsg.data && <DataPreview data={findingMsg.data} />}
      </div>
    )
  }

  if (msg.type === 'error') {
    const errorMsg = msg as any
    return (
      <div className="slide-up-fade border border-red-500/40 bg-red-500/10 rounded-lg p-4 my-2">
        <p className="text-sm font-semibold text-red-400 mb-1">
          {errorMsg.error_type === 'no_api_key' ? 'API Key Required' : 'Error'}
        </p>
        <p className="text-xs text-red-300">{errorMsg.message}</p>
        {errorMsg.error_type === 'no_api_key' && (
          <div className="mt-2 pt-2 border-t border-red-500/20">
            <p className="text-xs text-text-secondary">Setup:</p>
            <code className="text-xs text-emerald-400 font-mono">cp backend/.env.example backend/.env</code>
            <p className="text-xs text-text-secondary mt-1">Then add your ANTHROPIC_API_KEY to backend/.env</p>
          </div>
        )}
      </div>
    )
  }

  return null
}

export function InvestigationPanel({ messages, investigationStatus }: InvestigationPanelProps) {
  const scrollRef = useRef<HTMLDivElement>(null)

  // Auto-scroll to the latest message as new ones arrive
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight
    }
  }, [messages.length])

  const isRunning = investigationStatus === 'running'
  const isComplete = investigationStatus === 'complete'

  // Filter to only show messages that have a visible representation
  const visibleMessages = messages.filter(m =>
    ['phase_start', 'agent_start', 'agent_thinking', 'tool_call', 'tool_result', 'finding', 'error'].includes(m.type)
  )

  return (
    <div className="bg-navy-900 border border-card-border rounded-xl overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-card-border">
        <div className="flex items-center gap-2">
          <Brain className="w-4 h-4 text-blue-400" />
          <h3 className="text-sm font-semibold text-text-primary">AI Investigation Feed</h3>
        </div>
        {isRunning && (
          <span className="investigating-badge text-xs font-bold text-blue-400 px-2 py-1 rounded-full border border-blue-500/30">
            INVESTIGATING
          </span>
        )}
        {isComplete && (
          <span className="text-xs font-bold text-emerald-400 px-2 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/30">
            COMPLETE
          </span>
        )}
      </div>

      {/* Feed content */}
      <div
        ref={scrollRef}
        className="h-80 overflow-y-auto p-4 space-y-1"
      >
        {visibleMessages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-center">
            <Brain className="w-8 h-8 text-text-muted mb-3" />
            <p className="text-sm text-text-secondary">AI investigation feed</p>
            <p className="text-xs text-text-muted mt-1">
              Trigger a scenario to start the AI-powered investigation
            </p>
          </div>
        ) : (
          visibleMessages.map((msg, idx) => (
            <InvestigationItem key={idx} msg={msg} index={idx} />
          ))
        )}

        {/* Running indicator at bottom */}
        {isRunning && (
          <div className="flex items-center gap-2 pt-2">
            <div className="flex gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-blue-400 animate-bounce" style={{ animationDelay: '0ms' }} />
              <span className="w-1.5 h-1.5 rounded-full bg-blue-400 animate-bounce" style={{ animationDelay: '150ms' }} />
              <span className="w-1.5 h-1.5 rounded-full bg-blue-400 animate-bounce" style={{ animationDelay: '300ms' }} />
            </div>
            <span className="text-xs text-text-muted">Agent reasoning...</span>
          </div>
        )}
      </div>
    </div>
  )
}
