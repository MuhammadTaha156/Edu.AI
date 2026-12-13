/**
 * Where the access token lives in the browser (decision D-16, implementation_plan.md 6.5).
 *
 * - Default: sessionStorage (cleared when the tab closes).
 * - "Remember me": localStorage.
 * - Never logged, never put in a URL.
 *
 * Trade-off, accepted for this project: any script running on the page could read the token (XSS). Mitigations are
 * in place elsewhere: no raw HTML rendering, short 60-minute tokens, server-side revocation on logout and password
 * change, and a Content-Security-Policy to be set on the production host (Phase 16).
 */
const KEY = 'eduai.accessToken'

let cached = null

function attempt(fn) {
  try {
    return fn()
  } catch {
    return null // storage can be unavailable (private mode, blocked): the token then lives in memory only
  }
}

export function getToken() {
  if (cached) return cached
  cached = attempt(() => sessionStorage.getItem(KEY)) || attempt(() => localStorage.getItem(KEY)) || null
  return cached
}

export function setToken(token, { remember = false } = {}) {
  clearToken()
  cached = token
  attempt(() => (remember ? localStorage : sessionStorage).setItem(KEY, token))
}

export function isRemembered() {
  return Boolean(attempt(() => localStorage.getItem(KEY)))
}

export function clearToken() {
  cached = null
  attempt(() => sessionStorage.removeItem(KEY))
  attempt(() => localStorage.removeItem(KEY))
}
