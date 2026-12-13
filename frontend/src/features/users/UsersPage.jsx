import { useEffect, useState } from 'react'
import * as academicApi from '../../api/academic'
import { listAll } from '../../api/academic'
import * as usersApi from '../../api/users'
import PageHeader from '../../components/layout/PageHeader'
import Badge from '../../components/ui/Badge'
import Button from '../../components/ui/Button'
import Card from '../../components/ui/Card'
import Checkbox from '../../components/ui/Checkbox'
import DataTable from '../../components/ui/DataTable'
import EmptyState from '../../components/ui/EmptyState'
import FormModal from '../../components/ui/FormModal'
import Input from '../../components/ui/Input'
import Modal from '../../components/ui/Modal'
import Notice from '../../components/ui/Notice'
import Pagination from '../../components/ui/Pagination'
import Select from '../../components/ui/Select'
import { useToast } from '../../components/ui/useToast'
import { useAuth } from '../../hooks/useAuth'
import { useDebounced } from '../../hooks/useDebounced'
import { usePagedList } from '../../hooks/usePagedList'
import { ROLE_LABELS } from '../../lib/constants'
import { fieldErrors, friendlyError } from '../../lib/errors'
import { CompactSelect, ListError, SearchBox, Toolbar } from '../structure/shared'
import { formatDateTime } from '../structure/utils'

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
const PHONE_PATTERN = /^[0-9+()\-\s]*$/
const ROLE_FILTER = [
  { value: '', label: 'All roles' },
  { value: 'admin', label: 'Administrators' },
  { value: 'teacher', label: 'Teachers' },
  { value: 'student', label: 'Students' },
]
const STATUS_FILTER = [
  { value: '', label: 'All statuses' },
  { value: 'active', label: 'Active' },
  { value: 'pending_verification', label: 'Pending verification' },
  { value: 'inactive', label: 'Inactive' },
]
const STAFF_ROLES = [
  { value: 'teacher', label: 'Teacher' },
  { value: 'admin', label: 'Administrator' },
]
const PROFILE_FIELDS = { 'teacher_profile.employee_id': 'employeeId', 'teacher_profile.department_id': 'departmentId', 'teacher_profile.designation': 'designation', full_name: 'fullName' }

function AccountStatusBadge({ status }) {
  if (status === 'active') return <Badge variant="success">Active</Badge>
  if (status === 'pending_verification') return <Badge variant="warning">Pending verification</Badge>
  return <Badge>Inactive</Badge>
}

function useDepartments() {
  const [departments, setDepartments] = useState([])
  useEffect(() => {
    let live = true
    listAll(academicApi.listDepartments).then((d) => live && setDepartments(d)).catch(() => live && setDepartments([]))
    return () => {
      live = false
    }
  }, [])
  return departments
}

function profileValues(user) {
  const p = user?.teacher_profile ?? {}
  return { employeeId: p.employee_id ?? '', departmentId: p.department_id ?? '', designation: p.designation ?? '' }
}

function profileBody(values) {
  return {
    employee_id: values.employeeId.trim() || null,
    department_id: values.departmentId || null,
    designation: values.designation.trim() || null,
  }
}

function profileErrors(values) {
  const found = {}
  if (values.employeeId.trim().length > 32) found.employeeId = 'Use at most 32 characters.'
  if (values.designation.trim().length > 64) found.designation = 'Use at most 64 characters.'
  return found
}

function TeacherProfileFields({ values, set, errors, departments }) {
  const options = [{ value: '', label: 'No department' }]
  for (const d of departments) {
    if (d.status === 'active' || d.id === values.departmentId) options.push({ value: d.id, label: `${d.code} · ${d.name}${d.status === 'active' ? '' : ' (inactive)'}` })
  }
  return (
    <fieldset className="space-y-space-md rounded-lg border border-outline-variant p-space-md">
      <legend className="px-space-xs text-label-md text-on-surface">Teacher profile</legend>
      <div className="grid gap-space-md sm:grid-cols-2">
        <Input label="Employee ID" value={values.employeeId} onChange={set('employeeId')} error={errors.employeeId} hint="Optional." />
        <Input label="Designation" value={values.designation} onChange={set('designation')} error={errors.designation} placeholder="Lecturer" hint="Optional." />
      </div>
      <Select label="Department" value={values.departmentId} onChange={set('departmentId')} options={options} error={errors.departmentId} />
    </fieldset>
  )
}

