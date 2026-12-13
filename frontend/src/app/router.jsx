import { lazy, Suspense } from 'react'
import { createBrowserRouter } from 'react-router-dom'
import AppShell from '../components/layout/AppShell'
import Skeleton from '../components/ui/Skeleton'
import AuthPage from '../features/auth/AuthPage'
import ForgotPasswordPage from '../features/auth/ForgotPasswordPage'
import ResetPasswordPage from '../features/auth/ResetPasswordPage'
import NotFoundPage from '../features/shared/NotFoundPage'
import PlaceholderPage from '../features/shared/PlaceholderPage'
import RouteErrorPage from '../features/shared/RouteErrorPage'
import { IndexRedirect, ProtectedRoute, PublicOnlyRoute, RoleRoute } from './guards'
import { EXTRA_PAGES, NAV_ITEMS, titleFor } from './navigation'

// The component gallery exists only in development builds and is left out of production bundles.
const ComponentGallery = import.meta.env.DEV ? lazy(() => import('../features/dev/ComponentGallery')) : null

/** One route per page in the navigation table, guarded by the roles allowed to see it. */
function pageRoute(page) {
  return {
    path: page.path,
    handle: { title: (role) => titleFor(page, role) },
    element: (
      <RoleRoute roles={page.roles}>
        <PlaceholderPage pageKey={page.key} />
      </RoleRoute>
    ),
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
      { path: '/reset-password', element: <ResetPasswordPage /> },
    ],
  },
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
