import { useState } from 'react'
import { Link } from 'react-router-dom'
import * as authApi from '../../api/auth'
import Button from '../../components/ui/Button'
import Icon from '../../components/ui/Icon'
import Input from '../../components/ui/Input'
import Notice from '../../components/ui/Notice'
import { friendlyError } from '../../lib/errors'
import AuthLayout from './AuthLayout'
import EmailDeliveryNotice from './EmailDeliveryNotice'
import { validateEmail } from './validation'

/**
 * Forgot password (PRD FR-01). Not in the Stitch export: composed from the existing form components.
 * The server answers the same way for every address, so the confirmation is conditional ("If an account exists...").
 */
export default function ForgotPasswordPage() {
  const [email, setEmail] = useState('')
  const [error, setError] = useState('')
  const [failure, setFailure] = useState('')
  const [busy, setBusy] = useState(false)
  const [done, setDone] = useState(null)

  async function onSubmit(event) {
    event.preventDefault()
    const message = validateEmail(email)
    setError(message)
    setFailure('')
    if (message) return
    setBusy(true)
    try {
      setDone(await authApi.forgotPassword({ email: email.trim() }))
    } catch (err) {
      setFailure(friendlyError(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthLayout>
      <Link to="/login" className="mb-space-md inline-flex items-center gap-space-xs text-label-md text-primary hover:underline">
        <Icon name="arrow_back" size={16} />
        Back to sign in
      </Link>

      {done ? (
        <div className="space-y-space-md" aria-live="polite">
          <h2 className="text-headline-sm text-on-surface">Check your email</h2>
          <p className="text-body-md text-on-surface-variant">{done.message}</p>
          <p className="text-body-sm text-on-surface-variant">The link works once and expires in 30 minutes.</p>
          <EmailDeliveryNotice delivery={done.email_delivery} />
        </div>
      ) : (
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
          {failure ? <Notice tone="error">{failure}</Notice> : null}
          <Button type="submit" fullWidth loading={busy}>
            Send reset link
          </Button>
        </form>
      )}
    </AuthLayout>
  )
}
