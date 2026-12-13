import { useCallback, useMemo, useState } from 'react'
import { ROLES } from '../../lib/constants'
import { AuthContext } from './authContext'

/**
 * STUB, Phase 2 only. This is NOT authentication.
 *
 * It exists so the layout, navigation and route guards can be built and reviewed for all three roles.
 * - Development builds (npm run dev) can pick a preview role from the sign-in page, the sidebar panel,
 *   or the URL (?as=admin|teacher|student). The choice lives in sessionStorage.
 * - Production builds can never become "signed in": isAuthenticated is always false, so every protected
 *   route redirects to the sign-in page.
 * Phase 3 replaces this provider with real JWT sign-in (implementation_plan.md Phase 3, section 6.5).
 */
const STORAGE_KEY = 'eduai.devPreviewRole'
const VALID_ROLES = Object.values(ROLES)
const PREVIEW_ENABLED = import.meta.env.DEV

function readInitialRole() {
  if (!PREVIEW_ENABLED) return null
  try {
    const fromUrl = new URLSearchParams(window.location.search).get('as')
    if (VALID_ROLES.includes(fromUrl)) {
      sessionStorage.setItem(STORAGE_KEY, fromUrl)
      return fromUrl
    }
    const stored = sessionStorage.getItem(STORAGE_KEY)
    return VALID_ROLES.includes(stored) ? stored : null
  } catch {
    return null
  }
}

export default function AuthProvider({ children, initialRole }) {
  const [role, setRole] = useState(() => (initialRole !== undefined ? initialRole : readInitialRole()))

  const previewSignIn = useCallback((nextRole) => {
    if (!PREVIEW_ENABLED && initialRole === undefined) return
    if (!VALID_ROLES.includes(nextRole)) return
    try {
      sessionStorage.setItem(STORAGE_KEY, nextRole)
    } catch {
      /* storage unavailable: keep the role in memory only */
    }
    setRole(nextRole)
  }, [initialRole])

  const signOut = useCallback(() => {
    try {
      sessionStorage.removeItem(STORAGE_KEY)
    } catch {
      /* ignore */
    }
    setRole(null)
  }, [])

  const value = useMemo(
    () => ({
      isStub: true,
      canPreview: PREVIEW_ENABLED,
      isAuthenticated: role !== null,
      role,
      user: role ? { fullName: 'Preview user', role } : null,
      previewSignIn,
      signOut,
    }),
    [role, previewSignIn, signOut],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
