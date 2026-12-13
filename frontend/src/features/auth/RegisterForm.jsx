import { useState } from 'react'
import Button from '../../components/ui/Button'
import Input from '../../components/ui/Input'
import Notice from '../../components/ui/Notice'
import PasswordInput from '../../components/ui/PasswordInput'
import { AUTH_PREVIEW_NOTICE } from '../../lib/constants'
import PasswordRequirements from './PasswordRequirements'
import { runValidators, validateConfirm, validateEmail, validateNewPassword, validateStudentId } from './validation'

/**
 * Student registration (approved decision D-01): Student ID + registered email + password.
 * The Stitch screen offered Full Name and a Student/Teacher selector; both are removed because the name
 * comes from the existing student record and teacher accounts are created by an administrator.
 */
export default function RegisterForm() {
  const [values, setValues] = useState({ studentId: '', email: '', password: '', confirm: '' })
  const [errors, setErrors] = useState({})
  const [submitted, setSubmitted] = useState(false)

  const set = (field) => (event) => setValues((v) => ({ ...v, [field]: event.target.value }))

  function onSubmit(event) {
    event.preventDefault()
    const { errors: found, valid } = runValidators({
      studentId: () => validateStudentId(values.studentId),
      email: () => validateEmail(values.email),
      password: () => validateNewPassword(values.password),
      confirm: () => validateConfirm(values.password, values.confirm),
    })
    setErrors(found)
    setSubmitted(valid)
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

      <Button type="submit" fullWidth>
        Create Account
      </Button>

      {submitted ? <Notice tone="info">{AUTH_PREVIEW_NOTICE}</Notice> : null}
    </form>
  )
}
