import { Link, useMatches, useNavigate } from 'react-router-dom'
import { useAuth } from '../../hooks/useAuth'
import Icon from '../ui/Icon'
import IconButton from '../ui/IconButton'
import Tooltip from '../ui/Tooltip'
import { useToast } from '../ui/useToast'
import Breadcrumbs from './Breadcrumbs'
import UserMenu from './UserMenu'

/**
 * Top bar (Stitch "TopNavBar"): menu button on small screens, breadcrumb + page title, search,
 * notifications, user menu. The page title comes from the matched route's `handle.title`.
 *
 * Differences from the export, on purpose:
 * - Search is shown but disabled: global search (students, classes) is a later, lower-priority feature.
 * - The help icon is omitted: there is no help content yet.
 * - The unread dot is omitted: there are no notifications yet.
 */
export default function Topbar({ onOpenMenu }) {
  const matches = useMatches()
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const toast = useToast()
  const handle = [...matches].reverse().find((m) => m.handle?.title)?.handle
  const title = typeof handle?.title === 'function' ? handle.title(user?.role) : (handle?.title ?? 'Edu.AI')
  const crumbs = [{ label: 'Home', to: '/dashboard' }, ...(handle?.parent ? [handle.parent] : []), { label: title }]

  return (
    <header className="sticky top-0 z-20 flex w-full items-center justify-between gap-space-md border-b border-outline-variant bg-surface-container-lowest px-space-md py-space-sm shadow-card md:px-space-lg">
      <div className="flex min-w-0 items-center gap-space-md">
        <IconButton icon="menu" label="Open navigation menu" className="lg:hidden" onClick={onOpenMenu} aria-controls="app-sidebar" />
        <div className="min-w-0">
          <Breadcrumbs items={crumbs} />
          <h1 className="truncate text-title-lg font-bold text-on-surface">{title}</h1>
        </div>
      </div>

      <div className="flex items-center gap-space-sm md:gap-space-md">
        <div className="relative hidden w-64 md:block lg:w-72">
          <Icon name="search" size={18} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-on-surface-variant" />
          <input
            type="search"
            disabled
            aria-label="Search students, classes and IDs (not available yet)"
            title="Search arrives with the student and class modules"
            placeholder="Search students, classes, IDs..."
            className="h-9 w-full cursor-not-allowed rounded-lg border border-outline-variant bg-surface pl-9 pr-3 text-body-sm text-on-surface placeholder:text-on-surface-variant"
          />
        </div>
        <Tooltip content="Notifications" side="bottom">
          <Link
            to="/notifications"
            aria-label="Notifications"
            className="inline-flex h-9 w-9 items-center justify-center rounded-lg text-on-surface-variant hover:bg-surface-container-low hover:text-on-surface"
          >
            <Icon name="notifications" size={20} />
          </Link>
        </Tooltip>
        {user ? (
          <UserMenu
            user={user}
            onSignOut={async () => {
              const { serverRevoked } = await logout()
              navigate('/login', { replace: true })
              if (!serverRevoked) {
                toast.push({
                  title: 'Signed out on this device',
                  message: 'The server could not confirm the sign-out. Your session ends on its own within an hour.',
                  tone: 'info',
                })
              }
            }}
          />
        ) : null}
      </div>
    </header>
  )
}
