import { Link } from 'react-router-dom'
import { useAuth } from '../../hooks/useAuth'
import Button from '../../components/ui/Button'
import Icon from '../../components/ui/Icon'

/** Full-page 404 (PRD section 12.2 "Not Found Page"). */
export default function NotFoundPage() {
  const { isAuthenticated } = useAuth()
  return (
    <div className="flex min-h-screen items-center justify-center bg-surface p-space-lg">
      <div className="max-w-md text-center">
        <span className="mx-auto mb-space-md flex h-12 w-12 items-center justify-center rounded-full bg-surface-container text-on-surface-variant">
          <Icon name="search" size={24} />
        </span>
        <p className="tabular text-label-md text-primary">404</p>
        <h1 className="mt-space-xs text-headline-md text-on-surface">Page not found</h1>
        <p className="mt-space-sm text-body-md text-on-surface-variant">
          The page you are looking for does not exist or has moved.
        </p>
        <Button as={Link} to={isAuthenticated ? '/dashboard' : '/login'} className="mt-space-lg">
          {isAuthenticated ? 'Go to dashboard' : 'Back to sign in'}
        </Button>
      </div>
    </div>
  )
}
