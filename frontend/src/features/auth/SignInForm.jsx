import { lazy, Suspense, useState } from 'react'
import { Link } from 'react-router-dom'
import Button from '../../components/ui/Button'
import Checkbox from '../../components/ui/Checkbox'
import Input from '../../components/ui/Input'
import Notice from '../../components/ui/Notice'
import PasswordInput from '../../components/ui/PasswordInput'
import { useAuth } from '../../hooks/useAuth'
import { friendlyError } from '../../lib/errors'
import { runValidators, validateEmail, validateLoginPassword } from './validation'

// Present only in development builds. In production this is null and the module is not bundled.
const DevPreviewLogin = import.meta.env.DEV ? lazy(() => import('./dev/DevPreviewLogin')) : null

/** What to tell the user for the sign-in failures the backend distinguishes (only after a correct password). */
const SPECIAL = {
  EMAIL_NOT_VERIFIED: { tone: 'warning', title: 'Verify your email first' },
  ACCOUNT_INACTIVE: { tone: 'error', title: 'Account not active' },
  TEMPORARY_PASSWORD_EXPIRED: { tone: 'warning', title: 'Temporary password expired' },
}

export default function SignInForm() {
  const { login, sessionExpired, dismissExpired } = useAuth()
  const [values, setValues] = useState({ email: '', password: '', remember: false })
  const [errors, setErrors] = useState({})
  const [failure, setFailure] = useState(null)
  const [busy, setBusy] = useState(false)

  const set = (field) => (event) => {
    if (sessionExpired) dismissExpired()
    setValues((v) => ({ ...v, [field]: event.target.type === 'checkbox' ? event.target.checked : event.target.value }))
  }

  async function onSubmit(event) {
    event.preventDefault()
    const { errors: found, valid } = runValidators({
      email: () => validateEmail(values.email),
      password: () => validateLoginPassword(values.password),
    })
    setErrors(found)
    setFailure(null)
    if (!valid) return
    setBusy(true)
    try {
      await login({ email: values.email.trim(), password: values.password, remember: values.remember })
      // Success: the route guard moves the user on (to the page they wanted, or their dashboard).
    } catch (error) {
      setFailure({ code: error.code, message: friendlyError(error) })
      setBusy(false)
    }
  }

  const special = failure && SPECIAL[failure.code]

  return (
    <form noValidate onSubmit={onSubmit} aria-labelledby="signin-heading" className="space-y-space-md">
      <div className="mb-space-md space-y-space-xs">
        <h2 id="signin-heading" className="text-headline-sm text-on-surface">
          Welcome back
        </h2>
        <p className="text-body-sm text-on-surface-variant">Enter your institutional credentials to access your dashboard.</p>
      </div>

      {sessionExpired ? (
        <Notice tone="warning" title="Your session has ended">
          Sign in again to continue. This happens after an hour, after a password change, or when you sign out elsewhere.
        </Notice>
      ) : null}

      <Input
        label="Email"
        type="email"
        autoComplete="username"
        placeholder="name@institution.edu"
        value={values.email}
        onChange={set('email')}
        error={errors.email}
      />

      <div className="space-y-space-xs">
        <div className="flex items-center justify-between">
          <label htmlFor="signin-password" className="block text-label-md text-on-surface">
            Password
          </label>
          <Link to="/forgot-password" className="text-label-md text-primary hover:underline">
            Forgot password?
          </Link>
        </div>
        <PasswordInput
          id="signin-password"
          autoComplete="current-password"
          placeholder="Enter your password"
          value={values.password}
          onChange={set('password')}
          error={errors.password}
        />
      </div>

      <div className="pt-space-xs">
        <Checkbox label="Remember me on this device" checked={values.remember} onChange={set('remember')} />
      </div>

      {failure ? (
        <Notice tone={special?.tone ?? 'error'} title={special?.title}>
          {failure.message}
          {failure.code === 'EMAIL_NOT_VERIFIED' ? (
            <>
              {' '}
              Lost the link? <Link to="/register" className="text-primary underline">Register again</Link> to get a new one.
            </>
          ) : null}
        </Notice>
      ) : null}

      <Button type="submit" fullWidth loading={busy} className="mt-space-sm">
        Sign In
      </Button>

      {DevPreviewLogin ? (
        <Suspense fallback={null}>
          <DevPreviewLogin />
        </Suspense>
      ) : null}
    </form>
  )
}
