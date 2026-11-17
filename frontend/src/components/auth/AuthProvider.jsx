import { useCallback, useEffect, useRef, useState } from 'react'
import api, { getAuthToken, setAuthRequestHandler, setAuthToken } from '../../api'
import { AuthContext } from '../../hooks/useAuth'

const RENEWAL_WINDOW_MS = 5 * 60 * 1000
const ACTIVE_SESSION_MS = 5 * 60 * 1000

function readTokenClaims(token) {
  try {
    const payload = token.split('.')[1]
    if (!payload) return null

    const base64 = payload.replace(/-/g, '+').replace(/_/g, '/')
    const paddedBase64 = base64.padEnd(Math.ceil(base64.length / 4) * 4, '=')
    const bytes = Uint8Array.from(atob(paddedBase64), (character) => character.charCodeAt(0))
    const claims = JSON.parse(new TextDecoder().decode(bytes))
    return claims && typeof claims === 'object' ? claims : null
  } catch {
    return null
  }
}

function readTokenExpiry(token) {
  const expiration = readTokenClaims(token)?.exp
  return typeof expiration === 'number' && Number.isFinite(expiration) ? expiration * 1000 : null
}

function sessionRequiredError() {
  const error = new Error('Sign in is required before continuing.')
  error.code = 'AUTH_REQUIRED'
  return error
}

