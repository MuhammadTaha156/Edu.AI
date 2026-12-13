import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import * as authApi from '../../api/auth'
import Button from '../../components/ui/Button'
import Notice from '../../components/ui/Notice'
import PasswordInput from '../../components/ui/PasswordInput'
import { friendlyError } from '../../lib/errors'
import AuthLayout from './AuthLayout'

/**
 * Email verification (decision D-01). The emailed link carries ?token=... and the student also enters the password
 * they chose at registration. Why the password: a Student ID and an email address are not secret, so someone else could
 * register with them and pick a password. Requiring that password here means only a person who owns the mailbox AND
 * knows the password can activate the account.
 */
export default function VerifyEmailPage() {
  const [params] = useSearchParams()
  const token = params.get('token')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [failure, setFailure] = useState(null)
  const [busy, setBusy] = useState(false)
  const [done, setDone] = useState(false)

  async function onSubmit(event) {
    event.preventDefault()
    setFailure(null)
    if (!password) {
      setError('Enter the password you chose when you registered.')
      return
    }
    setError('')
    setBusy(true)
    try {
      await authApi.verifyEmail({ token, password })
      setDone(true)
    } catch (err) {
      if (err.code === 'WRONG_PASSWORD') setError(err.message)
      else setFailure({ code: err.code, message: friendlyError(err) })
    } finally {
      setBusy(false)
    }
  }

  if (!token || failure?.code === 'INVALID_TOKEN') {
    return (
      <AuthLayout>
        <div className="space-y-space-md">
          <h2 className="text-headline-sm text-on-surface">This link is not valid</h2>
          <Notice tone="warning">
            The verification link is missing, already used, or has expired. Register again to get a new link.
          </Notice>
          <Button as={Link} to="/register" fullWidth>
            Register again
          </Button>
        </div>
      </AuthLayout>
    )
  }

  if (done) {
    return (
      <AuthLayout>
        <div className="space-y-space-md" aria-live="polite">
          <h2 className="text-headline-sm text-on-surface">Account verified</h2>
          <Notice tone="success">Your email is verified and your account is active. You can sign in now.</Notice>
          <Button as={Link} to="/login" fullWidth>
            Go to sign in
          </Button>
        </div>
      </AuthLayout>
    )
  }

  return (
    <AuthLayout>
      <form noValidate onSubmit={onSubmit} aria-labelledby="verify-heading" className="space-y-space-md">
        <div className="space-y-space-xs">
          <h2 id="verify-heading" className="text-headline-sm text-on-surface">
            Verify your account
          </h2>
          <p className="text-body-sm text-on-surface-variant">
            Enter the password you chose when you registered. This confirms the account is yours.
          </p>
        </div>
        <PasswordInput
          label="Password"
          autoComplete="current-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          error={error}
        />
        {failure ? <Notice tone="error">{failure.message}</Notice> : null}
        <Button type="submit" fullWidth loading={busy}>
          Verify account
        </Button>
        <p className="text-body-sm text-on-surface-variant">
          Not you? Ignore the email: nothing is activated without this step.
        </p>
      </form>
    </AuthLayout>
  )
}