/** Shows a temporary password once. It cannot be retrieved again after this dialog closes. */
function TemporaryPasswordDialog({ user, setup, onClose }) {
  const [copied, setCopied] = useState(false)
  async function copy() {
    try {
      await navigator.clipboard.writeText(setup.temporary_password)
      setCopied(true)
    } catch {
      setCopied(false)
    }
  }
  return (
    <Modal open onClose={onClose} title="Temporary password" description={`For ${user.full_name} (${user.email}).`}
      footer={<Button onClick={onClose}>I have saved it</Button>}>
      <div className="space-y-space-md">
        <Notice tone="warning" title="Shown only once">{setup.note}</Notice>
        <div className="flex items-center gap-space-sm">
          <code data-testid="temporary-password" className="tabular flex-1 rounded-lg border border-outline-variant bg-surface px-space-sm py-2 text-body-md select-all">
            {setup.temporary_password}
          </code>
          <Button variant="secondary" icon={copied ? 'check' : undefined} onClick={copy}>{copied ? 'Copied' : 'Copy'}</Button>
        </div>
        <p className="text-body-sm text-on-surface-variant">Expires {formatDateTime(setup.expires_at)}. The user must choose a new password when they first sign in.</p>
      </div>
    </Modal>
  )
}

function CreateUserForm({ departments, onClose, onCreated }) {
  const toast = useToast()
  const [values, setValues] = useState({ fullName: '', email: '', role: 'teacher', ...profileValues(null) })
  const [errors, setErrors] = useState({})
  const [failure, setFailure] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (field) => (e) => setValues((v) => ({ ...v, [field]: e.target.value }))

  async function submit() {
    const name = values.fullName.trim()
    const email = values.email.trim()
    const found = values.role === 'teacher' ? profileErrors(values) : {}
    if (name.length < 2 || name.length > 100) found.fullName = 'Enter a full name of 2 to 100 characters.'
    if (!EMAIL_PATTERN.test(email)) found.email = 'Enter a valid email address.'
    setErrors(found)
    setFailure('')
    if (Object.keys(found).length) return
    const body = { full_name: name, email, role: values.role }
    if (values.role === 'teacher') body.teacher_profile = profileBody(values)
    setBusy(true)
    try {
      const created = await usersApi.createUser(body)
      toast.push({ title: `${ROLE_LABELS[created.user.role]} account created`, message: created.user.email, tone: 'success' })
      onCreated(created)
    } catch (error) {
      const mapped = fieldErrors(error, PROFILE_FIELDS)
      if (Object.keys(mapped).length) setErrors(mapped)
      else setFailure(friendlyError(error))
      setBusy(false)
    }
  }

  return (
    <FormModal open onClose={onClose} title="Add staff account" onSubmit={submit} busy={busy} failure={failure} submitLabel="Create account"
      description="Teachers and administrators are created here. Students register themselves. A one-time temporary password is generated.">
      <Input label="Full name" value={values.fullName} onChange={set('fullName')} error={errors.fullName} autoComplete="off" />
      <Input label="Email" type="email" value={values.email} onChange={set('email')} error={errors.email} autoComplete="off" />
      <Select label="Role" value={values.role} onChange={set('role')} options={STAFF_ROLES} />
      {values.role === 'teacher' ? <TeacherProfileFields values={values} set={set} errors={errors} departments={departments} /> : null}
    </FormModal>
  )
}

