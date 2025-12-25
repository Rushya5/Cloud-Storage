import { createContext, useContext, useEffect, useRef, useState } from 'react'
import { useAuth } from './AuthContext'
import toast from 'react-hot-toast'

const WebSocketContext = createContext(null)

export const useWebSocket = () => {
  const context = useContext(WebSocketContext)
  if (!context) {
    throw new Error('useWebSocket must be used within WebSocketProvider')
  }
  return context
}

export const WebSocketProvider = ({ children }) => {
  const { user } = useAuth()
  const [connected, setConnected] = useState(false)
  const [lastMessage, setLastMessage] = useState(null)
  const wsRef = useRef(null)
  const shouldReconnectRef = useRef(true) // Flag to control reconnection
  const reconnectTimeoutRef = useRef(null)

  // Helper function to check if token is expired
  const isTokenExpired = (token) => {
    if (!token) return true
    try {
      const payload = JSON.parse(atob(token.split('.')[1]))
      const exp = payload.exp * 1000 // Convert to milliseconds
      return Date.now() >= exp
    } catch (error) {
      console.error('Error checking token expiration:', error)
      return true // Assume expired if we can't parse
    }
  }

  useEffect(() => {
    if (!user) {
      shouldReconnectRef.current = false
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current)
        reconnectTimeoutRef.current = null
      }
      if (wsRef.current) {
        wsRef.current.close()
        wsRef.current = null
      }
      setConnected(false)
      return
    }

    const token = localStorage.getItem('token')
    if (!token) {
      shouldReconnectRef.current = false
      return
    }

    // Check if token is expired before attempting connection
    if (isTokenExpired(token)) {
      console.log('Token expired, not connecting WebSocket')
      shouldReconnectRef.current = false
      // Clear expired token
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      return
    }

    const connectWebSocket = () => {
      // Check if we should still reconnect
      if (!shouldReconnectRef.current) {
        console.log('Reconnection disabled, not connecting WebSocket')
        return
      }

      // Double-check token expiration before connecting
      const currentToken = localStorage.getItem('token')
      if (!currentToken || isTokenExpired(currentToken)) {
        console.log('Token expired during reconnection attempt, stopping')
        shouldReconnectRef.current = false
        localStorage.removeItem('token')
        localStorage.removeItem('user')
        // Update user state to trigger logout
        window.location.href = '/login'
        return
      }

      // Build WebSocket URL with current token
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
      const wsUrlToUse = import.meta.env.VITE_WS_URL || `${protocol}//${window.location.hostname}:8000/ws?token=${currentToken}`

      try {
        const ws = new WebSocket(wsUrlToUse)

        ws.onopen = () => {
          console.log('WebSocket connected successfully')
          setConnected(true)
          shouldReconnectRef.current = true // Reset flag on successful connection
        }

        ws.onmessage = (event) => {
          try {
            const message = JSON.parse(event.data)
            setLastMessage(message)

            if (message.type === 'error') {
              if (message.code === 'TOKEN_EXPIRED') {
                console.log('WebSocket token expired, stopping reconnection attempts')
                shouldReconnectRef.current = false
                if (reconnectTimeoutRef.current) {
                  clearTimeout(reconnectTimeoutRef.current)
                  reconnectTimeoutRef.current = null
                }
                toast.error('Session expired. Please log in again.', { duration: 5000 })
                // Clear expired token
                localStorage.removeItem('token')
                localStorage.removeItem('user')
                // Don't reconnect - user needs to log in again
                return
              } else {
                console.error('WebSocket error:', message.message)
                toast.error(message.message || 'WebSocket error', { duration: 3000 })
              }
            } else if (message.type === 'lock_acquired') {
              toast.success(
                `File locked by ${message.user_email}`,
                { duration: 3000 }
              )
            } else if (message.type === 'lock_released') {
              toast.success('File lock released', { duration: 3000 })
            } else if (message.type === 'connected') {
              console.log('WebSocket connected successfully')
            } else if (message.type === 'unauthorized_write_attempt') {
              // Show alert to admin about unauthorized write attempt
              toast.error(
                `⚠️ Unauthorized Write Attempt: ${message.user_email} attempted to ${message.action} file ${message.file_id}`,
                { duration: 8000 }
              )
            }
          } catch (error) {
            console.error('Error parsing WebSocket message:', error)
          }
        }

        ws.onerror = (error) => {
          console.error('WebSocket error:', error)
          setConnected(false)
        }

        ws.onclose = (event) => {
          console.log('WebSocket disconnected', { code: event.code, reason: event.reason, wasClean: event.wasClean })
          setConnected(false)
          
          // Don't reconnect if token expired (code 1008) or if it was closed normally
          if (event.code === 1008 || event.reason?.includes('expired') || event.reason?.includes('Token expired')) {
            console.log('Token expired or invalid, not reconnecting')
            shouldReconnectRef.current = false
            if (reconnectTimeoutRef.current) {
              clearTimeout(reconnectTimeoutRef.current)
              reconnectTimeoutRef.current = null
            }
            // Clear expired token
            localStorage.removeItem('token')
            localStorage.removeItem('user')
            return
          }
          
          // Don't reconnect if closed normally (code 1000) or going away (code 1001)
          if (event.code === 1000 || event.code === 1001) {
            console.log('WebSocket closed normally, not reconnecting')
            shouldReconnectRef.current = false
            return
          }
          
          // Only reconnect for unexpected disconnections and if flag is still true
          if (shouldReconnectRef.current) {
            console.log('Scheduling reconnection in 5 seconds...')
            reconnectTimeoutRef.current = setTimeout(() => {
              if (shouldReconnectRef.current) {
                connectWebSocket()
              }
            }, 5000)
          }
        }

        wsRef.current = ws
      } catch (error) {
        console.error('Error connecting to WebSocket:', error)
      }
    }

    shouldReconnectRef.current = true
    connectWebSocket()

    return () => {
      shouldReconnectRef.current = false
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current)
        reconnectTimeoutRef.current = null
      }
      if (wsRef.current) {
        wsRef.current.close()
        wsRef.current = null
      }
    }
  }, [user])

  return (
    <WebSocketContext.Provider value={{ connected, lastMessage }}>
      {children}
    </WebSocketContext.Provider>
  )
}
