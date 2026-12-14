import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import * as authApi from '../../api/auth'
import Button from '../../components/ui/Button'
import Input from '../../components/ui/Input'
import Notice from '../../components/ui/Notice'
import PasswordInput from '../../components/ui/PasswordInput'
import { fieldErrors, friendlyError } from '../../lib/errors'
import PasswordRequirements from './PasswordRequirements'
import { runValidators, validateConfirm, validateEmail, validateNewPassword, validateStudentId } from './validation'

/**
 * Student registration (decision D-01): Student ID + registered email + password + confirmation.
 * The Stitch screen offered Full Name and a Student/Teacher selector; both are removed because the name comes from
 * the existing student record and teacher accounts are created by an administrator.
 *
 * There is no email verification: when the server accepts the details the account is active at once, so the form
 * goes straight to Sign In with the success message and the email filled in. A refusal shows the server's generic
 * message, which does not say which detail was wrong.
 */
export default function RegisterForm() {
  const navigate = useNavigate()
  const [values, setValues] = useState({ studentId: '', email: '', password: '', confirm: '' })
  const [errors, setErrors] = useState({})
  const [failure, setFailure] = useState('')
  const [busy, setBusy] = useState(false)

  const set = (field) => (event) => setValues((v) => ({ ...v, [field]: event.target.value }))

  async function onSubmit(event) {
    event.preventDefault()
    const { errors: found, valid } = runValidators({
      studentId: () => validateStudentId(values.studentId),
      email: () => validateEmail(values.email),
      password: () => validateNewPassword(values.password),
      confirm: () => validateConfirm(values.password, values.confirm),
    })
    setErrors(found)
    setFailure('')
    if (!valid) return
    setBusy(true)
    let response
    try {
      response = await authApi.register({ studentCode: values.studentId.trim(), email: values.email.trim(), password: values.password })
    } catch (error) {
      const mapped = fieldErrors(error, { student_code: 'studentId' })
      if (Object.keys(mapped).length) setErrors(mapped)
      else setFailure(friendlyError(error))
      setBusy(false)
      return
    }
    navigate('/login', { replace: true, state: { registered: { message: response.message, email: values.email.trim().toLowerCase() } } })
  }

  return (
    <form noValidate onSubmit={onSubmit} aria-labelledby="register-heading" className="space-y-space-md">
      <div className="mb-space-md space-y-space-xs">
        <h2 id="register-heading" className="text-headline-sm text-on-surface">
          Create a student account
        </h2>
        <p className="text-body-sm text-on-surface-variant">
          Use the Student ID and email your institution has on record. Your account is ready to use as soon as you register.
        </p>
      </div>

      <Input
        label="Student ID"
        autoComplete="off"
        placeholder="e.g. STU-2025-0101"
        value={values.studentId}
        onChange={set('studentId')}
        error={errors.studentId}
      />
      <Input
        label="Registered email"
        type="email"
        autoComplete="email"
        placeholder="name@institution.edu"
        value={values.email}
        onChange={set('email')}
        error={errors.email}
      />
      <div className="space-y-space-xs">
        <PasswordInput
          label="Password"
          autoComplete="new-password"
          placeholder="Create a password"
          value={values.password}
          onChange={set('password')}
          error={errors.password}
        />
        <PasswordRequirements password={values.password} />
      </div>
      <PasswordInput
        label="Confirm password"
        autoComplete="new-password"
        placeholder="Re-enter your password"
        value={values.confirm}
        onChange={set('confirm')}
        error={errors.confirm}
      />

      <Notice tone="info">Teacher and administrator accounts are created by an administrator. They cannot register here.</Notice>
      {failure ? <Notice tone="error">{failure}</Notice> : null}

      <Button type="submit" fullWidth loading={busy}>
        Create Account
      </Button>
    </form>
  )
}
