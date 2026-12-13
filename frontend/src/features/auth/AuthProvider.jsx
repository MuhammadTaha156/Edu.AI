import { useCallback, useEffect, useMemo, useState } from 'react'
import * as authApi from '../../api/auth'
import { setTokenProvider, setUnauthorizedHandler } from '../../api/client'
import { clearToken, getToken, isRemembered, setToken } from '../../api/tokenStore'
import { AuthContext } from './authContext'
import { clearPreviewRole, isValidPreviewRole, readPreviewRole, writePreviewRole } from './devPreview'
import { toUser } from './toUser'

/**
 * Real authentication state (Phase 3).
 *
 * status: 'loading'      a stored token is being checked with GET /auth/me
 *         'authenticated'
 *         'anonymous'
 *         'unavailable'  the server could not be reached while checking; the token is kept so retry can work
 *
 * The role shown here comes from the server (/auth/me), never from the token. The server decides access on
 * every request; this state only decides what the interface shows.
 */
const initialState = () => ({ status: getToken() ? 'loading' : 'anonymous', user: null, expired: false })

export default function AuthProvider({ children }) {
  const [state, setState] = useState(initialState)
  // Development-only layout preview (see devPreview.js). Always null in production builds.
  const [previewRole, setPreviewRole] = useState(readPreviewRole)

  const loadCurrentUser = useCallback(() => {
    return authApi
      .getMe()
      .then((me) => setState({ status: 'authenticated', user: toUser(me), expired: false }))
      .catch((error) => {
        if (error.status === 401) {
          clearToken()
          setState({ status: 'anonymous', user: null, expired: true })
        } else {
          setState((s) => ({ ...s, status: 'unavailable' }))
        }
      })
  }, [])

  useEffect(() => {
    setTokenProvider(getToken)
    setUnauthorizedHandler(() => {
      // A request that carried a token was refused: the session ended (expired, revoked, signed out elsewhere).
      if (getToken()) {
        clearToken()
        setState({ status: 'anonymous', user: null, expired: true })
      }
    })
    if (getToken()) loadCurrentUser()
    return () => {
      setUnauthorizedHandler(null)
      setTokenProvider(null)
    }
  }, [loadCurrentUser])

  const login = useCallback(async ({ email, password, remember = false }) => {
    const data = await authApi.login({ email, password })
    setToken(data.access_token, { remember })
    const user = toUser(data.user)
    setState({ status: 'authenticated', user, expired: false })
    return user
  }, [])

  /** Ends the session here and asks the server to revoke the token. Returns { serverRevoked }. */
  const logout = useCallback(async () => {
    let serverRevoked = true
    if (getToken()) {
      try {
        await authApi.logout()
      } catch {
        serverRevoked = false // the token stays valid on the server until it expires (at most 60 minutes)
      }
    }
    clearToken()
    clearPreviewRole()
    setPreviewRole(null)
    // signedOut: the person chose to leave, so the next sign-in (possibly someone else) starts at their own dashboard.
    setState({ status: 'anonymous', user: null, expired: false, signedOut: true })
    return { serverRevoked }
  }, [])

  const refreshUser = useCallback(() => loadCurrentUser(), [loadCurrentUser])

  /** After a password change the server returns a new token; the old one no longer works. */
  const applyNewToken = useCallback(
    async (accessToken) => {
      setToken(accessToken, { remember: isRemembered() })
      await loadCurrentUser()
    },
    [loadCurrentUser],
  )

  const dismissExpired = useCallback(() => setState((s) => ({ ...s, expired: false })), [])

  const value = useMemo(() => {
    let user = state.user
    let preview = false
    if (import.meta.env.DEV && !user && previewRole) {
      user = { fullName: 'Preview user', role: previewRole, mustChangePassword: false, isPreview: true }
      preview = true
    }
    const base = {
      status: user ? 'authenticated' : state.status,
      isLoading: !user && state.status === 'loading',
      isAuthenticated: Boolean(user),
      user,
      role: user?.role ?? null,
      sessionExpired: state.expired,
      signedOut: Boolean(state.signedOut),
      dismissExpired,
      login,
      logout,
      refreshUser,
      applyNewToken,
    }
    if (import.meta.env.DEV) {
      // Present only in development builds; production bundles contain no preview API.
      base.canPreview = true
      base.isPreview = preview
      base.previewSignIn = (role) => {
        if (!isValidPreviewRole(role)) return
        writePreviewRole(role)
        setPreviewRole(role)
      }
    }
    return base
  }, [state, previewRole, dismissExpired, login, logout, refreshUser, applyNewToken])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
