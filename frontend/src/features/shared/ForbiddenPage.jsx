import { Link } from 'react-router-dom'
import Button from '../../components/ui/Button'
import EmptyState from '../../components/ui/EmptyState'
import Card from '../../components/ui/Card'

/** 403 shown inside the app shell when the role is not allowed on a route. */
export default function ForbiddenPage() {
  return (
    <Card padding="none">
      <EmptyState
        icon="lock"
        title="You do not have access to this page"
        description="Your role does not include this area. If you think this is a mistake, contact your administrator."
        action={
          <Button as={Link} to="/dashboard" variant="secondary">
            Back to dashboard
          </Button>
        }
      />
    </Card>
  )
}
