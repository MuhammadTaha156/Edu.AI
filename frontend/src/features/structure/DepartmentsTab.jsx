import { useEffect, useState } from 'react'
import * as academicApi from '../../api/academic'
import { listAll } from '../../api/academic'
import * as usersApi from '../../api/users'
import Button from '../../components/ui/Button'
import Card from '../../components/ui/Card'
import DataTable from '../../components/ui/DataTable'
import EmptyState from '../../components/ui/EmptyState'
import FormModal from '../../components/ui/FormModal'
import Input from '../../components/ui/Input'
import Pagination from '../../components/ui/Pagination'
import Select from '../../components/ui/Select'
import { useToast } from '../../components/ui/useToast'
import { useDebounced } from '../../hooks/useDebounced'
import { usePagedList } from '../../hooks/usePagedList'
import { fieldErrors, friendlyError } from '../../lib/errors'
import { CompactSelect, ListError, SearchBox, StatusBadge, Toolbar } from './shared'
import { STATUS_OPTIONS } from './utils'

const CODE_PATTERN = /^[A-Z0-9][A-Z0-9-]{1,15}$/

function DepartmentForm({ department, onClose, onSaved }) {
  const toast = useToast()
  const editing = Boolean(department)
  const [values, setValues] = useState({
    name: department?.name ?? '',
    code: department?.code ?? '',
    headUserId: department?.head?.id ?? '',
    status: department?.status ?? 'active',
  })
  const [heads, setHeads] = useState([])
  const [errors, setErrors] = useState({})
  const [failure, setFailure] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    let live = true
    Promise.all([
      listAll(usersApi.listUsers, { role: 'teacher', status: 'active' }),
      listAll(usersApi.listUsers, { role: 'admin', status: 'active' }),
    ])
      .then(([teachers, admins]) => live && setHeads([...teachers, ...admins]))
      .catch(() => live && setHeads([]))
    return () => {
      live = false
    }
  }, [])

  const set = (field) => (e) => setValues((v) => ({ ...v, [field]: e.target.value }))

  async function submit() {
    const found = {}
    const name = values.name.trim()
    const code = values.code.trim().toUpperCase()
    if (name.length < 2 || name.length > 100) found.name = 'Enter a name of 2 to 100 characters.'
    if (!CODE_PATTERN.test(code)) found.code = 'Use 2 to 16 letters, digits or hyphens, for example CS.'
    setErrors(found)
    setFailure('')
    if (Object.keys(found).length) return
    const body = { name, code, head_user_id: values.headUserId || null }
    if (editing) body.status = values.status
    setBusy(true)
    try {
      const saved = editing ? await academicApi.updateDepartment(department.id, body) : await academicApi.createDepartment(body)
      toast.push({ title: editing ? 'Department updated' : 'Department created', message: saved.name, tone: 'success' })
      onSaved(saved)
    } catch (error) {
      const mapped = fieldErrors(error, { head_user_id: 'headUserId' })
      if (Object.keys(mapped).length) setErrors(mapped)
      else setFailure(friendlyError(error))
      setBusy(false)
    }
  }

  const headOptions = [{ value: '', label: 'No head' }]
  if (department?.head && !heads.some((h) => h.id === department.head.id)) headOptions.push({ value: department.head.id, label: `${department.head.full_name} (current)` })
  headOptions.push(...heads.map((h) => ({ value: h.id, label: `${h.full_name} · ${h.role === 'admin' ? 'Administrator' : 'Teacher'}` })))

  return (
    <FormModal open onClose={onClose} title={editing ? 'Edit department' : 'Add department'} onSubmit={submit} busy={busy} failure={failure}
      submitLabel={editing ? 'Save changes' : 'Create department'}>
      <Input label="Name" value={values.name} onChange={set('name')} error={errors.name} placeholder="Computer Science" />
      <Input label="Code" value={values.code} onChange={set('code')} error={errors.code} placeholder="CS" hint="Short unique code. Stored in capitals." />
      <Select label="Head of department" value={values.headUserId} onChange={set('headUserId')} options={headOptions} error={errors.headUserId}
        hint="Optional. Must be an active teacher or administrator." />
      {editing ? (
        <Select label="Status" value={values.status} onChange={set('status')} options={STATUS_OPTIONS.slice(1)}
          hint="Inactive departments keep their subjects and classes but cannot receive new ones." />
      ) : null}
    </FormModal>
  )
}

export default function DepartmentsTab({ canEdit }) {
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('')
  const q = useDebounced(search.trim())
  const list = usePagedList(academicApi.listDepartments, { filters: { q, status } })
  const [editing, setEditing] = useState(null) // null | 'new' | department

  const columns = [
    { key: 'code', header: 'Code', render: (d) => <span className="font-medium">{d.code}</span> },
    { key: 'name', header: 'Name' },
    { key: 'head', header: 'Head', render: (d) => d.head?.full_name ?? <span className="text-on-surface-variant">—</span> },
    { key: 'status', header: 'Status', render: (d) => <StatusBadge status={d.status} /> },
    ...(canEdit ? [{ key: 'actions', header: 'Actions', align: 'right', render: (d) => <Button size="sm" variant="ghost" onClick={() => setEditing(d)}>Edit</Button> }] : []),
  ]

  return (
    <>
      <Toolbar action={canEdit ? <Button icon="add" onClick={() => setEditing('new')}>Add department</Button> : null}>
        <SearchBox label="Search departments" value={search} onChange={setSearch} />
        <CompactSelect label="Filter by status" value={status} onChange={setStatus} options={STATUS_OPTIONS} />
      </Toolbar>
      <Card padding="none">
        <ListError error={list.error} onRetry={list.reload} />
        <DataTable caption="Departments" columns={columns} rows={list.items} loading={list.loading}
          emptyState={<EmptyState title={q || status ? 'No departments match' : 'No departments yet'}
            description={canEdit && !q && !status ? 'Add the first department to start building the academic structure.' : 'Try another search.'} />} />
        {list.total > list.pageSize ? (
          <div className="border-t border-outline-variant p-space-md">
            <Pagination page={list.page} pageSize={list.pageSize} total={list.total} onPageChange={list.setPage} noun="departments" />
          </div>
        ) : null}
      </Card>
      {editing ? (
        <DepartmentForm department={editing === 'new' ? null : editing} onClose={() => setEditing(null)}
          onSaved={() => { setEditing(null); list.reload() }} />
      ) : null}
    </>
  )
}
