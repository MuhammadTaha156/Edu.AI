import { ROLES } from '../../lib/constants'

/**
 * DEVELOPMENT-ONLY layout preview. This is NOT authentication and grants nothing: the backend still refuses every
 * request that has no valid token. It only lets a developer look at the app shell as each role without an account.
 *
 * Every function begins with `if (!import.meta.env.DEV) return ...`. Vite replaces that constant at build time, so the
 * bodies are removed from production bundles. `npm run verify:bundle` checks the built files for any trace.
 */
const KEY = 'eduai.devPreviewRole'
const VALID = Object.values(ROLES)

export const DEV_PREVIEW_ENABLED = import.meta.env.DEV

export function readPreviewRole() {
  if (!import.meta.env.DEV) return null
  try {
    const fromUrl = new URLSearchParams(window.location.search).get('as')
    if (VALID.includes(fromUrl)) {
      sessionStorage.setItem(KEY, fromUrl)
      return fromUrl
    }
    const stored = sessionStorage.getItem(KEY)
    return VALID.includes(stored) ? stored : null
  } catch {
    return null
  }
}

export function writePreviewRole(role) {
  if (!import.meta.env.DEV) return
  try {
    sessionStorage.setItem(KEY, role)
  } catch {
    /* keep it in memory only */
  }
}

export function clearPreviewRole() {
  if (!import.meta.env.DEV) return
  try {
    sessionStorage.removeItem(KEY)
  } catch {
    /* ignore */
  }
}

export function isValidPreviewRole(role) {
  return import.meta.env.DEV && VALID.includes(role)
}
