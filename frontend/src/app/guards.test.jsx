import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter, RouterProvider } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import ToastProvider from '../components/ui/ToastProvider'
import AuthProvider from '../features/auth/AuthProvider'
import { routes } from './router'

// The sidebar's dev panel polls GET /health. Keep tests off the network.
vi.mock('../api/health', () => ({ getHealth: vi.fn().mockResolvedValue({ status: 'ok' }) }))

function renderApp(path, role) {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  render(
    <AuthProvider initialRole={role}>
      <ToastProvider>
        <RouterProvider router={router} />
      </ToastProvider>
    </AuthProvider>,
  )
  return router
}

beforeEach(() => {
  sessionStorage.clear()
  localStorage.clear()
})

describe('route guards', () => {
  it('sends a signed-out visitor from a protected page to sign-in', async () => {
    const router = renderApp('/students', null)
    expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/login')
  })

  it('redirects "/" to sign-in when signed out and to the dashboard when signed in', async () => {
    const out = renderApp('/', null)
    expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeInTheDocument()
    expect(out.state.location.pathname).toBe('/login')
  })

  it('redirects "/" to the dashboard for a signed-in role', async () => {
    const router = renderApp('/', 'admin')
    expect(await screen.findByRole('heading', { level: 1, name: 'Administrator Dashboard' })).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/dashboard')
  })

  it('bounces a signed-in user away from the sign-in page', async () => {
    const router = renderApp('/login', 'teacher')
    expect(await screen.findByRole('heading', { level: 1, name: 'Teacher Dashboard' })).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/dashboard')
  })

  it('shows the 403 page when a student opens a staff-only route', async () => {
    renderApp('/students', 'student')
    expect(await screen.findByText('You do not have access to this page')).toBeInTheDocument()
  })

  it('shows the 403 page when a teacher opens the admin-only users route', async () => {
    renderApp('/users', 'teacher')
    expect(await screen.findByText('You do not have access to this page')).toBeInTheDocument()
  })

  it('lets staff open the student directory placeholder', async () => {
    renderApp('/students', 'teacher')
    expect(await screen.findByRole('heading', { level: 1, name: 'Student Directory' })).toBeInTheDocument()
    expect(screen.getByText('Planned: Phase 5')).toBeInTheDocument()
  })

  it('shows the full-page 404 for an unknown address', async () => {
    renderApp('/definitely-not-a-page', 'admin')
    expect(await screen.findByRole('heading', { name: 'Page not found' })).toBeInTheDocument()
  })
})

describe('app shell navigation per role', () => {
  const navLabels = () => within(screen.getByRole('navigation', { name: 'Primary' })).getAllByRole('link').map((a) => a.textContent)

  it('shows the 13 admin items', async () => {
    renderApp('/dashboard', 'admin')
    await screen.findByRole('heading', { level: 1, name: 'Administrator Dashboard' })
    expect(navLabels()).toHaveLength(13)
    expect(navLabels()).toContain('Users & Teachers')
  })

  it('shows only the student items, with no staff areas', async () => {
    renderApp('/dashboard', 'student')
    await screen.findByRole('heading', { level: 1, name: 'Student Dashboard' })
    expect(navLabels()).toEqual([
      'Dashboard', 'Attendance', 'Assignments', 'Examinations', 'Performance Analytics', 'ML Predictions', 'Interventions', 'Settings',
    ])
  })

  it('marks the current page in the sidebar', async () => {
    renderApp('/attendance', 'teacher')
    await screen.findByRole('heading', { level: 1, name: 'Attendance Management' })
    const current = within(screen.getByRole('navigation', { name: 'Primary' })).getByRole('link', { name: 'Attendance' })
    expect(current).toHaveAttribute('aria-current', 'page')
  })

  it('flags ML pages as pending instead of showing a prediction', async () => {
    renderApp('/predictions', 'teacher')
    expect(await screen.findByText('Machine learning is pending')).toBeInTheDocument()
  })

  it('collapses and expands the sidebar and remembers the choice', async () => {
    renderApp('/dashboard', 'admin')
    await screen.findByRole('heading', { level: 1, name: 'Administrator Dashboard' })
    await userEvent.click(screen.getByRole('button', { name: 'Collapse sidebar' }))
    expect(localStorage.getItem('eduai.sidebarCollapsed')).toBe('1')
    expect(screen.getAllByRole('button', { name: 'Expand sidebar' }).length).toBeGreaterThan(0)
  })

  it('signs out from the user menu and returns to sign-in', async () => {
    const router = renderApp('/dashboard', 'student')
    await screen.findByRole('heading', { level: 1, name: 'Student Dashboard' })
    await userEvent.click(screen.getByRole('button', { name: /Preview user/ }))
    await userEvent.click(screen.getByRole('menuitem', { name: 'Sign Out' }))
    expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/login')
  })
})
