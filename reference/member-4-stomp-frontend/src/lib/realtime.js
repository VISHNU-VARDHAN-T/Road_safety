import { Client } from '@stomp/stompjs'
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'

function resolveBrokerUrl() {
  const configured = import.meta.env.VITE_WS_URL || '/ws'
  if (configured.startsWith('ws://') || configured.startsWith('wss://')) return configured
  if (configured.startsWith('http://') || configured.startsWith('https://')) return configured.replace(/^http/, 'ws')
  const scheme = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  return `${scheme}//${window.location.host}${configured.startsWith('/') ? configured : `/${configured}`}`
}
const WS_URL = resolveBrokerUrl()
const DEMO_MODE = import.meta.env.VITE_DEMO_MODE !== 'false'

/**
 * STOMP client for Spring Boot's WebSocket endpoint.
 * Spring Boot (Member 2) remains the WebSocket server and source of truth.
 */
export function useSpringRealtime(subscriptions = []) {
  const clientRef = useRef(null)
  const [connection, setConnection] = useState(DEMO_MODE ? 'demo' : 'connecting')
  const [lastEvent, setLastEvent] = useState(null)
  const subscriptionKey = useMemo(() => subscriptions.join('|'), [subscriptions])

  useEffect(() => {
    if (DEMO_MODE) {
      setConnection('demo')
      return undefined
    }

    const token = localStorage.getItem('resqcorridor_access_token')
    const client = new Client({
      brokerURL: WS_URL,
      connectHeaders: token ? { Authorization: `Bearer ${token}` } : {},
      reconnectDelay: 5000,
      heartbeatIncoming: 10000,
      heartbeatOutgoing: 10000,
      debug: () => {},
      onConnect: () => {
        setConnection('connected')
        subscriptions.forEach((destination) => {
          client.subscribe(destination, (message) => {
            try {
              setLastEvent({ destination, body: JSON.parse(message.body), receivedAt: new Date().toISOString() })
            } catch {
              setLastEvent({ destination, body: message.body, receivedAt: new Date().toISOString() })
            }
          })
        })
      },
      onWebSocketClose: () => setConnection('disconnected'),
      onWebSocketError: () => setConnection('error'),
      onStompError: () => setConnection('error'),
    })

    clientRef.current = client
    setConnection('connecting')
    client.activate()

    return () => {
      client.deactivate()
      clientRef.current = null
    }
    // subscriptionKey ensures the client reconnects when the role/record changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [subscriptionKey])

  const publish = useCallback((destination, payload) => {
    if (DEMO_MODE) return { sent: false, demo: true }
    const client = clientRef.current
    if (!client?.connected) return { sent: false, demo: false, reason: 'WebSocket is not connected' }
    client.publish({ destination, body: JSON.stringify(payload), headers: { 'content-type': 'application/json' } })
    return { sent: true, demo: false }
  }, [])

  return { connection, lastEvent, publish, demoMode: DEMO_MODE }
}
