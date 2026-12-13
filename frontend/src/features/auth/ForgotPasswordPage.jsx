import { useState } from 'react'
import { Link } from 'react-router-dom'
import Button from '../../components/ui/Button'
import Icon from '../../components/ui/Icon'
import Input from '../../components/ui/Input'
import Notice from '../../components/ui/Notice'
import { AUTH_PREVIEW_NOTICE } from '../../lib/constants'
import AuthLayout from './AuthLayout'
import { validateEmail } from './validation'

/**
 * Forgot password (PRD FR-01). Not in the Stitch export: composed from the existing form components.
 * The confirmation wording is the same whether or not an account exists (no account enumeration).
 */
export default function ForgotPasswordPage() {
  const [email, setEmail] = useState('')
  const [error, setError] = useState('')
  const [done, setDone] = useState(false)

  function onSubmit(event) {
    event.preventDefault()
    const message = validateEmail(email)
    setError(message)
    setDone(!message)
  }

  return (
    <AuthLayout>
      <Link to="/login" className="mb-space-md inline-flex items-center gap-space-xs text-label-md text-primary hover:underline">
        <Icon name="arrow_back" size={16} />
        Back to sign in
      </Link>

      <form noValidate onSubmit={onSubmit} aria-labelledby="forgot-heading" className="space-y-space-md">
        <div className="space-y-space-xs">
          <h2 id="forgot-heading" className="text-headline-sm text-on-surface">
            Reset your password
          </h2>
          <p className="text-body-sm text-on-surface-variant">
            Enter the email address on your account. If it matches an account, we will send a reset link that works once and expires in 30 minutes.
          </p>
        </div>

        <Input
          label="Email"
          type="email"
          autoComplete="email"
          placeholder="name@institution.edu"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          error={error}
        />

        <Button type="submit" fullWidth>
          Send reset link
        </Button>

        {done ? (
          <>
            <Notice tone="success" title="Check your email">
              If an account exists for that address, a reset link is on its way.
            </Notice>
            <Notice tone="info">{AUTH_PREVIEW_NOTICE} No email is sent yet.</Notice>
          </>
        ) : null}
      </form>
    </AuthLayout>
  )
}
