const DEFAULT_API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1'

function resolveWsBase() {
  const configured = (import.meta.env.VITE_WS_URL || import.meta.env.VITE_WS_BASE_URL || DEFAULT_API_BASE).replace(/\/$/, '')
  if (configured.startsWith('ws://') || configured.startsWith('wss://')) return configured
  if (configured.startsWith('http://') || configured.startsWith('https://')) {
    return configured.replace(/^http/, 'ws')
  }
  const scheme = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  return `${scheme}//${window.location.host}${configured.startsWith('/') ? configured : `/${configured}`}`
}

/**
 * Subscribe to a ResQCorridor WebSocket channel with automatic reconnect and status tracking.
 */
export function connectRealtimeChannel(channelPath, { token, onEvent, onStatusChange }) {
  const wsBase = resolveWsBase()
  let socket = null
  let closedByClient = false
  let retryAttempt = 0
  let reconnectTimer = null
  let heartbeatTimer = null

  function connect() {
    if (closedByClient) return
    onStatusChange?.(retryAttempt === 0 ? 'connecting' : 'reconnecting')
    const url = `${wsBase}${channelPath}${token ? `?token=${encodeURIComponent(token)}` : ''}`
    socket = new WebSocket(url)

    socket.onopen = () => {
      retryAttempt = 0
      onStatusChange?.('connected')
      heartbeatTimer = window.setInterval(() => {
        if (socket?.readyState === WebSocket.OPEN) {
          socket.send('ping')
        }
      }, 25000)
    }

    socket.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data)
        onEvent?.(message)
      } catch {
        // Ignore non-JSON frames
      }
    }

    socket.onclose = () => {
      if (heartbeatTimer) {
        window.clearInterval(heartbeatTimer)
        heartbeatTimer = null
      }
      if (closedByClient) {
        onStatusChange?.('disconnected')
        return
      }
      onStatusChange?.('reconnecting')
      const delayMs = Math.min(1000 * 2 ** retryAttempt, 15000)
      retryAttempt += 1
      reconnectTimer = window.setTimeout(connect, delayMs)
    }

    socket.onerror = () => {
      socket?.close()
    }
  }

  connect()

  return () => {
    closedByClient = true
    if (reconnectTimer) window.clearTimeout(reconnectTimer)
    if (heartbeatTimer) window.clearInterval(heartbeatTimer)
    socket?.close()
  }
}
