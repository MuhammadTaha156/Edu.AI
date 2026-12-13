import { render } from '@testing-library/react'
import { createMemoryRouter, RouterProvider } from 'react-router-dom'
import { clearToken, setToken } from '../api/tokenStore'
import { routes } from '../app/router'
import ToastProvider from '../components/ui/ToastProvider'
import AuthProvider from '../features/auth/AuthProvider'
import { ApiError } from '../api/client'

/** A backend user as GET /auth/me returns it. */
export function meFixture(overrides = {}) {
  return {
    id: '665f1c2e8f1b2a3c4d5e6f70',
    full_name: 'Meera Nair',
    email: 'meera@institution.edu',
    role: 'teacher',
    account_status: 'active',
    must_change_password: false,
    phone: null,
    teacher_profile: null,
    student_id: null,
    student_code: null,
    ...overrides,
  }
}

export function apiError(status, code, message = 'Request failed.', details = []) {
  return new ApiError({ status, code, message, details })
}

/** Reset browser storage and the in-memory token between tests. */
export function resetSession() {
  clearToken()
  sessionStorage.clear()
  localStorage.clear()
}

/**
 * Render the real app (router, auth provider, toasts). Only the network layer (api/auth.js) is mocked by the test file.
 * Pass `token` to start with a stored session, as after a page reload.
 */
export function renderApp(path, { token, state } = {}) {
  if (token) setToken(token)
  const entry = state ? { pathname: path, state } : path
  const router = createMemoryRouter(routes, { initialEntries: [entry] })
  const view = render(
    <AuthProvider>
      <ToastProvider>
        <RouterProvider router={router} />
      </ToastProvider>
    </AuthProvider>,
  )
  return { router, ...view }
}
