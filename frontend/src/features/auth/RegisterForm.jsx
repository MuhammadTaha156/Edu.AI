import { useState } from 'react'
import { Link } from 'react-router-dom'
import * as authApi from '../../api/auth'
import Button from '../../components/ui/Button'
import Icon from '../../components/ui/Icon'
import Input from '../../components/ui/Input'
import Notice from '../../components/ui/Notice'
import PasswordInput from '../../components/ui/PasswordInput'
import { fieldErrors, friendlyError } from '../../lib/errors'
import EmailDeliveryNotice from './EmailDeliveryNotice'
import PasswordRequirements from './PasswordRequirements'
import { runValidators, validateConfirm, validateEmail, validateNewPassword, validateStudentId } from './validation'

/**
 * Student registration (approved decision D-01): Student ID + registered email + password.
 * The Stitch screen offered Full Name and a Student/Teacher selector; both are removed because the name comes from
 * the existing student record and teacher accounts are created by an administrator.
 *
 * The server answers identically whether or not the details match a record, so the "check your email" screen is
 * deliberately worded as conditional. It never says the details were correct or that an email was sent.
 */
export default function RegisterForm() {
  const [values, setValues] = useState({ studentId: '', email: '', password: '', confirm: '' })
  const [errors, setErrors] = useState({})
  const [failure, setFailure] = useState('')
  const [busy, setBusy] = useState(false)
  const [done, setDone] = useState(null)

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
    try {
      const response = await authApi.register({ studentCode: values.studentId.trim(), email: values.email.trim(), password: values.password })
      setDone(response)
    } catch (error) {
      const mapped = fieldErrors(error, { student_code: 'studentId' })
      if (Object.keys(mapped).length) setErrors(mapped)
      else setFailure(friendlyError(error))
    } finally {
      setBusy(false)
    }
  }

  if (done) {
    return (
      <div className="space-y-space-md" aria-live="polite">
        <span className="flex h-12 w-12 items-center justify-center rounded-full bg-primary-fixed text-primary">
          <Icon name="mail" size={24} />
        </span>
        <h2 className="text-headline-sm text-on-surface">Check your email</h2>
        <p className="text-body-md text-on-surface-variant">{done.message}</p>
        <p className="text-body-sm text-on-surface-variant">
          If your Student ID and registered email match a record, the link works once and expires in 24 hours. Open it
          and enter the password you just chose to activate your account. If nothing arrives, check the details and
          register again.
        </p>
        <EmailDeliveryNotice delivery={done.email_delivery} />
        <Button as={Link} to="/login" variant="secondary" fullWidth>
          Back to sign in
        </Button>
      </div>
    )
  }

  return (
    <form noValidate onSubmit={onSubmit} aria-labelledby="register-heading" className="space-y-space-md">
      <div className="mb-space-md space-y-space-xs">
        <h2 id="register-heading" className="text-headline-sm text-on-surface">
          Create a student account
        </h2>
        <p className="text-body-sm text-on-surface-variant">
          Use the Student ID and email your institution has on record. You will receive a verification link at that email.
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
