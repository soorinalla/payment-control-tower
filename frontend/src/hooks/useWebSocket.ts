/**
 * useWebSocket hook
 *
 * Manages the WebSocket connection to the investigation endpoint.
 * Provides connect/disconnect controls and fires callbacks for each
 * message type received from the backend AI agent.
 *
 * Auto-reconnect is intentionally NOT implemented here - a new investigation
 * should be an explicit user action, not automatic.
 */
import { useRef, useState, useCallback } from 'react'
import { WebSocketMessage } from '../types'

interface UseWebSocketOptions {
  onMessage: (msg: WebSocketMessage) => void
  onConnect?: () => void
  onDisconnect?: () => void
  onError?: (error: Event) => void
}

interface UseWebSocketReturn {
  connect: (scenarioId: number) => void
  disconnect: () => void
  isConnected: boolean
  lastMessage: WebSocketMessage | null
}

export function useWebSocket(options: UseWebSocketOptions): UseWebSocketReturn {
  const wsRef = useRef<WebSocket | null>(null)
  const [isConnected, setIsConnected] = useState(false)
  const [lastMessage, setLastMessage] = useState<WebSocketMessage | null>(null)

  const disconnect = useCallback(() => {
    if (wsRef.current) {
      // Only close if not already closed
      if (wsRef.current.readyState !== WebSocket.CLOSED) {
        wsRef.current.close()
      }
      wsRef.current = null
    }
    setIsConnected(false)
  }, [])

  const connect = useCallback((scenarioId: number) => {
    // Clean up any existing connection before opening a new one
    disconnect()

    // Use the Vite proxy when in development (ws:// resolves to localhost:8000 via proxy)
    const wsUrl = `ws://${window.location.host}/ws/investigate/${scenarioId}`
    const ws = new WebSocket(wsUrl)
    wsRef.current = ws

    ws.onopen = () => {
      setIsConnected(true)
      options.onConnect?.()
    }

    ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data) as WebSocketMessage
        setLastMessage(msg)
        options.onMessage(msg)
      } catch (err) {
        console.error('[WS] Failed to parse message:', event.data, err)
      }
    }

    ws.onclose = () => {
      setIsConnected(false)
      wsRef.current = null
      options.onDisconnect?.()
    }

    ws.onerror = (error) => {
      console.error('[WS] WebSocket error:', error)
      options.onError?.(error)
      setIsConnected(false)
    }
  }, [disconnect, options])

  return { connect, disconnect, isConnected, lastMessage }
}
