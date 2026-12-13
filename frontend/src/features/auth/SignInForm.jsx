import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import Button from '../../components/ui/Button'
import Checkbox from '../../components/ui/Checkbox'
import Input from '../../components/ui/Input'
import Notice from '../../components/ui/Notice'
import PasswordInput from '../../components/ui/PasswordInput'
import { useAuth } from '../../hooks/useAuth'
import { AUTH_PREVIEW_NOTICE, ROLE_LABELS, ROLES } from '../../lib/constants'
import { runValidators, validateEmail, validateLoginPassword } from './validation'

export default function SignInForm() {
  const { canPreview, previewSignIn } = useAuth()
  const navigate = useNavigate()
  const [values, setValues] = useState({ email: '', password: '', remember: false })
  const [errors, setErrors] = useState({})
  const [submitted, setSubmitted] = useState(false)

  const set = (field) => (event) =>
    setValues((v) => ({ ...v, [field]: event.target.type === 'checkbox' ? event.target.checked : event.target.value }))

  function onSubmit(event) {
    event.preventDefault()
    const { errors: found, valid } = runValidators({
      email: () => validateEmail(values.email),
      password: () => validateLoginPassword(values.password),
    })
    setErrors(found)
    setSubmitted(valid)
  }

  return (
    <form noValidate onSubmit={onSubmit} aria-labelledby="signin-heading" className="space-y-space-md">
      <div className="mb-space-md space-y-space-xs">
        <h2 id="signin-heading" className="text-headline-sm text-on-surface">
          Welcome back
        </h2>
        <p className="text-body-sm text-on-surface-variant">Enter your institutional credentials to access your dashboard.</p>
      </div>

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
        <Checkbox label="Remember me" checked={values.remember} onChange={set('remember')} />
      </div>

      <Button type="submit" fullWidth className="mt-space-sm">
        Sign In
      </Button>

      {submitted ? <Notice tone="info">{AUTH_PREVIEW_NOTICE}</Notice> : null}

      {canPreview ? (
        <div className="space-y-space-sm rounded-lg border border-dashed border-outline-variant p-space-sm">
          <p className="text-label-md text-on-surface-variant">
            Development preview only. This is not authentication: it opens the layout as a role so screens can be reviewed.
          </p>
          <div className="flex flex-wrap gap-space-xs">
            {Object.values(ROLES).map((role) => (
              <Button
                key={role}
                size="sm"
                variant="secondary"
                onClick={() => {
                  previewSignIn(role)
                  navigate('/dashboard')
                }}
              >
                Preview as {ROLE_LABELS[role]}
              </Button>
            ))}
          </div>
        </div>
      ) : null}
    </form>
  )
}