export default function AuthProvider({ children }) {
  const [token, setToken] = useState(getAuthToken)
  const [user, setUser] = useState(null)
  const [isLoading, setIsLoading] = useState(() => Boolean(getAuthToken()))
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [reload, setReload] = useState(0)
  const [expiresSoon, setExpiresSoon] = useState(false)
  const [isRenewing, setIsRenewing] = useState(false)
  const [renewalError, setRenewalError] = useState('')
  const tokenRef = useRef(getAuthToken())
  const userRef = useRef(null)
  const refreshRequestRef = useRef(null)
  const lastActivityRef = useRef(null)

  const setCurrentUser = useCallback((nextUser) => {
    userRef.current = nextUser
    setUser(nextUser)
  }, [])

  const updateToken = useCallback((nextToken) => {
    setAuthToken(nextToken)
    tokenRef.current = nextToken
    setToken(nextToken)
  }, [])

  const signOut = useCallback((message = '') => {
    refreshRequestRef.current?.controller.abort()
    refreshRequestRef.current = null
    updateToken(null)
    setCurrentUser(null)
    setIsLoading(false)
    setError('')
    setExpiresSoon(false)
    setIsRenewing(false)
    setRenewalError('')
    setNotice(message)
  }, [setCurrentUser, updateToken])

  const endSession = useCallback((message, failedToken = tokenRef.current) => {
    if (failedToken && tokenRef.current !== failedToken) return
    const inactive = lastActivityRef.current === null
      || Date.now() - lastActivityRef.current > ACTIVE_SESSION_MS
    signOut(message || (inactive
      ? 'You were signed out for inactivity. Please sign in again.'
      : 'Your session has expired. Please sign in again.'))
  }, [signOut])

  const acceptToken = useCallback((nextToken) => {
    const currentUser = userRef.current
    const nextUserId = readTokenClaims(nextToken)?.sub
    const isCurrentUser = Boolean(currentUser && String(currentUser.id) === String(nextUserId))

    updateToken(nextToken)
    if (!isCurrentUser) setCurrentUser(null)
    setIsLoading(!isCurrentUser)
    setError('')
    setNotice('')
    setExpiresSoon(false)
    setIsRenewing(false)
    setRenewalError('')
  }, [setCurrentUser, updateToken])

  const renewSession = useCallback(async () => {
    const currentToken = tokenRef.current
    if (!currentToken) {
      throw sessionRequiredError()
    }

    const expiresAt = readTokenExpiry(currentToken)
    if (!expiresAt || expiresAt <= Date.now()) {
      endSession(undefined, currentToken)
      throw sessionRequiredError()
    }

    const existingRequest = refreshRequestRef.current
    if (existingRequest?.token === currentToken) {
      return existingRequest.promise
    }

    const controller = new AbortController()
    const request = { controller, token: currentToken }
    request.promise = api.post('/api/auth/refresh', undefined, {
      signal: controller.signal,
      skipAuthFailure: true,
    })
      .then((response) => {
        if (tokenRef.current === currentToken) {
          updateToken(response.data.token)
          setExpiresSoon(false)
          setRenewalError('')
        }
        return response.data.token
      })
      .catch((requestError) => {
        if (!controller.signal.aborted && tokenRef.current === currentToken) {
          if (requestError.response?.status === 401) {
            endSession('Your session has ended. Please sign in again.', currentToken)
          } else {
            setRenewalError('We could not renew your session. Check your connection and try again.')
            setExpiresSoon(true)
          }
        }
        throw requestError
      })
      .finally(() => {
        if (refreshRequestRef.current === request) {
          refreshRequestRef.current = null
          setIsRenewing(false)
        }
      })
    refreshRequestRef.current = request
    setIsRenewing(true)
    return request.promise
  }, [endSession, updateToken])

  const ensureSessionForRequest = useCallback(async () => {
    const currentToken = tokenRef.current
    if (!currentToken) {
      throw sessionRequiredError()
    }

    const expiresAt = readTokenExpiry(currentToken)
    if (!expiresAt || expiresAt <= Date.now()) {
      endSession(undefined, currentToken)
      throw sessionRequiredError()
    }

    if (expiresAt - Date.now() <= RENEWAL_WINDOW_MS) {
      await renewSession()
    }
  }, [renewSession, endSession])

  useEffect(() => {
    setAuthRequestHandler(ensureSessionForRequest)
    return () => setAuthRequestHandler(null)
  }, [ensureSessionForRequest])

  useEffect(() => {
    const interceptor = api.interceptors.response.use(
      (response) => response,
      (requestError) => {
        const requestToken = requestError.config?.authToken
        if (
          requestError.response?.status === 401
          && !requestError.config?.skipAuthFailure
          && requestToken
          && requestToken === tokenRef.current
        ) {
          endSession('Your session has ended. Please sign in again.', requestToken)
        }
        return Promise.reject(requestError)
      },
    )
    return () => api.interceptors.response.eject(interceptor)
  }, [endSession])

  useEffect(() => {
    if (!token) return undefined

    const currentToken = token
    const controller = new AbortController()
    api.get('/api/users/me', { signal: controller.signal, skipAuthRenewal: true })
      .then((response) => {
        if (!controller.signal.aborted && tokenRef.current === currentToken) {
          setCurrentUser(response.data)
        }
      })
      .catch((requestError) => {
        if (
          !controller.signal.aborted
          && tokenRef.current === currentToken
          && requestError.response?.status !== 401
        ) {
          if (userRef.current) {
            setRenewalError('We could not confirm your account. Check your connection and try again.')
          } else {
            setError('We could not load your account. Please try again.')
          }
        }
      })
      .finally(() => {
        if (!controller.signal.aborted && tokenRef.current === currentToken) {
          setIsLoading(false)
        }
      })
    return () => controller.abort()
  }, [token, reload, setCurrentUser])

  useEffect(() => {
    if (!token) return undefined

    lastActivityRef.current = null

    function renewWhenActive() {
      void renewSession().catch(() => undefined)
    }

    function checkSessionExpiry(renew = false) {
      const currentToken = tokenRef.current
      if (!currentToken) return

      const expiresAt = readTokenExpiry(currentToken)
      if (!expiresAt || expiresAt <= Date.now()) {
        endSession(undefined, currentToken)
        return
      }

      const expiresSoon = expiresAt - Date.now() <= RENEWAL_WINDOW_MS
      setExpiresSoon(expiresSoon)
      if (expiresSoon && renew) renewWhenActive()
    }

    function recordActivity() {
      if (document.visibilityState !== 'visible' || !document.hasFocus()) return
      checkSessionExpiry(true)
      lastActivityRef.current = Date.now()
    }

    function checkOnFocusReturn() {
      if (document.visibilityState !== 'visible' || !document.hasFocus()) return
      checkSessionExpiry(true)
      lastActivityRef.current = Date.now()
    }

    function checkOnInterval() {
      const wasRecentlyActive = lastActivityRef.current !== null
        && Date.now() - lastActivityRef.current <= ACTIVE_SESSION_MS
        && document.visibilityState === 'visible'
        && document.hasFocus()
      checkSessionExpiry(wasRecentlyActive)
    }

    document.addEventListener('pointerdown', recordActivity)
    document.addEventListener('keydown', recordActivity)
    window.addEventListener('scroll', recordActivity, { passive: true })
    window.addEventListener('focus', checkOnFocusReturn)
    document.addEventListener('visibilitychange', checkOnFocusReturn)
    const interval = window.setInterval(checkOnInterval, 30 * 1000)
    checkSessionExpiry()

    return () => {
      document.removeEventListener('pointerdown', recordActivity)
      document.removeEventListener('keydown', recordActivity)
      window.removeEventListener('scroll', recordActivity)
      window.removeEventListener('focus', checkOnFocusReturn)
      document.removeEventListener('visibilitychange', checkOnFocusReturn)
      window.clearInterval(interval)
    }
  }, [token, renewSession, endSession])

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
    setReload((current) => current + 1)
  }

  return (
    <AuthContext.Provider value={{
      user,
      isLoading,
      error,
      notice,
      expiresSoon,
      isRenewing,
      renewalError,
      signIn,
      signOut,
      changePassword,
      renewSession,
      retry,
    }}>
      {children}
    </AuthContext.Provider>
  )
}
