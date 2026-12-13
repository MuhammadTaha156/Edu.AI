import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import * as analyticsApi from '../../api/analytics'
import * as authApi from '../../api/auth'
import * as healthApi from '../../api/health'
import { getToken } from '../../api/tokenStore'
import { apiError, meFixture, renderApp, resetSession } from '../../tests/helpers'
import { passwordChecks, validateConfirm, validateEmail, validateNewPassword, validateStudentId } from './validation'

vi.mock('../../api/auth')
vi.mock('../../api/health')
vi.mock('../../api/analytics')

beforeEach(() => {
  vi.resetAllMocks()
  analyticsApi.getOverview.mockRejectedValue(apiError(503, 'SERVICE_UNAVAILABLE', 'not part of these tests'))
  healthApi.getHealth.mockResolvedValue({ status: 'ok' })
  resetSession()
})

const GOOD = 'Sup3rSecret1'
const TOKEN = 'abcdefghijklmnopqrstuvwxyz0123456789ABCDEFG'
const type = (label, text) => userEvent.type(screen.getByLabelText(label), text)

// ----------------------------------------------------------------------------- validation rules
describe('validation rules', () => {
  it('checks email format', () => {
    expect(validateEmail('')).not.toBe('')
    expect(validateEmail('not-an-email')).not.toBe('')
    expect(validateEmail(' student@institution.edu ')).toBe('')
  })

  it('requires a plausible Student ID without imposing a particular format', () => {
    expect(validateStudentId('')).not.toBe('')
    expect(validateStudentId('a b')).not.toBe('')
    expect(validateStudentId('STU-2025-0101')).toBe('')
    expect(validateStudentId('22CS0418')).toBe('')
  })

  it('enforces the password policy: 8+ characters, a letter and a number, at most 72 bytes', () => {
    expect(validateNewPassword('short1')).not.toBe('')
    expect(validateNewPassword('longpassword')).not.toBe('')
    expect(validateNewPassword('12345678')).not.toBe('')
    expect(validateNewPassword('goodpass1')).toBe('')
    expect(validateNewPassword('a1' + 'x'.repeat(71))).not.toBe('')
    expect(validateNewPassword('a1' + 'x'.repeat(70))).toBe('')
    expect(passwordChecks('abc')).toEqual({ length: false, letter: true, number: false })
  })

  it('requires the confirmation to match', () => {
    expect(validateConfirm('goodpass1', 'goodpass2')).toBe('The passwords do not match.')
    expect(validateConfirm('goodpass1', 'goodpass1')).toBe('')
  })
})

