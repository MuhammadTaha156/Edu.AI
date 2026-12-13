import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import * as analyticsApi from '../api/analytics'
import * as authApi from '../api/auth'
import * as recordsApi from '../api/records'
import * as healthApi from '../api/health'
import { getToken } from '../api/tokenStore'
import { apiError, meFixture, renderApp, resetSession } from '../tests/helpers'

vi.mock('../api/auth')
vi.mock('../api/health')
vi.mock('../api/analytics')
vi.mock('../api/records') // the student dashboard's study-hours card

beforeEach(() => {
  vi.resetAllMocks()
  analyticsApi.getOverview.mockRejectedValue(apiError(503, 'SERVICE_UNAVAILABLE', 'not part of these tests'))
  recordsApi.getStudyHours.mockResolvedValue({ items: [], rules: { study_hours_max: 80, study_hours_step: 0.5 } })
  healthApi.getHealth.mockResolvedValue({ status: 'ok' }) // the dev sidebar panel polls /health
  resetSession()
})

const signedInAs = (overrides) => authApi.getMe.mockResolvedValue(meFixture(overrides))
const h1 = (name) => screen.findByRole('heading', { level: 1, name })

describe('route guards with the real session', () => {
  it('sends a signed-out visitor from a protected page to sign-in, without calling the server', async () => {
    const { router } = renderApp('/students')
    expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/login')
    expect(authApi.getMe).not.toHaveBeenCalled()
  })

  it('checks a stored token with the server and shows the dashboard for the server-reported role', async () => {
    signedInAs({ role: 'admin', full_name: 'Dr. Elena Vance' })
    const { router } = renderApp('/', { token: 'stored-token' })
    expect(await h1('Administrator Dashboard')).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/dashboard')
    expect(authApi.getMe).toHaveBeenCalledTimes(1)
  })

  it('shows a loading screen while the session is being checked', async () => {
    let resolve
    authApi.getMe.mockReturnValue(new Promise((r) => (resolve = r)))
    renderApp('/dashboard', { token: 'stored-token' })
    expect(screen.getByRole('status')).toHaveTextContent('Checking your session')
    resolve(meFixture())
    expect(await h1('Teacher Dashboard')).toBeInTheDocument()
  })

  it('an expired or revoked stored token ends the session: token cleared, sign-in shown with an explanation', async () => {
    authApi.getMe.mockRejectedValue(apiError(401, 'UNAUTHENTICATED', 'Authentication required.'))
    renderApp('/dashboard', { token: 'old-token' })
    expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeInTheDocument()
    expect(screen.getByText('Your session has ended')).toBeInTheDocument()
    expect(getToken()).toBeNull()
  })

  it('an unreachable server keeps the token and offers a retry', async () => {
    authApi.getMe.mockRejectedValueOnce(apiError(0, 'NETWORK_ERROR', 'Cannot reach the server.'))
    renderApp('/dashboard', { token: 'good-token' })
    expect(await screen.findByText('Cannot reach the server')).toBeInTheDocument()
    expect(getToken()).toBe('good-token')
    authApi.getMe.mockResolvedValue(meFixture())
    await userEvent.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await h1('Teacher Dashboard')).toBeInTheDocument()
  })

  it('a temporary password forces the change-password page and blocks everything else', async () => {
    signedInAs({ must_change_password: true })
    const { router } = renderApp('/attendance', { token: 't' })
    expect(await screen.findByText('Change your temporary password')).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/change-password')
  })

  it('bounces a signed-in user from the sign-in page to the dashboard', async () => {
    signedInAs({ role: 'student' })
    const { router } = renderApp('/login', { token: 't' })
    expect(await h1('Student Dashboard')).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/dashboard')
  })

  it('does not follow an external redirect target after sign-in', async () => {
    signedInAs()
    const { router } = renderApp('/login', { token: 't', state: { from: '//evil.example/steal' } })
    expect(await h1('Teacher Dashboard')).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/dashboard')
  })

  it('returns to the page that was originally requested after sign-in', async () => {
    authApi.login.mockResolvedValue({ access_token: 'new-token', token_type: 'bearer', expires_in: 3600, user: meFixture({ role: 'teacher' }) })
    const { router } = renderApp('/attendance')
    await userEvent.type(await screen.findByLabelText('Email'), 'meera@institution.edu')
    await userEvent.type(screen.getByLabelText('Password'), 'Sup3rSecret1')
    await userEvent.click(screen.getByRole('button', { name: 'Sign In' }))
    expect(await h1('Attendance Management')).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/attendance')
  })

  it('the 403 page appears for a student on a staff route and for a teacher on an admin route', async () => {
    signedInAs({ role: 'student' })
    const first = renderApp('/students', { token: 't' })
    expect(await screen.findByText('You do not have access to this page')).toBeInTheDocument()
    first.unmount()
    resetSession()
    signedInAs({ role: 'teacher' })
    renderApp('/users', { token: 't' })
    expect(await screen.findByText('You do not have access to this page')).toBeInTheDocument()
  })

  it('shows the full-page 404 for an unknown address', async () => {
    signedInAs({ role: 'admin' })
    renderApp('/definitely-not-a-page', { token: 't' })
    expect(await screen.findByRole('heading', { name: 'Page not found' })).toBeInTheDocument()
  })

  it('email links work even while someone is signed in on the same browser', async () => {
    signedInAs()
    const { router } = renderApp('/reset-password?token=abc-def-ghi-jkl-mno-pqr', { token: 't' })
    expect(await screen.findByRole('heading', { name: 'Choose a new password' })).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/reset-password')
  })
})

