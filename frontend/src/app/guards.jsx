import { Navigate, Outlet, useLocation } from 'react-router-dom'
import ForbiddenPage from '../features/shared/ForbiddenPage'
import { useAuth } from '../hooks/useAuth'

/**
 * Route guards (implementation_plan.md 6.2). In Phase 2 they read the preview stub, so the real
 * rules are in place but the identity behind them is not real. The backend, not these guards, decides
 * access once Phase 3 lands.
 */

/** Sends signed-out visitors to /login and remembers where they were going. */
export function ProtectedRoute() {
  const { isAuthenticated } = useAuth()
  const location = useLocation()
  if (!isAuthenticated) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  return <Outlet />
}

/** Shows the 403 page when the signed-in role is not allowed on this route. */
export function RoleRoute({ roles, children }) {
  const { role } = useAuth()
  if (!roles.includes(role)) return <ForbiddenPage />
  return children
}

/** Public pages (sign-in, register, ...) bounce signed-in users to their dashboard. */
export function PublicOnlyRoute() {
  const { isAuthenticated } = useAuth()
  if (isAuthenticated) return <Navigate to="/dashboard" replace />
  return <Outlet />
}

/** "/" goes to the dashboard when signed in, otherwise to sign-in. */
export function IndexRedirect() {
  const { isAuthenticated } = useAuth()
  return <Navigate to={isAuthenticated ? '/dashboard' : '/login'} replace />
}
