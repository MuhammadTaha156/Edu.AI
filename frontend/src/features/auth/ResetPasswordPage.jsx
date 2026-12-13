import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import Button from '../../components/ui/Button'
import Icon from '../../components/ui/Icon'
import Notice from '../../components/ui/Notice'
import PasswordInput from '../../components/ui/PasswordInput'
import { AUTH_PREVIEW_NOTICE } from '../../lib/constants'
import AuthLayout from './AuthLayout'
import PasswordRequirements from './PasswordRequirements'
import { runValidators, validateConfirm, validateNewPassword } from './validation'

/**
 * Reset password (PRD FR-01). Not in the Stitch export. The link carries ?token=..., which the
 * backend verifies in Phase 3. Without a token the page explains how to get a new link.
 * The same page serves the one-time setup link for admin-created teacher accounts.
 */
export default function ResetPasswordPage() {
  const [params] = useSearchParams()
  const token = params.get('token')
  const [values, setValues] = useState({ password: '', confirm: '' })
  const [errors, setErrors] = useState({})
  const [done, setDone] = useState(false)

  const set = (field) => (event) => setValues((v) => ({ ...v, [field]: event.target.value }))

  function onSubmit(event) {
    event.preventDefault()
    const { errors: found, valid } = runValidators({
      password: () => validateNewPassword(values.password),
      confirm: () => validateConfirm(values.password, values.confirm),
    })
    setErrors(found)
    setDone(valid)
  }

  if (!token) {
    return (
      <AuthLayout>
        <div className="space-y-space-md">
          <h2 className="text-headline-sm text-on-surface">This link is not valid</h2>
          <Notice tone="warning">
            The reset link is missing or incomplete. Request a new one and use the link from the latest email.
          </Notice>
          <Button as={Link} to="/forgot-password" fullWidth>
            Request a new link
          </Button>
        </div>
      </AuthLayout>
    )
  }

  return (
    <AuthLayout>
      <Link to="/login" className="mb-space-md inline-flex items-center gap-space-xs text-label-md text-primary hover:underline">
        <Icon name="arrow_back" size={16} />
        Back to sign in
      </Link>

      <form noValidate onSubmit={onSubmit} aria-labelledby="reset-heading" className="space-y-space-md">
        <div className="space-y-space-xs">
          <h2 id="reset-heading" className="text-headline-sm text-on-surface">
            Choose a new password
          </h2>
          <p className="text-body-sm text-on-surface-variant">After you save, you will need to sign in again on every device.</p>
        </div>

        <div className="space-y-space-xs">
          <PasswordInput
            label="New password"
            autoComplete="new-password"
            value={values.password}
            onChange={set('password')}
            error={errors.password}
          />
          <PasswordRequirements password={values.password} />
        </div>
        <PasswordInput
          label="Confirm new password"
          autoComplete="new-password"
          value={values.confirm}
          onChange={set('confirm')}
          error={errors.confirm}
        />

        <Button type="submit" fullWidth>
          Save new password
        </Button>

        {done ? <Notice tone="info">{AUTH_PREVIEW_NOTICE} Your password has not been changed.</Notice> : null}
      </form>
    </AuthLayout>
  )
}
