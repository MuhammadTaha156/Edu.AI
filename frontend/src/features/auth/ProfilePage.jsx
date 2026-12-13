import { useState } from 'react'
import { Link } from 'react-router-dom'
import * as authApi from '../../api/auth'
import PageHeader from '../../components/layout/PageHeader'
import Badge from '../../components/ui/Badge'
import Button from '../../components/ui/Button'
import Card, { CardHeader } from '../../components/ui/Card'
import Input from '../../components/ui/Input'
import Notice from '../../components/ui/Notice'
import { useToast } from '../../components/ui/useToast'
import { useAuth } from '../../hooks/useAuth'
import { ROLE_LABELS } from '../../lib/constants'
import { fieldErrors, friendlyError } from '../../lib/errors'

const PHONE_PATTERN = /^[0-9+()\-\s]*$/

/** Profile settings (PRD section 12.2). Name and phone are editable; email, role and Student ID are not. */
export default function ProfilePage() {
  const { user, refreshUser } = useAuth()
  const toast = useToast()
  const [values, setValues] = useState({ fullName: user?.fullName ?? '', phone: user?.phone ?? '' })
  const [errors, setErrors] = useState({})
  const [failure, setFailure] = useState('')
  const [busy, setBusy] = useState(false)

  if (!user?.id) {
    return <Notice tone="info">Profile settings are available once you are signed in with an account.</Notice>
  }

  const set = (field) => (event) => setValues((v) => ({ ...v, [field]: event.target.value }))

  async function onSubmit(event) {
    event.preventDefault()
    const found = {}
    const name = values.fullName.trim()
    if (name.length < 2 || name.length > 100) found.fullName = 'Enter your full name (2 to 100 characters).'
    if (values.phone.length > 32 || !PHONE_PATTERN.test(values.phone)) found.phone = 'Use digits, spaces and + ( ) - only, up to 32 characters.'
    setErrors(found)
    setFailure('')
    if (Object.keys(found).length) return
    setBusy(true)
    try {
      await authApi.updateProfile({ fullName: name, phone: values.phone.trim() })
      await refreshUser()
      toast.push({ title: 'Profile saved', tone: 'success' })
    } catch (error) {
      const mapped = fieldErrors(error, { full_name: 'fullName' })
      if (Object.keys(mapped).length) setErrors(mapped)
      else setFailure(friendlyError(error))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="max-w-2xl space-y-space-lg">
      <PageHeader description="Update how your name and phone number appear. Your email, role and Student ID are managed by your institution." />
      <Card>
        <CardHeader title="Your details" />
        <form noValidate onSubmit={onSubmit} aria-label="Profile" className="space-y-space-md">
          <Input label="Full name" autoComplete="name" value={values.fullName} onChange={set('fullName')} error={errors.fullName} />
          <Input label="Phone" type="tel" autoComplete="tel" value={values.phone} onChange={set('phone')} error={errors.phone} hint="Optional." />
          <Input label="Email" value={user?.email ?? ''} readOnly disabled hint="Used to sign in. Contact your administrator to change it." />
          <div className="flex flex-wrap items-center gap-space-md">
            <span className="text-label-md text-on-surface-variant">Role</span>
            <Badge variant="primary">{ROLE_LABELS[user?.role]}</Badge>
            {user?.studentCode ? (
              <>
                <span className="text-label-md text-on-surface-variant">Student ID</span>
                <Badge>{user.studentCode}</Badge>
              </>
            ) : null}
          </div>
          {failure ? <Notice tone="error">{failure}</Notice> : null}
          <div className="flex flex-wrap items-center gap-space-sm">
            <Button type="submit" loading={busy}>
              Save changes
            </Button>
            <Button as={Link} to="/change-password" variant="secondary">
              Change password
            </Button>
          </div>
        </form>
      </Card>
    </div>
  )
}
