import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter, RouterProvider } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'
import { routes } from '../../app/router'
import AuthProvider from './AuthProvider'
import {
  passwordChecks, validateConfirm, validateEmail, validateNewPassword, validateStudentId,
} from './validation'

vi.mock('../../api/health', () => ({ getHealth: vi.fn().mockResolvedValue({ status: 'ok' }) }))

function renderAt(path) {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  render(
    <AuthProvider initialRole={null}>
      <RouterProvider router={router} />
    </AuthProvider>,
  )
  return router
}

describe('validation rules', () => {
  it('checks email format', () => {
    expect(validateEmail('')).not.toBe('')
    expect(validateEmail('not-an-email')).not.toBe('')
    expect(validateEmail(' student@institution.edu ')).toBe('')
  })

  it('requires a Student ID in a plausible format, with no format imposed beyond that', () => {
    expect(validateStudentId('')).not.toBe('')
    expect(validateStudentId('a b')).not.toBe('')
    expect(validateStudentId('STU-2025-0101')).toBe('')
    expect(validateStudentId('22CS0418')).toBe('')
  })

  it('enforces the password policy: 8+ characters, a letter and a number', () => {
    expect(validateNewPassword('short1')).not.toBe('')
    expect(validateNewPassword('longpassword')).not.toBe('')
    expect(validateNewPassword('12345678')).not.toBe('')
    expect(validateNewPassword('goodpass1')).toBe('')
    expect(passwordChecks('abc')).toEqual({ length: false, letter: true, number: false })
  })

  it('rejects passwords over 72 bytes (bcrypt limit)', () => {
    expect(validateNewPassword('a1' + 'x'.repeat(71))).not.toBe('')
    expect(validateNewPassword('a1' + 'x'.repeat(70))).toBe('')
  })

  it('requires the confirmation to match', () => {
    expect(validateConfirm('goodpass1', 'goodpass2')).toBe('The passwords do not match.')
    expect(validateConfirm('goodpass1', 'goodpass1')).toBe('')
  })
})

describe('sign-in and register screens', () => {
  it('shows the sign-in form first with a link to password reset', async () => {
    renderAt('/login')
    expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeInTheDocument()
    expect(screen.getByRole('tab', { name: 'Sign In' })).toHaveAttribute('aria-selected', 'true')
    expect(screen.getByRole('link', { name: 'Forgot password?' })).toHaveAttribute('href', '/forgot-password')
  })

  it('shows field errors instead of submitting an empty sign-in form', async () => {
    renderAt('/login')
    await userEvent.click(await screen.findByRole('button', { name: 'Sign In', hidden: false }))
    expect(await screen.findByText('Enter your email address.')).toBeInTheDocument()
    expect(screen.getByText('Enter your password.')).toBeInTheDocument()
  })

  it('states that a valid sign-in is only a preview until Phase 3', async () => {
    renderAt('/login')
    await userEvent.type(await screen.findByLabelText('Email'), 'a@b.edu')
    await userEvent.type(screen.getByLabelText('Password'), 'whatever1')
    await userEvent.click(screen.getByRole('button', { name: 'Sign In' }))
    expect(await screen.findByText(/static preview/i)).toBeInTheDocument()
  })

  it('switches to Register and offers Student ID and registered email, with no role selector', async () => {
    renderAt('/login')
    await userEvent.click(await screen.findByRole('tab', { name: 'Register' }))
    expect(await screen.findByLabelText('Student ID')).toBeInTheDocument()
    expect(screen.getByLabelText('Registered email')).toBeInTheDocument()
    expect(screen.queryByLabelText(/^role$/i)).not.toBeInTheDocument()
    expect(screen.queryByText('Teacher', { selector: 'option' })).not.toBeInTheDocument()
    expect(screen.getByText(/created by an administrator/i)).toBeInTheDocument()
  })

  it('reports a password mismatch on the register form', async () => {
    renderAt('/register')
    await userEvent.type(await screen.findByLabelText('Student ID'), 'STU-2025-0101')
    await userEvent.type(screen.getByLabelText('Registered email'), 'student@institution.edu')
    await userEvent.type(screen.getByLabelText('Password'), 'goodpass1')
    await userEvent.type(screen.getByLabelText('Confirm password'), 'different1')
    await userEvent.click(screen.getByRole('button', { name: 'Create Account' }))
    expect(await screen.findByText('The passwords do not match.')).toBeInTheDocument()
  })

  it('toggles password visibility', async () => {
    renderAt('/login')
    const field = await screen.findByLabelText('Password')
    expect(field).toHaveAttribute('type', 'password')
    await userEvent.click(screen.getByRole('button', { name: 'Show password' }))
    expect(field).toHaveAttribute('type', 'text')
    expect(screen.getByRole('button', { name: 'Hide password' })).toHaveAttribute('aria-pressed', 'true')
  })
})

describe('forgot and reset password', () => {
  it('gives the same confirmation wording for any valid email', async () => {
    renderAt('/forgot-password')
    await userEvent.type(await screen.findByLabelText('Email'), 'anyone@institution.edu')
    await userEvent.click(screen.getByRole('button', { name: 'Send reset link' }))
    expect(await screen.findByText(/If an account exists for that address/)).toBeInTheDocument()
  })

  it('explains an invalid reset link when there is no token', async () => {
    renderAt('/reset-password')
    expect(await screen.findByRole('heading', { name: 'This link is not valid' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Request a new link' })).toHaveAttribute('href', '/forgot-password')
  })

  it('shows the new-password form when a token is present', async () => {
    renderAt('/reset-password?token=abc')
    expect(await screen.findByRole('heading', { name: 'Choose a new password' })).toBeInTheDocument()
    await userEvent.type(screen.getByLabelText('New password'), 'weak')
    await userEvent.click(screen.getByRole('button', { name: 'Save new password' }))
    expect(await screen.findByText('Use at least 8 characters with a letter and a number.')).toBeInTheDocument()
  })
})
