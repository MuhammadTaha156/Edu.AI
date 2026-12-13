import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import * as authApi from '../../api/auth'
import PageHeader from '../../components/layout/PageHeader'
import Button from '../../components/ui/Button'
import Card from '../../components/ui/Card'
import Notice from '../../components/ui/Notice'
import PasswordInput from '../../components/ui/PasswordInput'
import { useToast } from '../../components/ui/useToast'
import { useAuth } from '../../hooks/useAuth'
import { fieldErrors, friendlyError } from '../../lib/errors'
import PasswordRequirements from './PasswordRequirements'
import { runValidators, validateConfirm, validateNewPassword } from './validation'

/** Change password (PRD section 12.2). Also the page a user with a temporary password is sent to first. */
export default function ChangePasswordPage() {
  const { user, applyNewToken } = useAuth()
  const navigate = useNavigate()
  const toast = useToast()
  const forced = Boolean(user?.mustChangePassword)
  const [values, setValues] = useState({ current: '', password: '', confirm: '' })
  const [errors, setErrors] = useState({})
  const [failure, setFailure] = useState('')
  const [busy, setBusy] = useState(false)

  const set = (field) => (event) => setValues((v) => ({ ...v, [field]: event.target.value }))

  async function onSubmit(event) {
    event.preventDefault()
    const { errors: found, valid } = runValidators({
      current: () => (values.current ? '' : 'Enter your current password.'),
      password: () => validateNewPassword(values.password),
      confirm: () => validateConfirm(values.password, values.confirm),
    })
    setErrors(found)
    setFailure('')
    if (!valid) return
    setBusy(true)
    try {
      const response = await authApi.changePassword({ currentPassword: values.current, newPassword: values.password })
      await applyNewToken(response.access_token)
      toast.push({ title: 'Password changed', message: 'You were signed out of your other devices.', tone: 'success' })
      navigate('/dashboard', { replace: true })
    } catch (error) {
      const mapped = fieldErrors(error, { current_password: 'current', new_password: 'password' })
      if (error.code === 'WRONG_PASSWORD') setErrors({ current: error.message })
      else if (error.code === 'PASSWORD_UNCHANGED') setErrors({ password: error.message })
      else if (Object.keys(mapped).length) setErrors(mapped)
      else setFailure(friendlyError(error))
      setBusy(false)
    }
  }

  return (
    <div className="max-w-xl">
      <PageHeader description="Choose a strong password you do not use anywhere else. Changing it signs you out of every other device." />
      {forced ? (
        <Notice tone="warning" title="Change your temporary password" className="mb-space-lg">
          An administrator gave you a temporary password. You must choose your own before you can use Edu.AI.
        </Notice>
      ) : null}
      <Card>
        <form noValidate onSubmit={onSubmit} aria-label="Change password" className="space-y-space-md">
          <PasswordInput
            label={forced ? 'Temporary password' : 'Current password'}
            autoComplete="current-password"
            value={values.current}
            onChange={set('current')}
            error={errors.current}
          />
          <div className="space-y-space-xs">
            <PasswordInput label="New password" autoComplete="new-password" value={values.password} onChange={set('password')} error={errors.password} />
            <PasswordRequirements password={values.password} />
          </div>
          <PasswordInput label="Confirm new password" autoComplete="new-password" value={values.confirm} onChange={set('confirm')} error={errors.confirm} />
          {failure ? <Notice tone="error">{failure}</Notice> : null}
          <Button type="submit" loading={busy}>
            Change password
          </Button>
        </form>
      </Card>
    </div>
  )
}
