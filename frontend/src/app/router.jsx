import { lazy, Suspense } from 'react'
import { createBrowserRouter } from 'react-router-dom'
import AppShell from '../components/layout/AppShell'
import Skeleton from '../components/ui/Skeleton'
import AuthPage from '../features/auth/AuthPage'
import ChangePasswordPage from '../features/auth/ChangePasswordPage'
import ForgotPasswordPage from '../features/auth/ForgotPasswordPage'
import ProfilePage from '../features/auth/ProfilePage'
import ResetPasswordPage from '../features/auth/ResetPasswordPage'
import VerifyEmailPage from '../features/auth/VerifyEmailPage'
import NotFoundPage from '../features/shared/NotFoundPage'
import SettingsPage from '../features/settings/SettingsPage'
import PlaceholderPage from '../features/shared/PlaceholderPage'
import RouteErrorPage from '../features/shared/RouteErrorPage'
import StructurePage from '../features/structure/StructurePage'
import UsersPage from '../features/users/UsersPage'
import { IndexRedirect, ProtectedRoute, PublicOnlyRoute, RoleRoute } from './guards'
import { EXTRA_PAGES, NAV_ITEMS, titleFor } from './navigation'

// The component gallery exists only in development builds and is left out of production bundles.
const ComponentGallery = import.meta.env.DEV ? lazy(() => import('../features/dev/ComponentGallery')) : null

/** Pages that are built. Every other page in the navigation table is a documented placeholder until its phase. */
const BUILT_PAGES = {
  profile: ProfilePage,
  'change-password': ChangePasswordPage,
  classes: StructurePage,
  users: UsersPage,
  settings: SettingsPage,
}

/** One route per page in the navigation table, guarded by the roles allowed to see it. */
function pageRoute(page) {
  const Built = BUILT_PAGES[page.key]
  return {
    path: page.path,
    handle: { title: (role) => titleFor(page, role) },
    element: <RoleRoute roles={page.roles}>{Built ? <Built /> : <PlaceholderPage pageKey={page.key} />}</RoleRoute>,
  }
}

export const routes = [
  { path: '/', element: <IndexRedirect />, errorElement: <RouteErrorPage /> },
  {
    errorElement: <RouteErrorPage />,
    element: <PublicOnlyRoute />,
    children: [
      { path: '/login', element: <AuthPage mode="signin" /> },
      { path: '/register', element: <AuthPage mode="register" /> },
      { path: '/forgot-password', element: <ForgotPasswordPage /> },
    ],
  },
  // Reached from emailed links, so they work whether or not someone is signed in on this browser.
  { path: '/verify-email', element: <VerifyEmailPage />, errorElement: <RouteErrorPage /> },
  { path: '/reset-password', element: <ResetPasswordPage />, errorElement: <RouteErrorPage /> },
  {
    errorElement: <RouteErrorPage />,
    element: <ProtectedRoute />,
    children: [
      {
        element: <AppShell />,
        children: [
          ...NAV_ITEMS.map(pageRoute),
          ...EXTRA_PAGES.map(pageRoute),
          ...(ComponentGallery
            ? [
                {
                  path: '/dev/components',
                  handle: { title: 'Component gallery (dev only)' },
                  element: (
                    <Suspense fallback={<Skeleton className="h-64 w-full" />}>
                      <ComponentGallery />
                    </Suspense>
                  ),
                },
              ]
            : []),
        ],
      },
    ],
  },
  { path: '*', element: <NotFoundPage />, errorElement: <RouteErrorPage /> },
]

export const router = createBrowserRouter(routes)
