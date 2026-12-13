import { lazy, Suspense } from 'react'
import { createBrowserRouter } from 'react-router-dom'
import AppShell from '../components/layout/AppShell'
import Skeleton from '../components/ui/Skeleton'
import AuthPage from '../features/auth/AuthPage'
import ForgotPasswordPage from '../features/auth/ForgotPasswordPage'
import ResetPasswordPage from '../features/auth/ResetPasswordPage'
import VerifyEmailPage from '../features/auth/VerifyEmailPage'
import NotFoundPage from '../features/shared/NotFoundPage'
import PlaceholderPage from '../features/shared/PlaceholderPage'
import RouteErrorPage from '../features/shared/RouteErrorPage'
import { IndexRedirect, ProtectedRoute, PublicOnlyRoute, RoleRoute } from './guards'
import { EXTRA_PAGES, NAV_ITEMS, titleFor } from './navigation'

// The component gallery exists only in development builds and is left out of production bundles.
const ComponentGallery = import.meta.env.DEV ? lazy(() => import('../features/dev/ComponentGallery')) : null

/**
 * Pages that are built, each loaded on first visit (its own JavaScript chunk), so signing in does not download every
 * screen and the chart library. The sign-in screens and the app shell stay in the main bundle. Every other page in the
 * navigation table is a documented placeholder until its phase.
 */
const page = (load, props) => ({ Component: lazy(load), props })
const BUILT_PAGES = {
  dashboard: page(() => import('../features/dashboard/DashboardPage')),
  profile: page(() => import('../features/auth/ProfilePage')),
  'change-password': page(() => import('../features/auth/ChangePasswordPage')),
  classes: page(() => import('../features/structure/StructurePage')),
  users: page(() => import('../features/users/UsersPage')),
  settings: page(() => import('../features/settings/SettingsPage')),
  students: page(() => import('../features/students/StudentDirectoryPage')),
  'student-profile': page(() => import('../features/students/StudentProfilePage')),
  'my-record': page(() => import('../features/students/StudentProfilePage')),
  attendance: page(() => import('../features/attendance/AttendancePage')),
  participation: page(() => import('../features/engagement/ParticipationPage')),
}
const assessments = lazy(() => import('../features/assessments/AssessmentsPage'))
BUILT_PAGES.assignments = { Component: assessments, props: { tab: 'assignments' } }
BUILT_PAGES.examinations = { Component: assessments, props: { tab: 'examinations' } }

const pageFallback = <Skeleton className="h-64 w-full" />

/** One route per page in the navigation table, guarded by the roles allowed to see it. */
function pageRoute(entry) {
  const built = BUILT_PAGES[entry.key]
  return {
    path: entry.path,
    handle: { title: (role) => titleFor(entry, role), parent: entry.parent },
    element: (
      <RoleRoute roles={entry.roles}>
        {built ? (
          <Suspense fallback={pageFallback}>
            <built.Component key={entry.key} {...built.props} />
          </Suspense>
        ) : (
          <PlaceholderPage pageKey={entry.key} />
        )}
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
