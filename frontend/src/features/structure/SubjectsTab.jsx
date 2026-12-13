import { useEffect, useState } from 'react'
import * as academicApi from '../../api/academic'
import { listAll } from '../../api/academic'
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

const CODE_PATTERN = /^[A-Z0-9][A-Z0-9-]{1,19}$/

function useDepartments() {
  const [departments, setDepartments] = useState(null)
  useEffect(() => {
    let live = true
    listAll(academicApi.listDepartments).then((d) => live && setDepartments(d)).catch(() => live && setDepartments([]))
    return () => {
      live = false
    }
  }, [])
  return departments
}

function SubjectForm({ subject, departments, onClose, onSaved }) {
  const toast = useToast()
  const editing = Boolean(subject)
  const [values, setValues] = useState({
    code: subject?.code ?? '',
    name: subject?.name ?? '',
    departmentId: subject?.department?.id ?? '',
    creditHours: subject?.credit_hours ?? '',
    status: subject?.status ?? 'active',
  })
  const [errors, setErrors] = useState({})
  const [failure, setFailure] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (field) => (e) => setValues((v) => ({ ...v, [field]: e.target.value }))

  async function submit() {
    const found = {}
    const code = values.code.trim().toUpperCase()
    const name = values.name.trim()
    if (!CODE_PATTERN.test(code)) found.code = 'Use 2 to 20 letters, digits or hyphens, for example CS301.'
    if (name.length < 2 || name.length > 120) found.name = 'Enter a name of 2 to 120 characters.'
    if (!values.departmentId) found.departmentId = 'Choose a department.'
    let credit = null
    if (String(values.creditHours).trim() !== '') {
      credit = Number(values.creditHours)
      if (!Number.isFinite(credit) || credit < 0 || credit > 20 || Math.round(credit * 2) !== credit * 2) found.creditHours = 'Use 0 to 20 in steps of 0.5.'
    }
    setErrors(found)
    setFailure('')
    if (Object.keys(found).length) return
    const body = { code, name, department_id: values.departmentId, credit_hours: credit }
    if (editing) body.status = values.status
    setBusy(true)
    try {
      const saved = editing ? await academicApi.updateSubject(subject.id, body) : await academicApi.createSubject(body)
      toast.push({ title: editing ? 'Subject updated' : 'Subject created', message: `${saved.code} · ${saved.name}`, tone: 'success' })
      onSaved(saved)
    } catch (error) {
      const mapped = fieldErrors(error, { department_id: 'departmentId', credit_hours: 'creditHours' })
      if (Object.keys(mapped).length) setErrors(mapped)
      else setFailure(friendlyError(error))
      setBusy(false)
    }
  }

  const options = [{ value: '', label: 'Choose a department' }]
  for (const d of departments) {
    if (d.status === 'active' || d.id === values.departmentId) options.push({ value: d.id, label: `${d.code} · ${d.name}${d.status === 'active' ? '' : ' (inactive)'}` })
  }

  return (
    <FormModal open onClose={onClose} title={editing ? 'Edit subject' : 'Add subject'} onSubmit={submit} busy={busy} failure={failure}
      submitLabel={editing ? 'Save changes' : 'Create subject'}>
      <div className="grid gap-space-md sm:grid-cols-2">
        <Input label="Code" value={values.code} onChange={set('code')} error={errors.code} placeholder="CS301" />
        <Input label="Credit hours" type="number" inputMode="decimal" step="0.5" min="0" max="20" value={values.creditHours} onChange={set('creditHours')}
          error={errors.creditHours} hint="Optional." />
      </div>
      <Input label="Name" value={values.name} onChange={set('name')} error={errors.name} placeholder="Data Structures" />
      <Select label="Department" value={values.departmentId} onChange={set('departmentId')} options={options} error={errors.departmentId} />
      {editing ? <Select label="Status" value={values.status} onChange={set('status')} options={STATUS_OPTIONS.slice(1)} /> : null}
    </FormModal>
  )
}

export default function SubjectsTab({ canEdit }) {
  const departments = useDepartments()
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('')
  const [departmentId, setDepartmentId] = useState('')
  const q = useDebounced(search.trim())
  const list = usePagedList(academicApi.listSubjects, { filters: { q, status, department_id: departmentId } })
  const [editing, setEditing] = useState(null)

  const columns = [
    { key: 'code', header: 'Code', render: (s) => <span className="font-medium">{s.code}</span> },
    { key: 'name', header: 'Name' },
    { key: 'department', header: 'Department', render: (s) => s.department?.code ?? '—' },
    { key: 'credit_hours', header: 'Credits', numeric: true, render: (s) => (s.credit_hours ?? '—') },
    { key: 'status', header: 'Status', render: (s) => <StatusBadge status={s.status} /> },
    ...(canEdit ? [{ key: 'actions', header: 'Actions', align: 'right', render: (s) => <Button size="sm" variant="ghost" onClick={() => setEditing(s)}>Edit</Button> }] : []),
  ]

  return (
    <>
      <Toolbar action={canEdit ? <Button icon="add" onClick={() => setEditing('new')} disabled={!departments?.length}>Add subject</Button> : null}>
        <SearchBox label="Search subjects" value={search} onChange={setSearch} />
        <CompactSelect label="Filter by department" value={departmentId} onChange={setDepartmentId}
          options={[{ value: '', label: 'All departments' }, ...(departments ?? []).map((d) => ({ value: d.id, label: d.code }))]} />
        <CompactSelect label="Filter by status" value={status} onChange={setStatus} options={STATUS_OPTIONS} />
      </Toolbar>
      {canEdit && departments && departments.length === 0 ? <p className="mb-space-md text-body-sm text-on-surface-variant">Add a department first.</p> : null}
      <Card padding="none">
        <ListError error={list.error} onRetry={list.reload} />
        <DataTable caption="Subjects" columns={columns} rows={list.items} loading={list.loading}
          emptyState={<EmptyState title="No subjects found" description={canEdit ? 'Add subjects so they can be assigned to classes.' : 'Try another filter.'} />} />
        {list.total > list.pageSize ? (
          <div className="border-t border-outline-variant p-space-md">
            <Pagination page={list.page} pageSize={list.pageSize} total={list.total} onPageChange={list.setPage} noun="subjects" />
          </div>
        ) : null}
      </Card>
      {editing && departments ? (
        <SubjectForm subject={editing === 'new' ? null : editing} departments={departments} onClose={() => setEditing(null)}
          onSaved={() => { setEditing(null); list.reload() }} />
      ) : null}
    </>
  )
}
