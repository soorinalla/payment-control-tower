/**
 * useMetrics hook
 *
 * Polls the backend every 5 seconds for current payment metrics.
 * Metrics are scenario-aware: when activeScenario is set, the returned
 * data shows the degraded state for that incident.
 */
import { useState, useEffect, useRef } from 'react'
import { PaymentMetrics } from '../types'

const POLL_INTERVAL_MS = 5000

interface UseMetricsReturn {
  metrics: PaymentMetrics | null
  isLoading: boolean
  error: string | null
}

export function useMetrics(activeScenario: number | null): UseMetricsReturn {
  const [metrics, setMetrics] = useState<PaymentMetrics | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  // Ref to hold interval ID for cleanup
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null)

  const fetchMetrics = async () => {
    try {
      const url = activeScenario
        ? `/api/metrics/current?scenario_id=${activeScenario}`
        : '/api/metrics/current'
      const res = await fetch(url)
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      const data = await res.json()
      setMetrics(data)
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch metrics')
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    // Fetch immediately on mount or scenario change
    fetchMetrics()

    // Then poll on interval
    intervalRef.current = setInterval(fetchMetrics, POLL_INTERVAL_MS)

    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current)
    }
  // Re-run when activeScenario changes so metrics reflect the new scenario
  }, [activeScenario]) // eslint-disable-line react-hooks/exhaustive-deps

  return { metrics, isLoading, error }
}
