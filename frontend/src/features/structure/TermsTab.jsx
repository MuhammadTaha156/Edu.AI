import { useState } from 'react'
import * as academicApi from '../../api/academic'
import Badge from '../../components/ui/Badge'
import Button from '../../components/ui/Button'
import Card from '../../components/ui/Card'
import Checkbox from '../../components/ui/Checkbox'
import DataTable from '../../components/ui/DataTable'
import EmptyState from '../../components/ui/EmptyState'
import FormModal from '../../components/ui/FormModal'
import Input from '../../components/ui/Input'
import Pagination from '../../components/ui/Pagination'
import Select from '../../components/ui/Select'
import { useToast } from '../../components/ui/useToast'
import { usePagedList } from '../../hooks/usePagedList'
import { fieldErrors, friendlyError } from '../../lib/errors'
import { ListError, Toolbar } from './shared'
import { academicYearError, academicYearFor, formatDate } from './utils'

const TERM_OPTIONS = ['Fall', 'Spring', 'Summer'].map((t) => ({ value: t, label: t }))

function TermForm({ term, onClose, onSaved }) {
  const toast = useToast()
  const editing = Boolean(term)
  const [values, setValues] = useState({
    academicYear: term?.academic_year ?? academicYearFor(),
    term: term?.term ?? 'Fall',
    label: term?.label ?? '',
    startDate: term?.start_date ?? '',
    endDate: term?.end_date ?? '',
    isCurrent: term?.is_current ?? false,
  })
  const [errors, setErrors] = useState({})
  const [failure, setFailure] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (field) => (e) => setValues((v) => ({ ...v, [field]: e.target.type === 'checkbox' ? e.target.checked : e.target.value }))

  async function submit() {
    const found = {}
    if (!editing) {
      const yearError = academicYearError(values.academicYear)
      if (yearError) found.academicYear = yearError
    }
    if (!values.startDate) found.startDate = 'Choose a start date.'
    if (!values.endDate) found.endDate = 'Choose an end date.'
    if (values.startDate && values.endDate && values.endDate <= values.startDate) found.endDate = 'The end date must be after the start date.'
    setErrors(found)
    setFailure('')
    if (Object.keys(found).length) return
    const body = { start_date: values.startDate, end_date: values.endDate, is_current: values.isCurrent }
    if (values.label.trim()) body.label = values.label.trim()
    if (!editing) Object.assign(body, { academic_year: values.academicYear.trim(), term: values.term })
    setBusy(true)
    try {
      const saved = editing ? await academicApi.updateTerm(term.id, body) : await academicApi.createTerm(body)
      toast.push({ title: editing ? 'Term updated' : 'Term created', message: saved.label, tone: 'success' })
      onSaved(saved)
    } catch (error) {
      const mapped = fieldErrors(error, { academic_year: 'academicYear', start_date: 'startDate', end_date: 'endDate', is_current: 'isCurrent' })
      if (Object.keys(mapped).length) setErrors(mapped)
      else setFailure(friendlyError(error))
      setBusy(false)
    }
  }

  return (
    <FormModal open onClose={onClose} title={editing ? `Edit ${term.label}` : 'Add academic term'} onSubmit={submit} busy={busy} failure={failure}
      submitLabel={editing ? 'Save changes' : 'Create term'}
      description={editing ? 'The academic year and term name cannot change. Create a new term instead.' : 'Terms in the same institution cannot overlap.'}>
      <div className="grid gap-space-md sm:grid-cols-2">
        <Input label="Academic year" value={values.academicYear} onChange={set('academicYear')} error={errors.academicYear} disabled={editing} placeholder="2025-26" />
        <Select label="Term" value={values.term} onChange={set('term')} options={TERM_OPTIONS} error={errors.term} disabled={editing} />
        <Input label="Start date" type="date" value={values.startDate} onChange={set('startDate')} error={errors.startDate} />
        <Input label="End date" type="date" value={values.endDate} onChange={set('endDate')} error={errors.endDate} />
      </div>
      <Input label="Label" value={values.label} onChange={set('label')} placeholder={`${values.term} ${values.academicYear}`} hint="Optional. Defaults to the term and year." />
      <Checkbox label="This is the current term (any other current term is switched off)" checked={values.isCurrent} onChange={set('isCurrent')} />
      {errors.isCurrent ? <p role="alert" className="text-body-sm text-error">{errors.isCurrent}</p> : null}
    </FormModal>
  )
}

export default function TermsTab({ canEdit }) {
  const list = usePagedList(academicApi.listTerms)
  const [editing, setEditing] = useState(null)

  const columns = [
    { key: 'label', header: 'Term', render: (t) => <span className="font-medium">{t.label}</span> },
    { key: 'academic_year', header: 'Academic year' },
    { key: 'start_date', header: 'Starts', render: (t) => formatDate(t.start_date) },
    { key: 'end_date', header: 'Ends', render: (t) => formatDate(t.end_date) },
    { key: 'is_current', header: 'Status', render: (t) => (t.is_current ? <Badge variant="primary" dot>Current</Badge> : <span className="text-on-surface-variant">—</span>) },
    ...(canEdit ? [{ key: 'actions', header: 'Actions', align: 'right', render: (t) => <Button size="sm" variant="ghost" onClick={() => setEditing(t)}>Edit</Button> }] : []),
  ]

  return (
    <>
      <Toolbar action={canEdit ? <Button icon="add" onClick={() => setEditing('new')}>Add term</Button> : null}>
        <p className="text-body-sm text-on-surface-variant">Newest first. Exactly one term can be current.</p>
      </Toolbar>
      <Card padding="none">
        <ListError error={list.error} onRetry={list.reload} />
        <DataTable caption="Academic terms" columns={columns} rows={list.items} loading={list.loading}
          emptyState={<EmptyState title="No academic terms yet" description={canEdit ? 'Add a term before creating classes for its academic year.' : 'An administrator has not added any terms yet.'} />} />
        {list.total > list.pageSize ? (
          <div className="border-t border-outline-variant p-space-md">
            <Pagination page={list.page} pageSize={list.pageSize} total={list.total} onPageChange={list.setPage} noun="terms" />
          </div>
        ) : null}
      </Card>
      {editing ? (
        <TermForm term={editing === 'new' ? null : editing} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); list.reload() }} />
      ) : null}
    </>
  )
}