function EditUserForm({ user, isSelf, departments, onClose, onSaved }) {
  const toast = useToast()
  const isStudent = user.role === 'student'
  const [values, setValues] = useState({
    fullName: user.full_name,
    phone: user.phone ?? '',
    role: user.role,
    status: user.account_status,
    signOut: false,
    issuePassword: false,
    ...profileValues(user),
  })
  const [errors, setErrors] = useState({})
  const [failure, setFailure] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (field) => (e) => setValues((v) => ({ ...v, [field]: e.target.type === 'checkbox' ? e.target.checked : e.target.value }))

  async function submit() {
    const name = values.fullName.trim()
    const found = values.role === 'teacher' ? profileErrors(values) : {}
    if (name.length < 2 || name.length > 100) found.fullName = 'Enter a full name of 2 to 100 characters.'
    if (values.phone.length > 32 || !PHONE_PATTERN.test(values.phone)) found.phone = 'Use digits, spaces and + ( ) - only, up to 32 characters.'
    setErrors(found)
    setFailure('')
    if (Object.keys(found).length) return
    const body = { full_name: name, phone: values.phone.trim() }
    if (!isStudent && !isSelf && values.role !== user.role) body.role = values.role
    if (!isSelf && values.status !== user.account_status && values.status !== 'pending_verification') body.account_status = values.status
    if (values.role === 'teacher') body.teacher_profile = profileBody(values)
    if (values.signOut) body.sign_out_everywhere = true
    if (values.issuePassword && !isStudent) body.issue_temporary_password = true
    setBusy(true)
    try {
      const result = await usersApi.updateUser(user.id, body)
      toast.push({ title: 'User updated', message: result.user.email, tone: 'success' })
      onSaved(result)
    } catch (error) {
      const mapped = fieldErrors(error, PROFILE_FIELDS)
      if (Object.keys(mapped).length) setErrors(mapped)
      else setFailure(friendlyError(error))
      setBusy(false)
    }
  }

  const statusOptions = [
    ...(user.account_status === 'pending_verification' ? [{ value: 'pending_verification', label: 'Pending verification' }] : []),
    ...(user.account_status === 'pending_verification' ? [] : [{ value: 'active', label: 'Active' }]),
    { value: 'inactive', label: 'Inactive' },
  ]
  const changesAccess = (!isStudent && values.role !== user.role) || values.status !== user.account_status

  return (
    <FormModal open onClose={onClose} title={`Edit ${user.full_name}`} description={user.email} onSubmit={submit} busy={busy} failure={failure} submitLabel="Save changes">
      <div className="grid gap-space-md sm:grid-cols-2">
        <Input label="Full name" value={values.fullName} onChange={set('fullName')} error={errors.fullName} />
        <Input label="Phone" type="tel" value={values.phone} onChange={set('phone')} error={errors.phone} hint="Optional." />
        {isStudent ? (
          <Input label="Role" value="Student" disabled readOnly hint="Student accounts cannot change role." />
        ) : (
          <Select label="Role" value={values.role} onChange={set('role')} options={STAFF_ROLES} disabled={isSelf}
            hint={isSelf ? 'You cannot change your own role.' : undefined} />
        )}
        <Select label="Account status" value={values.status} onChange={set('status')} options={statusOptions} disabled={isSelf}
          hint={isSelf ? 'You cannot deactivate your own account.' : user.account_status === 'pending_verification' ? 'Activated when the student verifies their email.' : undefined} />
      </div>
      {values.role === 'teacher' ? <TeacherProfileFields values={values} set={set} errors={errors} departments={departments} /> : null}
      <div className="space-y-space-sm">
        <Checkbox label="Sign this user out on every device" checked={values.signOut || changesAccess} disabled={changesAccess} onChange={set('signOut')} />
        {!isStudent ? (
          <Checkbox label="Issue a new temporary password (the user must change it at next sign-in)" checked={values.issuePassword} onChange={set('issuePassword')} />
        ) : null}
        {changesAccess ? <p className="text-body-sm text-on-surface-variant">Changing the role or status always signs the user out everywhere.</p> : null}
      </div>
    </FormModal>
  )
}

function ConfirmDeactivate({ user, onClose, onDone }) {
  const toast = useToast()
  const [busy, setBusy] = useState(false)
  const [failure, setFailure] = useState('')
  async function confirm() {
    setBusy(true)
    setFailure('')
    try {
      await usersApi.deactivateUser(user.id)
      toast.push({ title: 'Account deactivated', message: user.email, tone: 'success' })
      onDone()
    } catch (error) {
      setFailure(friendlyError(error))
      setBusy(false)
    }
  }
  return (
    <Modal open onClose={busy ? () => {} : onClose} size="sm" title="Deactivate account?" description={`${user.full_name} (${user.email})`}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={busy}>Cancel</Button>
          <Button variant="danger" onClick={confirm} loading={busy}>Deactivate</Button>
        </>
      }>
      <div className="space-y-space-sm">
        <p className="text-body-md text-on-surface">The user is signed out everywhere and cannot sign in. Nothing is deleted, and you can reactivate the account later.</p>
        {failure ? <Notice tone="error">{failure}</Notice> : null}
      </div>
    </Modal>
  )
}

