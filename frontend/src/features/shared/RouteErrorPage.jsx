import { Link, useRouteError } from 'react-router-dom'
import Button from '../../components/ui/Button'
import Icon from '../../components/ui/Icon'

/** Router-level error boundary: an unexpected rendering error shows this instead of a blank page. */
export default function RouteErrorPage() {
  const error = useRouteError()
  if (import.meta.env.DEV && error) console.error(error)
  return (
    <div className="flex min-h-screen items-center justify-center bg-surface p-space-lg">
      <div className="max-w-md text-center">
        <span className="mx-auto mb-space-md flex h-12 w-12 items-center justify-center rounded-full bg-error-container text-error">
          <Icon name="error" size={24} />
        </span>
        <h1 className="text-headline-md text-on-surface">Something went wrong</h1>
        <p className="mt-space-sm text-body-md text-on-surface-variant">
          An unexpected error occurred. Try again, or return to the start page.
        </p>
        <Button as={Link} to="/" className="mt-space-lg">
          Go to start page
        </Button>
      </div>
    </div>
  )
}
