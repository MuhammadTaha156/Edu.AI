import { Navigate, Outlet, useLocation } from 'react-router-dom'
import Button from '../components/ui/Button'
import EmptyState from '../components/ui/EmptyState'
import FullPageLoader from '../components/ui/FullPageLoader'
import ForbiddenPage from '../features/shared/ForbiddenPage'
import { useAuth } from '../hooks/useAuth'

/**
 * Route guards (implementation_plan.md 6.2). They decide what the interface shows. The backend decides access:
 * every API request is checked there, with the role read from the database.
 */

/** Waits for the session check, sends signed-out visitors to /login, and forces a password change when required. */
export function ProtectedRoute() {
  const { status, isLoading, isAuthenticated, user, refreshUser, signedOut } = useAuth()
  const location = useLocation()

  if (isLoading) return <FullPageLoader />
  if (status === 'unavailable' && !isAuthenticated) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-surface p-space-lg">
        <EmptyState
          icon="error"
          title="Cannot reach the server"
          description="Your session is kept. Check your connection and try again."
          action={<Button onClick={refreshUser}>Try again</Button>}
        />
      </div>
    )
  }
  // After an explicit sign-out the page is not remembered: whoever signs in next starts at their own dashboard.
  if (!isAuthenticated) return <Navigate to="/login" replace state={signedOut ? undefined : { from: location.pathname }} />
  if (user?.mustChangePassword && location.pathname !== '/change-password') {
    return <Navigate to="/change-password" replace />
  }
  return <Outlet />
}

/** Shows the 403 page when the signed-in role is not allowed on this route. */
export function RoleRoute({ roles, children }) {
  const { role } = useAuth()
  if (!roles.includes(role)) return <ForbiddenPage />
  return children
}

/** Sign-in and register pages: signed-in users go to where they were headed (or their dashboard). */
export function PublicOnlyRoute() {
  const { isLoading, isAuthenticated, user } = useAuth()
  const location = useLocation()
  if (isLoading) return <FullPageLoader />
  if (isAuthenticated) {
    if (user?.mustChangePassword) return <Navigate to="/change-password" replace />
    const from = location.state?.from
    return <Navigate to={typeof from === 'string' && from.startsWith('/') && !from.startsWith('//') ? from : '/dashboard'} replace />
  }
  return <Outlet />
}

/** "/" goes to the dashboard when signed in, otherwise to sign-in. */
export function IndexRedirect() {
  const { isLoading, isAuthenticated } = useAuth()
  if (isLoading) return <FullPageLoader />
  return <Navigate to={isAuthenticated ? '/dashboard' : '/login'} replace />
}