/** Users & Teachers (implementation_plan.md Phase 4; design addition, no Stitch screen). Administrator only. */
export default function UsersPage() {
  const { user: me } = useAuth()
  const toast = useToast()
  const departments = useDepartments()
  const [search, setSearch] = useState('')
  const [role, setRole] = useState('')
  const [status, setStatus] = useState('')
  const q = useDebounced(search.trim())
  const list = usePagedList(usersApi.listUsers, { filters: { q, role, status } })
  const [dialog, setDialog] = useState(null) // { kind: 'create' | 'edit' | 'deactivate' | 'password', user?, setup? }
  const departmentCode = (id) => departments.find((d) => d.id === id)?.code

  async function reactivate(user) {
    try {
      await usersApi.updateUser(user.id, { account_status: 'active' })
      toast.push({ title: 'Account reactivated', message: user.email, tone: 'success' })
      list.reload()
    } catch (error) {
      toast.push({ title: 'Could not reactivate', message: friendlyError(error), tone: 'error' })
    }
  }

  function afterSave(result) {
    list.reload()
    setDialog(result.setup ? { kind: 'password', user: result.user, setup: result.setup } : null)
  }

  const columns = [
    {
      key: 'full_name',
      header: 'Name',
      render: (u) => (
        <div className="min-w-0">
          <div className="font-medium">{u.full_name}{u.id === me?.id ? <span className="text-body-sm text-on-surface-variant"> (you)</span> : null}</div>
          <div className="text-body-sm text-on-surface-variant">{u.email}</div>
        </div>
      ),
    },
    { key: 'role', header: 'Role', render: (u) => <Badge variant={u.role === 'admin' ? 'primary' : 'neutral'}>{ROLE_LABELS[u.role]}</Badge> },
    { key: 'department', header: 'Department', render: (u) => departmentCode(u.teacher_profile?.department_id) ?? '—' },
    {
      key: 'account_status',
      header: 'Status',
      render: (u) => (
        <div className="flex flex-wrap items-center gap-space-xs">
          <AccountStatusBadge status={u.account_status} />
          {u.must_change_password ? <Badge variant="warning">Must change password</Badge> : null}
        </div>
      ),
    },
    { key: 'last_login_at', header: 'Last sign-in', render: (u) => formatDateTime(u.last_login_at) },
    {
      key: 'actions',
      header: 'Actions',
      align: 'right',
      render: (u) => (
        <div className="flex justify-end gap-space-xs">
          <Button size="sm" variant="ghost" onClick={() => setDialog({ kind: 'edit', user: u })} aria-label={`Edit ${u.full_name}`}>Edit</Button>
          {u.id === me?.id ? null : u.account_status === 'inactive' ? (
            <Button size="sm" variant="ghost" onClick={() => reactivate(u)} aria-label={`Reactivate ${u.full_name}`}>Reactivate</Button>
          ) : (
            <Button size="sm" variant="ghost" onClick={() => setDialog({ kind: 'deactivate', user: u })} aria-label={`Deactivate ${u.full_name}`}>Deactivate</Button>
          )}
        </div>
      ),
    },
  ]

  return (
    <>
      <PageHeader description="Create teacher and administrator accounts, manage access and issue temporary passwords. Students register themselves." />
      <Toolbar action={<Button icon="add" onClick={() => setDialog({ kind: 'create' })}>Add staff account</Button>}>
        <SearchBox label="Search by name or email" value={search} onChange={setSearch} />
        <CompactSelect label="Filter by role" value={role} onChange={setRole} options={ROLE_FILTER} />
        <CompactSelect label="Filter by status" value={status} onChange={setStatus} options={STATUS_FILTER} />
      </Toolbar>
      <Card padding="none">
        <ListError error={list.error} onRetry={list.reload} />
        <DataTable caption="Users" columns={columns} rows={list.items} loading={list.loading}
          emptyState={<EmptyState title="No users match" description="Try another search or filter." />} />
        {list.total > list.pageSize ? (
          <div className="border-t border-outline-variant p-space-md">
            <Pagination page={list.page} pageSize={list.pageSize} total={list.total} onPageChange={list.setPage} noun="users" />
          </div>
        ) : null}
      </Card>
      {dialog?.kind === 'create' ? <CreateUserForm departments={departments} onClose={() => setDialog(null)} onCreated={afterSave} /> : null}
      {dialog?.kind === 'edit' ? (
        <EditUserForm user={dialog.user} isSelf={dialog.user.id === me?.id} departments={departments} onClose={() => setDialog(null)} onSaved={afterSave} />
      ) : null}
      {dialog?.kind === 'deactivate' ? <ConfirmDeactivate user={dialog.user} onClose={() => setDialog(null)} onDone={() => { setDialog(null); list.reload() }} /> : null}
      {dialog?.kind === 'password' ? <TemporaryPasswordDialog user={dialog.user} setup={dialog.setup} onClose={() => setDialog(null)} /> : null}
    </>
  )
}
