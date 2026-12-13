import { useState } from 'react'
import * as recordsApi from '../../api/records'
import FormModal from '../../components/ui/FormModal'
import Input from '../../components/ui/Input'
import Select from '../../components/ui/Select'
import Textarea from '../../components/ui/Textarea'
import { useToast } from '../../components/ui/useToast'
import { fieldErrors, friendlyError } from '../../lib/errors'
import { classLabel, isoToLocalDateTime, localDateTimeToIso } from '../records/format'
import { useClassDetail } from '../records/useLookups'

const FIELDS = { class_id: 'classId', subject_id: 'subjectId', maximum_marks: 'maximumMarks', term_id: 'deadline' }

/** Create / Edit Assignment (design addition: the export has the button, not the form). Class and subject are fixed once created. */
export default function AssignmentForm({ assignment, classes, onClose, onSaved }) {
  const toast = useToast()
  const editing = Boolean(assignment)
  const [values, setValues] = useState({
    title: assignment?.title ?? '',
    description: assignment?.description ?? '',
    classId: assignment?.class?.id ?? '',
    subjectId: assignment?.subject?.id ?? '',
    maximumMarks: assignment ? String(assignment.maximum_marks) : '',
    deadline: isoToLocalDateTime(assignment?.deadline),
  })
  const [errors, setErrors] = useState({})
  const [failure, setFailure] = useState('')
  const [busy, setBusy] = useState(false)
  const detail = useClassDetail(editing ? null : values.classId)
  const subjects = (detail?.subjects ?? []).filter((s) => s.status === 'active')
  const set = (field) => (e) => setValues((v) => ({ ...v, [field]: e.target.value }))

  async function submit() {
    const found = {}
    const title = values.title.trim()
    const max = Number(values.maximumMarks)
    if (title.length < 2 || title.length > 120) found.title = 'Enter a title of 2 to 120 characters.'
    if (!editing && !values.classId) found.classId = 'Choose a class.'
    if (!editing && !values.subjectId) found.subjectId = 'Choose a subject.'
    if (!(max > 0 && max <= 1000)) found.maximumMarks = 'Enter more than 0 and at most 1000.'
    const deadline = localDateTimeToIso(values.deadline)
    if (!deadline) found.deadline = 'Choose the deadline date and time.'
    if (values.description.length > 2000) found.description = 'Use at most 2000 characters.'
    setErrors(found)
    setFailure('')
    if (Object.keys(found).length) return
    const body = { title, description: values.description.trim() || null, maximum_marks: max, deadline }
    if (!editing) Object.assign(body, { class_id: values.classId, subject_id: values.subjectId })
    setBusy(true)
    try {
      const saved = editing ? await recordsApi.updateAssignment(assignment.id, body) : await recordsApi.createAssignment(body)
      toast.push({ title: editing ? 'Assignment updated' : 'Assignment created', message: saved.title, tone: 'success' })
      onSaved(saved)
    } catch (error) {
      const mapped = fieldErrors(error, FIELDS)
      if (Object.keys(mapped).length) setErrors(mapped)
      else setFailure(friendlyError(error))
      setBusy(false)
    }
  }

  return (
    <FormModal open onClose={onClose} title={editing ? `Edit ${assignment.title}` : 'Create assignment'} onSubmit={submit} busy={busy} failure={failure}
      submitLabel={editing ? 'Save changes' : 'Create assignment'}
      description={editing ? `${classLabel(assignment.class)} · ${assignment.subject?.name}. Class and subject cannot change.` : 'The academic term is taken from the deadline.'}>
      <Input label="Title" value={values.title} onChange={set('title')} error={errors.title} placeholder="Neural Networks Lab 3" />
      {!editing ? (
        <div className="grid gap-space-md sm:grid-cols-2">
          <Select label="Class" value={values.classId} onChange={(e) => setValues((v) => ({ ...v, classId: e.target.value, subjectId: '' }))} error={errors.classId}
            options={[{ value: '', label: 'Choose a class' }, ...classes.map((c) => ({ value: c.id, label: classLabel(c) }))]} />
          <Select label="Subject" value={values.subjectId} onChange={set('subjectId')} error={errors.subjectId} disabled={!subjects.length}
            options={[{ value: '', label: values.classId ? (detail ? 'Choose a subject' : 'Loading…') : 'Choose a class first' }, ...subjects.map((s) => ({ value: s.id, label: `${s.code} · ${s.name}` }))]} />
        </div>
      ) : null}
      <div className="grid gap-space-md sm:grid-cols-2">
        <Input label="Maximum marks" type="number" inputMode="decimal" min="0" step="0.5" value={values.maximumMarks} onChange={set('maximumMarks')} error={errors.maximumMarks} />
        <Input label="Deadline" type="datetime-local" value={values.deadline} onChange={set('deadline')} error={errors.deadline} hint="Your local time." />
      </div>
      <Textarea label="Description" value={values.description} onChange={set('description')} error={errors.description} rows={3} hint="Optional." />
    </FormModal>
  )
}
