/**
 * TransactionChart - Two Recharts visualizations side by side:
 * 1. 24-hour transaction volume area chart (4 payment type series)
 * 2. Current success rate bar chart per payment type
 *
 * Styled for the dark navy theme with custom colors per payment type.
 */
import React, { useEffect, useState } from 'react'
import {
  AreaChart, Area, BarChart, Bar, Cell, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer, ReferenceLine
} from 'recharts'
import { TrendingUp } from 'lucide-react'
import { HistoricalDataPoint, PaymentMetrics } from '../types'

interface TransactionChartProps {
  metrics: PaymentMetrics | null
  activeScenario: number | null
}

// Consistent color palette per payment type
const PAYMENT_COLORS = {
  ACH: '#3b82f6',    // blue
  RTP: '#10b981',    // emerald
  Zelle: '#8b5cf6',  // violet
  Wire: '#f59e0b',   // amber
}

// Custom tooltip with dark theme styling
const CustomTooltip = ({ active, payload, label }: any) => {
  if (!active || !payload?.length) return null
  return (
    <div className="bg-navy-900 border border-card-border rounded-lg p-3 shadow-xl">
      <p className="text-xs text-text-secondary mb-2">{label}</p>
      {payload.map((entry: any) => (
        <div key={entry.name} className="flex items-center gap-2 text-xs">
          <span className="w-2 h-2 rounded-full" style={{ backgroundColor: entry.color }} />
          <span className="text-text-secondary">{entry.name}:</span>
          <span className="text-text-primary font-medium">
            {typeof entry.value === 'number' ? entry.value.toLocaleString() : entry.value}
          </span>
        </div>
      ))}
    </div>
  )
}

export function TransactionChart({ metrics, activeScenario }: TransactionChartProps) {
  const [historicalData, setHistoricalData] = useState<HistoricalDataPoint[]>([])

  // Fetch historical data on mount and when scenario changes
  useEffect(() => {
    fetch('/api/metrics/historical?hours=24')
      .then(r => r.json())
      .then(data => setHistoricalData(data.history || []))
      .catch(console.error)
  }, [activeScenario])

  // Build success rate bar chart data from current metrics
  const successRateData = metrics
    ? Object.entries(metrics.payment_types).map(([type, data]) => ({
        name: type,
        'Success Rate': parseFloat(data.success_rate.toFixed(1)),
        fill: PAYMENT_COLORS[type as keyof typeof PAYMENT_COLORS],
      }))
    : []

  // Transform historical data for the area chart
  const volumeData = historicalData.map(point => ({
    time: point.hour,
    ACH: point.ACH.volume,
    RTP: point.RTP.volume,
    Zelle: point.Zelle.volume,
    Wire: point.Wire.volume,
  }))

  const commonAxisStyle = { fill: '#64748b', fontSize: 11 }
  const commonGridStyle = { stroke: '#1e3a5f', strokeDasharray: '3 3' }

  return (
    <div className="grid grid-cols-1 xl:grid-cols-2 gap-4 mb-6">
      {/* Chart 1: Transaction Volume (24h) */}
      <div className="bg-navy-900 border border-card-border rounded-xl p-4">
        <div className="flex items-center gap-2 mb-4">
          <TrendingUp className="w-4 h-4 text-blue-400" />
          <h3 className="text-sm font-semibold text-text-primary">Transaction Volume (24h)</h3>
        </div>
        <ResponsiveContainer width="100%" height={200}>
          <AreaChart data={volumeData} margin={{ top: 5, right: 5, left: -20, bottom: 0 }}>
            <defs>
              {Object.entries(PAYMENT_COLORS).map(([type, color]) => (
                <linearGradient key={type} id={`grad-${type}`} x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor={color} stopOpacity={0.3} />
                  <stop offset="95%" stopColor={color} stopOpacity={0} />
                </linearGradient>
              ))}
            </defs>
            <CartesianGrid {...commonGridStyle} />
            <XAxis dataKey="time" tick={commonAxisStyle} interval={3} />
            <YAxis tick={commonAxisStyle} tickFormatter={(v) => `${(v/1000).toFixed(0)}k`} />
            <Tooltip content={<CustomTooltip />} />
            <Legend
              iconSize={8}
              iconType="circle"
              wrapperStyle={{ fontSize: 11, color: '#94a3b8' }}
            />
            {Object.entries(PAYMENT_COLORS).map(([type, color]) => (
              <Area
                key={type}
                type="monotone"
                dataKey={type}
                stroke={color}
                fill={`url(#grad-${type})`}
                strokeWidth={2}
                dot={false}
                activeDot={{ r: 4, fill: color }}
              />
            ))}
          </AreaChart>
        </ResponsiveContainer>
      </div>

      {/* Chart 2: Success Rate by Payment Type */}
      <div className="bg-navy-900 border border-card-border rounded-xl p-4">
        <div className="flex items-center gap-2 mb-4">
          <span className="w-4 h-4 text-blue-400 font-bold text-sm">%</span>
          <h3 className="text-sm font-semibold text-text-primary">Success Rate by Payment Type</h3>
          {activeScenario && (
            <span className="ml-auto text-xs text-red-400 font-medium">INCIDENT ACTIVE</span>
          )}
        </div>
        <ResponsiveContainer width="100%" height={200}>
          <BarChart data={successRateData} margin={{ top: 5, right: 5, left: -20, bottom: 0 }}>
            <CartesianGrid {...commonGridStyle} />
            <XAxis dataKey="name" tick={commonAxisStyle} />
            <YAxis domain={[0, 100]} tick={commonAxisStyle} tickFormatter={(v) => `${v}%`} />
            <Tooltip
              content={({ active, payload, label }) => {
                if (!active || !payload?.length) return null
                return (
                  <div className="bg-navy-900 border border-card-border rounded-lg p-3 shadow-xl">
                    <p className="text-xs text-text-secondary mb-1">{label}</p>
                    <p className="text-sm font-bold" style={{ color: payload[0]?.fill }}>
                      {(payload[0]?.value as number)?.toFixed(1)}%
                    </p>
                  </div>
                )
              }}
            />
            {/* SLA threshold line */}
            <ReferenceLine y={99} stroke="#ef4444" strokeDasharray="4 4" label={{ value: 'SLA 99%', fill: '#ef4444', fontSize: 10 }} />
            <Bar dataKey="Success Rate" radius={[4, 4, 0, 0]}>
              {successRateData.map((entry, idx) => (
                <Cell key={idx} fill={entry.fill} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