describe('navigation comes from the server-reported role', () => {
  const links = () => within(screen.getByRole('navigation', { name: 'Primary' })).getAllByRole('link').map((a) => a.textContent)

  it('administrator: 13 items including Users & Teachers', async () => {
    signedInAs({ role: 'admin' })
    renderApp('/dashboard', { token: 't' })
    await h1('Administrator Dashboard')
    expect(links()).toHaveLength(13)
    expect(links()).toContain('Users & Teachers')
  })

  it('student: only their own areas', async () => {
    signedInAs({ role: 'student' })
    renderApp('/dashboard', { token: 't' })
    await h1('Student Dashboard')
    expect(links()).toEqual(['Dashboard', 'Attendance', 'Assignments', 'Examinations', 'Performance Analytics', 'ML Predictions', 'Interventions', 'Settings'])
  })

  it('teacher: no user management', async () => {
    signedInAs({ role: 'teacher' })
    renderApp('/dashboard', { token: 't' })
    await h1('Teacher Dashboard')
    expect(links()).not.toContain('Users & Teachers')
  })

  it('marks the current page and flags ML pages as pending', async () => {
    signedInAs({ role: 'teacher' })
    renderApp('/predictions', { token: 't' })
    await h1('ML Performance Prediction')
    expect(within(screen.getByRole('navigation', { name: 'Primary' })).getByRole('link', { name: 'ML Predictions' })).toHaveAttribute('aria-current', 'page')
    expect(screen.getByText('Machine learning is pending')).toBeInTheDocument()
  })

  it('collapses the sidebar and remembers the choice', async () => {
    signedInAs({ role: 'admin' })
    renderApp('/dashboard', { token: 't' })
    await h1('Administrator Dashboard')
    await userEvent.click(screen.getByRole('button', { name: 'Collapse sidebar' }))
    expect(localStorage.getItem('eduai.sidebarCollapsed')).toBe('1')
  })

  it('shows the signed-in person, not a placeholder', async () => {
    signedInAs({ role: 'teacher', full_name: 'Meera Nair' })
    renderApp('/dashboard', { token: 't' })
    await h1('Teacher Dashboard')
    expect(screen.getByRole('button', { name: /Meera Nair/ })).toBeInTheDocument()
  })
})

describe('signing out', () => {
  async function openMenuAndSignOut() {
    await userEvent.click(await screen.findByRole('button', { name: /Meera Nair/ }))
    await userEvent.click(screen.getByRole('menuitem', { name: 'Sign Out' }))
  }

  it('revokes the token on the server, clears it here and returns to sign-in', async () => {
    signedInAs()
    authApi.logout.mockResolvedValue()
    const { router } = renderApp('/dashboard', { token: 'live-token' })
    await openMenuAndSignOut()
    expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeInTheDocument()
    expect(authApi.logout).toHaveBeenCalledTimes(1)
    expect(getToken()).toBeNull()
    expect(router.state.location.pathname).toBe('/login')
  })

  it('the next person to sign in starts at their own dashboard, not on the page the last user left', async () => {
    signedInAs()
    authApi.logout.mockResolvedValue()
    const { router } = renderApp('/profile', { token: 'live-token' })
    await openMenuAndSignOut()
    await screen.findByRole('heading', { name: 'Welcome back' })
    expect(router.state.location.state?.from).toBeUndefined()
    authApi.login.mockResolvedValue({ access_token: 'next', token_type: 'bearer', expires_in: 3600, user: meFixture({ role: 'student', full_name: 'Next Person' }) })
    await userEvent.type(screen.getByLabelText('Email'), 'next@institution.edu')
    await userEvent.type(screen.getByLabelText('Password'), 'Sup3rSecret1')
    await userEvent.click(screen.getByRole('button', { name: 'Sign In' }))
    expect(await screen.findByRole('heading', { level: 1, name: 'Student Dashboard' })).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/dashboard')
  })

  it('still signs out here when the server cannot be reached, and says so honestly', async () => {
    signedInAs()
    authApi.logout.mockRejectedValue(apiError(503, 'SERVICE_UNAVAILABLE', 'down'))
    renderApp('/dashboard', { token: 'live-token' })
    await openMenuAndSignOut()
    expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeInTheDocument()
    expect(getToken()).toBeNull()
    expect(await screen.findByText('Signed out on this device')).toBeInTheDocument()
    expect(screen.getByText(/could not confirm the sign-out/)).toBeInTheDocument()
  })

  it('a 401 on any later request ends the session and explains why', async () => {
    signedInAs()
    renderApp('/dashboard', { token: 'live-token' })
    await h1('Teacher Dashboard')
    const { apiClient } = await import('../api/client')
    const original = apiClient.defaults.adapter
    apiClient.defaults.adapter = async (config) => {
      const { AxiosError } = await import('axios')
      throw new AxiosError('x', 'ERR_BAD_REQUEST', config, null, {
        status: 401, config, headers: {}, data: { error: { code: 'UNAUTHENTICATED', message: 'Authentication required.', details: [] } },
      })
    }
    try {
      await apiClient.get('/api/v1/anything').catch(() => {})
      await waitFor(() => expect(screen.getByText('Your session has ended')).toBeInTheDocument())
      expect(getToken()).toBeNull()
      expect(screen.getByRole('heading', { name: 'Welcome back' })).toBeInTheDocument()
    } finally {
      apiClient.defaults.adapter = original
    }
  })
})