// ----------------------------------------------------------------------------- sign in
describe('sign in', () => {
  it('shows field errors instead of calling the server with an empty form', async () => {
    renderApp('/login')
    await userEvent.click(await screen.findByRole('button', { name: 'Sign In' }))
    expect(await screen.findByText('Enter your email address.')).toBeInTheDocument()
    expect(screen.getByText('Enter your password.')).toBeInTheDocument()
    expect(authApi.login).not.toHaveBeenCalled()
  })

  async function signIn({ remember = false } = {}) {
    authApi.login.mockResolvedValue({ access_token: 'tok-1', token_type: 'bearer', expires_in: 3600, user: meFixture() })
    renderApp('/login')
    await userEvent.type(await screen.findByLabelText('Email'), '  meera@institution.edu ')
    await userEvent.type(screen.getByLabelText('Password'), GOOD)
    if (remember) await userEvent.click(screen.getByLabelText('Remember me on this device'))
    await userEvent.click(screen.getByRole('button', { name: 'Sign In' }))
    await screen.findByRole('heading', { level: 1, name: 'Teacher Dashboard' })
  }

  it('sends the trimmed email and password, then stores the token for this tab only', async () => {
    await signIn()
    expect(authApi.login).toHaveBeenCalledWith({ email: 'meera@institution.edu', password: GOOD })
    expect(sessionStorage.getItem('eduai.accessToken')).toBe('tok-1')
    expect(localStorage.getItem('eduai.accessToken')).toBeNull()
  })

  it('"Remember me" keeps the token across browser restarts instead', async () => {
    await signIn({ remember: true })
    expect(localStorage.getItem('eduai.accessToken')).toBe('tok-1')
    expect(sessionStorage.getItem('eduai.accessToken')).toBeNull()
  })

  it('does not put the password anywhere in storage', async () => {
    await signIn({ remember: true })
    expect(JSON.stringify({ ...localStorage, ...sessionStorage })).not.toContain(GOOD)
  })

  it('shows the server message and stores nothing when the credentials are wrong', async () => {
    authApi.login.mockRejectedValue(apiError(401, 'INVALID_CREDENTIALS', 'Invalid email or password, or too many attempts. Try again later.'))
    renderApp('/login')
    await userEvent.type(await screen.findByLabelText('Email'), 'meera@institution.edu')
    await userEvent.type(screen.getByLabelText('Password'), 'WrongPass1')
    await userEvent.click(screen.getByRole('button', { name: 'Sign In' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Invalid email or password')
    expect(getToken()).toBeNull()
    expect(screen.getByRole('button', { name: 'Sign In' })).toBeEnabled()
  })

  it('explains an unverified account and links to registration', async () => {
    authApi.login.mockRejectedValue(apiError(403, 'EMAIL_NOT_VERIFIED', 'Verify your email address first using the link we sent you.'))
    renderApp('/login')
    await userEvent.type(await screen.findByLabelText('Email'), 'student@institution.edu')
    await userEvent.type(screen.getByLabelText('Password'), GOOD)
    await userEvent.click(screen.getByRole('button', { name: 'Sign In' }))
    expect(await screen.findByText('Verify your email first')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Register again' })).toHaveAttribute('href', '/register')
  })

  it.each([
    ['ACCOUNT_INACTIVE', 'Account not active', 'This account is not active. Contact your administrator.'],
    ['TEMPORARY_PASSWORD_EXPIRED', 'Temporary password expired', 'The temporary password has expired. Ask an administrator for a new one.'],
  ])('shows a clear message for %s', async (code, title, message) => {
    authApi.login.mockRejectedValue(apiError(403, code, message))
    renderApp('/login')
    await userEvent.type(await screen.findByLabelText('Email'), 'x@institution.edu')
    await userEvent.type(screen.getByLabelText('Password'), GOOD)
    await userEvent.click(screen.getByRole('button', { name: 'Sign In' }))
    expect(await screen.findByText(title)).toBeInTheDocument()
    expect(screen.getByText(message)).toBeInTheDocument()
  })

  it('turns rate limiting and outages into plain advice', async () => {
    authApi.login.mockRejectedValue(apiError(429, 'RATE_LIMITED', 'Too many requests. Try again later.'))
    renderApp('/login')
    await userEvent.type(await screen.findByLabelText('Email'), 'x@institution.edu')
    await userEvent.type(screen.getByLabelText('Password'), GOOD)
    await userEvent.click(screen.getByRole('button', { name: 'Sign In' }))
    expect(await screen.findByText(/Wait a few minutes/)).toBeInTheDocument()
  })

  it('links to password reset and toggles password visibility', async () => {
    renderApp('/login')
    expect(await screen.findByRole('link', { name: 'Forgot password?' })).toHaveAttribute('href', '/forgot-password')
    const field = screen.getByLabelText('Password')
    expect(field).toHaveAttribute('type', 'password')
    await userEvent.click(screen.getByRole('button', { name: 'Show password' }))
    expect(field).toHaveAttribute('type', 'text')
  })
})

// ----------------------------------------------------------------------------- student registration (D-01)
describe('student registration', () => {
  async function openRegister() {
    renderApp('/register')
    await screen.findByLabelText('Student ID')
  }

  it('asks for Student ID and registered email and offers no role choice', async () => {
    await openRegister()
    expect(screen.getByLabelText('Registered email')).toBeInTheDocument()
    expect(screen.queryByLabelText(/^role$/i)).not.toBeInTheDocument()
    expect(screen.getByText(/created by an administrator/i)).toBeInTheDocument()
  })

  it('validates before calling the server', async () => {
    await openRegister()
    await type('Student ID', 'STU-2025-0101')
    await type('Registered email', 'student@institution.edu')
    await type('Password', GOOD)
    await type('Confirm password', 'Different1')
    await userEvent.click(screen.getByRole('button', { name: 'Create Account' }))
    expect(await screen.findByText('The passwords do not match.')).toBeInTheDocument()
    expect(authApi.register).not.toHaveBeenCalled()
  })

  async function submitValid() {
    await openRegister()
    await type('Student ID', ' STU-2025-0101 ')
    await type('Registered email', 'student@institution.edu')
    await type('Password', GOOD)
    await type('Confirm password', GOOD)
    await userEvent.click(screen.getByRole('button', { name: 'Create Account' }))
  }

  it('sends exactly the three fields the server accepts, with no role', async () => {
    authApi.register.mockResolvedValue({ message: 'If the details match a student record, a verification link will be sent to the registered email address.', email_delivery: 'smtp' })
    await submitValid()
    await screen.findByRole('heading', { name: 'Check your email' })
    expect(authApi.register).toHaveBeenCalledWith({ studentCode: 'STU-2025-0101', email: 'student@institution.edu', password: GOOD })
  })

  it('shows the server wording, conditional, and never claims an email was sent or the details were right', async () => {
    authApi.register.mockResolvedValue({ message: 'If the details match a student record, a verification link will be sent to the registered email address.', email_delivery: 'smtp' })
    await submitValid()
    await screen.findByRole('heading', { name: 'Check your email' })
    expect(screen.getByText(/If the details match a student record/)).toBeInTheDocument()
    const text = document.body.textContent
    expect(text).not.toMatch(/has been sent|was sent|we sent you|account created|registered successfully/i)
  })

  it('warns plainly that nothing was delivered when the server uses the log-only email provider', async () => {
    authApi.register.mockResolvedValue({ message: 'If the details match a student record, a verification link will be sent to the registered email address.', email_delivery: 'log_only' })
    await submitValid()
    expect(await screen.findByText('Email delivery is not connected yet')).toBeInTheDocument()
    expect(screen.getByText(/no email has been delivered/i)).toBeInTheDocument()
  })

  it('does not show the log-only warning when email is really delivered', async () => {
    authApi.register.mockResolvedValue({ message: 'If the details match...', email_delivery: 'smtp' })
    await submitValid()
    await screen.findByRole('heading', { name: 'Check your email' })
    expect(screen.queryByText('Email delivery is not connected yet')).not.toBeInTheDocument()
  })

  it('maps server validation errors to the right fields', async () => {
    authApi.register.mockRejectedValue(apiError(422, 'VALIDATION_ERROR', 'invalid', [{ field: 'student_code', message: 'Bad Student ID.' }]))
    await submitValid()
    expect(await screen.findByText('Bad Student ID.')).toBeInTheDocument()
  })

  it('reports rate limiting without losing what the user typed', async () => {
    authApi.register.mockRejectedValue(apiError(429, 'RATE_LIMITED', 'Too many requests.'))
    await submitValid()
    expect(await screen.findByText(/Wait a few minutes/)).toBeInTheDocument()
    expect(screen.getByLabelText('Student ID')).toHaveValue(' STU-2025-0101 ')
  })
})

// ----------------------------------------------------------------------------- verify email
describe('verify email', () => {
  it('explains a missing or unusable link', async () => {
    renderApp('/verify-email')
    expect(await screen.findByRole('heading', { name: 'This link is not valid' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Register again' })).toHaveAttribute('href', '/register')
  })

  it('requires the password before calling the server', async () => {
    renderApp(`/verify-email?token=${TOKEN}`)
    await userEvent.click(await screen.findByRole('button', { name: 'Verify account' }))
    expect(await screen.findByText('Enter the password you chose when you registered.')).toBeInTheDocument()
    expect(authApi.verifyEmail).not.toHaveBeenCalled()
  })

  it('sends the token and the password, then confirms and offers sign-in', async () => {
    authApi.verifyEmail.mockResolvedValue()
    renderApp(`/verify-email?token=${TOKEN}`)
    await type('Password', GOOD)
    await userEvent.click(await screen.findByRole('button', { name: 'Verify account' }))
    expect(await screen.findByRole('heading', { name: 'Account verified' })).toBeInTheDocument()
    expect(authApi.verifyEmail).toHaveBeenCalledWith({ token: TOKEN, password: GOOD })
    expect(screen.getByRole('link', { name: 'Go to sign in' })).toHaveAttribute('href', '/login')
  })

  it('keeps the form open with an inline message for a wrong password', async () => {
    authApi.verifyEmail.mockRejectedValue(apiError(400, 'WRONG_PASSWORD', 'That is not the password used when registering.'))
    renderApp(`/verify-email?token=${TOKEN}`)
    await type('Password', 'Wrong1pass')
    await userEvent.click(await screen.findByRole('button', { name: 'Verify account' }))
    expect(await screen.findByText('That is not the password used when registering.')).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Account verified' })).not.toBeInTheDocument()
  })

  it('switches to the invalid-link screen when the server rejects the token', async () => {
    authApi.verifyEmail.mockRejectedValue(apiError(400, 'INVALID_TOKEN', 'This link is invalid or has expired.'))
    renderApp(`/verify-email?token=${TOKEN}`)
    await type('Password', GOOD)
    await userEvent.click(await screen.findByRole('button', { name: 'Verify account' }))
    expect(await screen.findByRole('heading', { name: 'This link is not valid' })).toBeInTheDocument()
  })
})

// ----------------------------------------------------------------------------- forgot / reset
describe('forgot and reset password', () => {
  it('shows the server confirmation, which is the same for every address', async () => {
    authApi.forgotPassword.mockResolvedValue({ message: 'If an account exists for that email address, a password reset link will be sent to it.', email_delivery: 'smtp' })
    renderApp('/forgot-password')
    await type('Email', 'anyone@institution.edu')
    await userEvent.click(await screen.findByRole('button', { name: 'Send reset link' }))
    expect(await screen.findByText(/If an account exists for that email address/)).toBeInTheDocument()
    expect(authApi.forgotPassword).toHaveBeenCalledWith({ email: 'anyone@institution.edu' })
    expect(document.body.textContent).not.toMatch(/has been sent|was sent/i)
  })

  it('warns when the server is in log-only mode', async () => {
    authApi.forgotPassword.mockResolvedValue({ message: 'If an account exists...', email_delivery: 'log_only' })
    renderApp('/forgot-password')
    await type('Email', 'anyone@institution.edu')
    await userEvent.click(await screen.findByRole('button', { name: 'Send reset link' }))
    expect(await screen.findByText('Email delivery is not connected yet')).toBeInTheDocument()
  })

  it('validates the email first', async () => {
    renderApp('/forgot-password')
    await userEvent.click(await screen.findByRole('button', { name: 'Send reset link' }))
    expect(await screen.findByText('Enter your email address.')).toBeInTheDocument()
    expect(authApi.forgotPassword).not.toHaveBeenCalled()
  })

  it('reset: explains a link with no token', async () => {
    renderApp('/reset-password')
    expect(await screen.findByRole('heading', { name: 'This link is not valid' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Request a new link' })).toHaveAttribute('href', '/forgot-password')
  })

  it('reset: enforces the policy locally and sends token + new password', async () => {
    authApi.resetPassword.mockResolvedValue()
    renderApp(`/reset-password?token=${TOKEN}`)
    await type('New password', 'weak')
    await type('Confirm new password', 'weak')
    await userEvent.click(await screen.findByRole('button', { name: 'Save new password' }))
    expect(await screen.findByText('Use at least 8 characters with a letter and a number.')).toBeInTheDocument()
    expect(authApi.resetPassword).not.toHaveBeenCalled()

    await userEvent.clear(screen.getByLabelText('New password'))
    await userEvent.clear(screen.getByLabelText('Confirm new password'))
    await type('New password', 'Br4ndNewPass')
    await type('Confirm new password', 'Br4ndNewPass')
    await userEvent.click(screen.getByRole('button', { name: 'Save new password' }))
    expect(await screen.findByRole('heading', { name: 'Password changed' })).toBeInTheDocument()
    expect(authApi.resetPassword).toHaveBeenCalledWith({ token: TOKEN, newPassword: 'Br4ndNewPass' })
  })

  it('reset: an expired or used link leads to the "request a new link" screen', async () => {
    authApi.resetPassword.mockRejectedValue(apiError(400, 'INVALID_TOKEN', 'This link is invalid or has expired.'))
    renderApp(`/reset-password?token=${TOKEN}`)
    await type('New password', 'Br4ndNewPass')
    await type('Confirm new password', 'Br4ndNewPass')
    await userEvent.click(await screen.findByRole('button', { name: 'Save new password' }))
    expect(await screen.findByRole('heading', { name: 'This link is not valid' })).toBeInTheDocument()
  })
})

// ----------------------------------------------------------------------------- change password and profile
describe('change password', () => {
  const open = async (me = {}) => {
    authApi.getMe.mockResolvedValue(meFixture(me))
    renderApp('/change-password', { token: 'live' })
    await screen.findByRole('form', { name: 'Change password' })
  }

  it('checks the new password locally', async () => {
    await open()
    await type('Current password', GOOD)
    await type('New password', 'Br4ndNewPass')
    await type('Confirm new password', 'Different1')
    await userEvent.click(screen.getByRole('button', { name: 'Change password' }))
    expect(await screen.findByText('The passwords do not match.')).toBeInTheDocument()
    expect(authApi.changePassword).not.toHaveBeenCalled()
  })

  it('shows the server message inline for a wrong current password', async () => {
    await open()
    authApi.changePassword.mockRejectedValue(apiError(400, 'WRONG_PASSWORD', 'The current password is not correct.'))
    await type('Current password', 'Wr0ngPassword')
    await type('New password', 'Br4ndNewPass')
    await type('Confirm new password', 'Br4ndNewPass')
    await userEvent.click(screen.getByRole('button', { name: 'Change password' }))
    expect(await screen.findByText('The current password is not correct.')).toBeInTheDocument()
  })

  it('switches to the new token the server returns and goes to the dashboard', async () => {
    await open()
    authApi.changePassword.mockResolvedValue({ access_token: 'brand-new-token', token_type: 'bearer', expires_in: 3600 })
    await type('Current password', GOOD)
    await type('New password', 'Br4ndNewPass')
    await type('Confirm new password', 'Br4ndNewPass')
    await userEvent.click(screen.getByRole('button', { name: 'Change password' }))
    expect(await screen.findByRole('heading', { level: 1, name: 'Teacher Dashboard' })).toBeInTheDocument()
    expect(authApi.changePassword).toHaveBeenCalledWith({ currentPassword: GOOD, newPassword: 'Br4ndNewPass' })
    expect(getToken()).toBe('brand-new-token')
    expect(await screen.findByText('Password changed')).toBeInTheDocument()
  })

  it('a user with a temporary password sees why they are here, and leaves once changed', async () => {
    authApi.getMe.mockResolvedValueOnce(meFixture({ must_change_password: true }))
    renderApp('/dashboard', { token: 'temp-session' })
    expect(await screen.findByText('Change your temporary password')).toBeInTheDocument()
    expect(screen.getByLabelText('Temporary password')).toBeInTheDocument()
    authApi.changePassword.mockResolvedValue({ access_token: 'after-change', token_type: 'bearer', expires_in: 3600 })
    authApi.getMe.mockResolvedValue(meFixture({ must_change_password: false }))
    await type('Temporary password', 'Temp0rary9')
    await type('New password', 'Br4ndNewPass')
    await type('Confirm new password', 'Br4ndNewPass')
    await userEvent.click(screen.getByRole('button', { name: 'Change password' }))
    expect(await screen.findByRole('heading', { level: 1, name: 'Teacher Dashboard' })).toBeInTheDocument()
  })
})

describe('profile', () => {
  it('shows the account, keeps email and role read-only, and saves name and phone', async () => {
    authApi.getMe.mockResolvedValue(meFixture({ role: 'student', student_code: 'STU-2025-0101', phone: '123' }))
    authApi.updateProfile.mockResolvedValue(meFixture())
    renderApp('/profile', { token: 'live' })
    const form = await screen.findByRole('form', { name: 'Profile' })
    expect(within(form).getByLabelText('Email')).toBeDisabled()
    expect(within(form).getByText('STU-2025-0101')).toBeInTheDocument()
    const name = within(form).getByLabelText('Full name')
    await userEvent.clear(name)
    await userEvent.type(name, '  Meera K. Nair ')
    await userEvent.click(within(form).getByRole('button', { name: 'Save changes' }))
    expect(await screen.findByText('Profile saved')).toBeInTheDocument()
    expect(authApi.updateProfile).toHaveBeenCalledWith({ fullName: 'Meera K. Nair', phone: '123' })
  })

  it('rejects an invalid phone number locally', async () => {
    authApi.getMe.mockResolvedValue(meFixture())
    renderApp('/profile', { token: 'live' })
    const form = await screen.findByRole('form', { name: 'Profile' })
    await userEvent.type(within(form).getByLabelText('Phone'), 'call me')
    await userEvent.click(within(form).getByRole('button', { name: 'Save changes' }))
    expect(await screen.findByText(/digits, spaces/)).toBeInTheDocument()
    expect(authApi.updateProfile).not.toHaveBeenCalled()
  })
})
