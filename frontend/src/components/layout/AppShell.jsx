import { lazy, Suspense, useState } from 'react'
import { Outlet } from 'react-router-dom'
import { getNavItemsForRole } from '../../app/navigation'
import { useAuth } from '../../hooks/useAuth'
import Sidebar from './Sidebar'
import Topbar from './Topbar'

// Development tools panel. Null in production builds, where the module is not bundled at all.
const DevPreviewPanel = import.meta.env.DEV ? lazy(() => import('./DevPreviewPanel')) : null

const COLLAPSE_KEY = 'eduai.sidebarCollapsed'

function readCollapsed() {
  try {
    return localStorage.getItem(COLLAPSE_KEY) === '1'
  } catch {
    return false
  }
}

/**
 * Authenticated layout: sidebar + top bar + page content (<Outlet />).
 * Navigation items are filtered by the signed-in role (implementation_plan.md 8.3).
 */
export default function AppShell() {
  const auth = useAuth()
  const { role } = auth
  const canPreview = import.meta.env.DEV && Boolean(auth.canPreview) // read only in development builds
  const [collapsed, setCollapsed] = useState(readCollapsed)
  // The drawer closes when a nav link is clicked (Sidebar onCloseMobile) or the backdrop is pressed.
  const [mobileOpen, setMobileOpen] = useState(false)

  function toggleCollapsed() {
    setCollapsed((value) => {
      try {
        localStorage.setItem(COLLAPSE_KEY, value ? '0' : '1')
      } catch {
        /* ignore */
      }
      return !value
    })
  }

  return (
    <div className="flex min-h-screen w-full bg-surface">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:fixed focus:left-space-md focus:top-space-md focus:z-[70] focus:rounded-lg focus:bg-primary-container focus:px-space-md focus:py-space-sm focus:text-on-primary"
      >
        Skip to content
      </a>
      <Sidebar
        items={getNavItemsForRole(role)}
        collapsed={collapsed}
        onToggleCollapse={toggleCollapsed}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
        footer={
          DevPreviewPanel && canPreview ? (
            <Suspense fallback={null}>
              <DevPreviewPanel collapsed={collapsed} />
            </Suspense>
          ) : null
        }
      />
      <div className="flex min-w-0 flex-1 flex-col">
        <Topbar onOpenMenu={() => setMobileOpen(true)} />
        <main id="main" tabIndex={-1} className="flex-1 p-space-md focus:outline-none md:p-space-lg">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
