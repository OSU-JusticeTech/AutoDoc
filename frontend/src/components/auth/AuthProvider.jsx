import { useCallback, useEffect, useRef, useState } from 'react'
import api, { getAuthToken, setAuthToken } from '../../api'
import { AuthContext } from '../../hooks/useAuth'

export default function AuthProvider({ children }) {
  const [token, setToken] = useState(getAuthToken)
  const [user, setUser] = useState(null)
  const [isLoading, setIsLoading] = useState(() => Boolean(getAuthToken()))
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [reload, setReload] = useState(0)

  const signOut = useCallback((message = '') => {
    setAuthToken(null)
    setToken(null)
    setUser(null)
    setIsLoading(false)
    setError('')
    setNotice(message)
  }, [])

  const acceptToken = useCallback((nextToken) => {
    setAuthToken(nextToken)
    setToken(nextToken)
    setUser(null)
    setIsLoading(true)
    setError('')
    setNotice('')
  }, [])

  useEffect(() => {
    const interceptor = api.interceptors.response.use(
      (response) => response,
      (requestError) => {
        const requestToken = requestError.config?.headers?.Authorization
        if (requestError.response?.status === 401 && requestToken === `Bearer ${getAuthToken()}`) {
          signOut('Your session has ended. Please sign in again.')
        }
        return Promise.reject(requestError)
      },
    )
    return () => api.interceptors.response.eject(interceptor)
  }, [signOut])

  useEffect(() => {
    if (!token) return
    const controller = new AbortController()
    api.get('/api/users/me', { signal: controller.signal })
      .then((response) => {
        if (!controller.signal.aborted) setUser(response.data)
      })
      .catch((requestError) => {
        if (!controller.signal.aborted && requestError.response?.status !== 401) {
          setError('We could not load your account. Please try again.')
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setIsLoading(false)
      })
    return () => controller.abort()
  }, [token, reload])

  const refreshRequestRef = useRef(null)
  const lastActivityRef = useRef(Date.now())
  const lastRefreshAttemptRef = useRef({ token: null, at: 0 })

  useEffect(() => {
    if (!token) return

    lastActivityRef.current = Date.now()

    function isActive() {
      return document.visibilityState === 'visible' && document.hasFocus()
    }

    function readTokenExpiry(currentToken) {
      try {
        const payload = currentToken.split('.')[1]
        if (!payload) return null

        const base64 = payload.replace(/-/g, '+').replace(/_/g, '/')
        const paddedBase64 = base64.padEnd(Math.ceil(base64.length / 4) * 4, '=')
        const bytes = Uint8Array.from(atob(paddedBase64), (character) => character.charCodeAt(0))
        const { exp } = JSON.parse(new TextDecoder().decode(bytes))
        return typeof exp === 'number' && Number.isFinite(exp) ? exp * 1000 : null
      } catch {
        return null
      }
    }

    async function checkSession() {
      const currentToken = getAuthToken()
      if (!currentToken) return

      const expiresAt = readTokenExpiry(currentToken)
      if (!expiresAt || expiresAt <= Date.now()) {
        signOut('Your session has ended. Please sign in again.')
        return
      }

      if (
        !isActive()
        || Date.now() - lastActivityRef.current >= 5 * 60 * 1000
        || expiresAt - Date.now() > 5 * 60 * 1000
        || refreshRequestRef.current
      ) {
        return
      }

      const lastAttempt = lastRefreshAttemptRef.current
      if (lastAttempt.token === currentToken && Date.now() - lastAttempt.at < 30 * 1000) return

      lastRefreshAttemptRef.current = { token: currentToken, at: Date.now() }
      const controller = new AbortController()
      const request = { controller }
      refreshRequestRef.current = request

      try {
        const response = await api.post('/api/auth/refresh', undefined, { signal: controller.signal })
        if (!controller.signal.aborted && getAuthToken() === currentToken) {
          setAuthToken(response.data.token)
        }
      } catch {
        if (!controller.signal.aborted && getAuthToken() === currentToken) {
          setNotice('Your session could not be renewed. You may need to sign in again.')
        }
      } finally {
        if (refreshRequestRef.current === request) {
          refreshRequestRef.current = null
        }
      }
    }

    function recordActivity() {
      if (isActive()) lastActivityRef.current = Date.now()
    }

    function checkOnVisibilityReturn() {
      if (document.visibilityState === 'visible') void checkSession()
    }

    document.addEventListener('pointerdown', recordActivity)
    document.addEventListener('keydown', recordActivity)
    window.addEventListener('scroll', recordActivity, { passive: true })
    window.addEventListener('focus', checkSession)
    document.addEventListener('visibilitychange', checkOnVisibilityReturn)
    const interval = window.setInterval(checkSession, 30 * 1000)
    void checkSession()

    return () => {
      document.removeEventListener('pointerdown', recordActivity)
      document.removeEventListener('keydown', recordActivity)
      window.removeEventListener('scroll', recordActivity)
      window.removeEventListener('focus', checkSession)
      document.removeEventListener('visibilitychange', checkOnVisibilityReturn)
      window.clearInterval(interval)
      refreshRequestRef.current?.controller.abort()
      refreshRequestRef.current = null
    }
  }, [token, signOut])

  async function signIn(username, password) {
    const response = await api.post('/api/auth/login', { username, password })
    acceptToken(response.data.token)
  }

  async function changePassword(password) {
    const response = await api.post('/api/auth/change-password', { new_password: password })
    acceptToken(response.data.token)
  }

  function retry() {
    setIsLoading(true)
    setError('')
    setReload(reload + 1)
  }

  return (
    <AuthContext.Provider value={{ user, isLoading, error, notice, signIn, signOut, changePassword, retry }}>
      {children}
    </AuthContext.Provider>
  )
}
