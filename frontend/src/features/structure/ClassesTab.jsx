import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import * as academicApi from '../../api/academic'
import * as recordsApi from '../../api/records'
import { listAll } from '../../api/academic'
import * as usersApi from '../../api/users'
import Badge from '../../components/ui/Badge'
import Button from '../../components/ui/Button'
import Card from '../../components/ui/Card'
import CheckboxList from '../../components/ui/CheckboxList'
import DataTable from '../../components/ui/DataTable'
import EmptyState from '../../components/ui/EmptyState'
import FormModal from '../../components/ui/FormModal'
import Input from '../../components/ui/Input'
import Modal from '../../components/ui/Modal'
import Notice from '../../components/ui/Notice'
import Pagination from '../../components/ui/Pagination'
import Select from '../../components/ui/Select'
import Skeleton from '../../components/ui/Skeleton'
import { useToast } from '../../components/ui/useToast'
import { useDebounced } from '../../hooks/useDebounced'
import { usePagedList } from '../../hooks/usePagedList'
import { fieldErrors, friendlyError } from '../../lib/errors'
import { CategoryBadge } from '../records/badges'
import { pct } from '../records/format'
import { useLoad } from '../records/useLoad'
import { CompactSelect, ListError, SearchBox, StatusBadge, Toolbar } from './shared'
import { STATUS_OPTIONS } from './utils'

const NAME_PATTERN = /^[A-Za-z0-9][A-Za-z0-9 \-_/.&]*$/
const SECTION_PATTERN = /^[A-Z0-9-]{1,10}$/
const SEMESTERS = Array.from({ length: 12 }, (_, i) => i + 1)

/** Departments and the academic years that have terms (a class can only use those years). */
function useLookups() {
  const [lookups, setLookups] = useState(null)
  useEffect(() => {
    let live = true
    Promise.all([listAll(academicApi.listDepartments), listAll(academicApi.listTerms)])
      .then(([departments, terms]) => {
        const years = [...new Set(terms.map((t) => t.academic_year))].sort().reverse()
        if (live) setLookups({ departments, years })
      })
      .catch(() => live && setLookups({ departments: [], years: [] }))
    return () => {
      live = false
    }
  }, [])
  return lookups
}

/** All teacher accounts (for the administrator's teacher filter). */
function useTeachers(enabled) {
  const [teachers, setTeachers] = useState(null)
  useEffect(() => {
    if (!enabled) return undefined
    let live = true
    listAll(usersApi.listUsers, { role: 'teacher' }).then((t) => live && setTeachers(t)).catch(() => live && setTeachers([]))
    return () => {
      live = false
    }
  }, [enabled])
  return teachers
}

/** Active teachers and active subjects for the pickers. */
function usePickers() {
  const [pickers, setPickers] = useState(null)
  useEffect(() => {
    let live = true
    Promise.all([listAll(usersApi.listUsers, { role: 'teacher', status: 'active' }), listAll(academicApi.listSubjects, { status: 'active' })])
      .then(([teachers, subjects]) => live && setPickers({ teachers, subjects }))
      .catch(() => live && setPickers({ teachers: [], subjects: [], failed: true }))
    return () => {
      live = false
    }
  }, [])
  return pickers
}

/** Loads the full class (teachers and subjects) for the detail view and the edit form. */
function useClassDetail(id) {
  const [state, setState] = useState({ id: null, data: null, error: null })
  useEffect(() => {
    if (!id) return undefined
    let live = true
    academicApi
      .getClass(id)
      .then((data) => live && setState({ id, data, error: null }))
      .catch((error) => live && setState({ id, data: null, error }))
    return () => {
      live = false
    }
  }, [id])
  return state.id === id ? state : { id, data: null, error: null }
}

function teacherOptions(active, current = []) {
  const options = active.map((t) => ({ value: t.id, label: t.full_name, hint: t.email }))
  for (const t of current) {
    if (!options.some((o) => o.value === t.id)) options.unshift({ value: t.id, label: t.full_name, hint: `${t.email} · no longer an active teacher` })
  }
  return options
}

function subjectOptions(active, current = []) {
  const options = active.map((s) => ({ value: s.id, label: `${s.code} · ${s.name}`, hint: s.department?.code }))
  for (const s of current) {
    if (!options.some((o) => o.value === s.id)) options.unshift({ value: s.id, label: `${s.code} · ${s.name}`, hint: 'inactive subject' })
  }
  return options
}

function ClassForm({ klass, lookups, onClose, onSaved }) {
  const toast = useToast()
  const editing = Boolean(klass)
  const pickers = usePickers()
  const [values, setValues] = useState({
    className: klass?.class_name ?? '',
    section: klass?.section ?? '',
    departmentId: klass?.department?.id ?? '',
    semester: String(klass?.semester ?? 1),
    academicYear: klass?.academic_year ?? lookups.years[0] ?? '',
    teacherIds: klass?.teachers?.map((t) => t.id) ?? [],
    subjectIds: klass?.subjects?.map((s) => s.id) ?? [],
    status: klass?.status ?? 'active',
  })
  const [errors, setErrors] = useState({})
  const [failure, setFailure] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (field) => (e) => setValues((v) => ({ ...v, [field]: e.target.value }))

  async function submit() {
    const found = {}
    const className = values.className.trim()
    const section = values.section.trim().toUpperCase()
    if (className.length < 2 || className.length > 40 || !NAME_PATTERN.test(className)) {
      found.className = 'Use 2 to 40 characters: letters, digits, spaces and - _ / . &'
    }
    if (!SECTION_PATTERN.test(section)) found.section = 'Use up to 10 letters, digits or hyphens, for example A.'
    if (!values.departmentId) found.departmentId = 'Choose a department.'
    if (!values.academicYear) found.academicYear = 'Choose an academic year.'
    if (values.teacherIds.length > 20) found.teacherIds = 'Assign at most 20 teachers.'
    if (values.subjectIds.length > 30) found.subjectIds = 'Assign at most 30 subjects.'
    setErrors(found)
    setFailure('')
    if (Object.keys(found).length) return
    const body = {
      class_name: className,
      section,
      department_id: values.departmentId,
      semester: Number(values.semester),
      academic_year: values.academicYear,
      teacher_ids: values.teacherIds,
      subject_ids: values.subjectIds,
    }
    if (editing) body.status = values.status
    setBusy(true)
    try {
      const saved = editing ? await academicApi.updateClass(klass.id, body) : await academicApi.createClass(body)
      toast.push({ title: editing ? 'Class updated' : 'Class created', message: `${saved.class_name} · Section ${saved.section}`, tone: 'success' })
      onSaved(saved)
    } catch (error) {
      const mapped = fieldErrors(error, {
        class_name: 'className',
        department_id: 'departmentId',
        academic_year: 'academicYear',
        teacher_ids: 'teacherIds',
        subject_ids: 'subjectIds',
      })
      if (Object.keys(mapped).length) setErrors(mapped)
      else setFailure(friendlyError(error))
      setBusy(false)
    }
  }

  const departmentOptions = [{ value: '', label: 'Choose a department' }]
  for (const d of lookups.departments) {
    if (d.status === 'active' || d.id === values.departmentId) {
      departmentOptions.push({ value: d.id, label: `${d.code} · ${d.name}${d.status === 'active' ? '' : ' (inactive)'}` })
    }
  }
  const years = [...lookups.years]
  if (values.academicYear && !years.includes(values.academicYear)) years.unshift(values.academicYear)

  return (
    <FormModal open onClose={onClose} title={editing ? `Edit ${klass.class_name} · ${klass.section}` : 'Add class'} onSubmit={submit} busy={busy}
      failure={failure} size="lg" submitLabel={editing ? 'Save changes' : 'Create class'}
      description="Only active teachers and subjects can be newly assigned. Existing assignments stay until you remove them.">
      <div className="grid gap-space-md sm:grid-cols-2">
        <Input label="Class name" value={values.className} onChange={set('className')} error={errors.className} placeholder="BSCS" />
        <Input label="Section" value={values.section} onChange={set('section')} error={errors.section} placeholder="A" hint="Stored in capitals." />
        <Select label="Department" value={values.departmentId} onChange={set('departmentId')} options={departmentOptions} error={errors.departmentId} />
        <Select label="Semester" value={values.semester} onChange={set('semester')} options={SEMESTERS.map((s) => ({ value: String(s), label: `Semester ${s}` }))}
          error={errors.semester} />
        <Select label="Academic year" value={values.academicYear} onChange={set('academicYear')} error={errors.academicYear}
          options={years.length ? years.map((y) => ({ value: y, label: y })) : [{ value: '', label: 'No academic terms yet' }]}
          hint="Only years that have an academic term." />
        {editing ? <Select label="Status" value={values.status} onChange={set('status')} options={STATUS_OPTIONS.slice(1)} /> : null}
      </div>
      {pickers === null ? (
        <Skeleton className="h-40 w-full" />
      ) : (
        <>
          {pickers.failed ? <Notice tone="warning">Teachers and subjects could not be loaded. Close the form and try again.</Notice> : null}
          <CheckboxList label="Teachers" options={teacherOptions(pickers.teachers, klass?.teachers)} value={values.teacherIds}
            onChange={(teacherIds) => setValues((v) => ({ ...v, teacherIds }))} error={errors.teacherIds}
            emptyText="No active teacher accounts. Create them under Users & Teachers." />
          <CheckboxList label="Subjects" options={subjectOptions(pickers.subjects, klass?.subjects)} value={values.subjectIds}
            onChange={(subjectIds) => setValues((v) => ({ ...v, subjectIds }))} error={errors.subjectIds}
            emptyText="No active subjects. Add them in the Subjects tab." />
        </>
      )}
    </FormModal>
  )
}

/** Loads the full class, then shows the edit form. */
function EditClass({ id, lookups, onClose, onSaved }) {
  const detail = useClassDetail(id)
  if (detail.data) return <ClassForm klass={detail.data} lookups={lookups} onClose={onClose} onSaved={onSaved} />
  return (
    <Modal open onClose={onClose} title="Edit class">
      {detail.error ? <Notice tone="error">{friendlyError(detail.error)}</Notice> : <Skeleton className="h-40 w-full" />}
    </Modal>
  )
}

/** Active students with their attendance % and average marks in the current term (GET /classes/{id}/students). */
function ClassRoster({ classId }) {
  const roster = useLoad(() => recordsApi.getRoster(classId), [classId])
  return (
    <section>
      <h3 className="mb-space-xs text-label-lg text-on-surface">Students{roster.data ? ` (${roster.data.total})` : ''}</h3>
      {roster.error ? <Notice tone="error">{friendlyError(roster.error)}</Notice> : null}
      {roster.loading ? <Skeleton className="h-20 w-full" /> : null}
      {roster.data && roster.data.items.length === 0 ? <p className="text-body-sm text-on-surface-variant">No active students are enrolled.</p> : null}
      {roster.data && roster.data.items.length ? (
        <>
          <ul className="divide-y divide-outline-variant rounded-lg border border-outline-variant">
            {roster.data.items.map((s) => (
              <li key={s.id} className="flex flex-wrap items-center justify-between gap-space-sm px-space-sm py-2 text-body-md">
                <Link to={`/students/${s.id}`} className="min-w-0 hover:underline">
                  <span className="tabular text-body-sm text-on-surface-variant">{s.student_code}</span> {s.full_name}
                </Link>
                <span className="flex items-center gap-space-sm text-body-sm">
                  <span className={s.below_threshold ? 'tabular text-error' : 'tabular text-on-surface-variant'}>Attendance {pct(s.attendance_pct)}</span>
                  <span className="tabular text-on-surface-variant">Avg {pct(s.avg_marks)}</span>
                  <CategoryBadge category={s.performance_status} />
                </span>
              </li>
            ))}
          </ul>
          <p className="mt-space-xs text-body-sm text-on-surface-variant">{roster.data.term ? `Figures for ${roster.data.term.label}.` : 'No current term: figures cover all records.'}</p>
        </>
      ) : null}
    </section>
  )
}

function ClassDetail({ id, canEdit, onEdit, onClose }) {
  const { data, error } = useClassDetail(id)
  return (
    <Modal open onClose={onClose} size="lg" title={data ? `${data.class_name} · Section ${data.section}` : 'Class'}
      description={data ? `${data.department?.name ?? 'Unknown department'} · Semester ${data.semester} · ${data.academic_year}` : undefined}
      footer={canEdit && data ? <Button onClick={() => onEdit(data.id)}>Edit class</Button> : <Button variant="secondary" onClick={onClose}>Close</Button>}>
      {error ? <Notice tone="error">{friendlyError(error)}</Notice> : null}
      {!data && !error ? <Skeleton className="h-40 w-full" /> : null}
      {data ? (
        <div className="space-y-space-lg">
          <div className="flex flex-wrap items-center gap-space-sm">
            <StatusBadge status={data.status} />
            <Badge>{data.student_count} {data.student_count === 1 ? 'student' : 'students'}</Badge>
          </div>
          <section>
            <h3 className="mb-space-xs text-label-lg text-on-surface">Teachers ({data.teachers.length})</h3>
            {data.teachers.length ? (
              <ul className="divide-y divide-outline-variant rounded-lg border border-outline-variant">
                {data.teachers.map((t) => (
                  <li key={t.id} className="flex items-center justify-between gap-space-sm px-space-sm py-2 text-body-md">
                    <span>{t.full_name} <span className="text-body-sm text-on-surface-variant">{t.email}</span></span>
                    {t.account_status !== 'active' ? <Badge>Inactive account</Badge> : null}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-body-sm text-on-surface-variant">No teachers assigned.</p>
            )}
          </section>
          <section>
            <h3 className="mb-space-xs text-label-lg text-on-surface">Subjects ({data.subjects.length})</h3>
            {data.subjects.length ? (
              <ul className="flex flex-wrap gap-space-xs">
                {data.subjects.map((s) => (
                  <li key={s.id}>
                    <Badge variant={s.status === 'active' ? 'primary' : 'neutral'}>{s.code} · {s.name}</Badge>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-body-sm text-on-surface-variant">No subjects assigned.</p>
            )}
          </section>
          <ClassRoster classId={data.id} />
        </div>
      ) : null}
    </Modal>
  )
}

export default function ClassesTab({ canEdit }) {
  const lookups = useLookups()
  const [search, setSearch] = useState('')
  const [departmentId, setDepartmentId] = useState('')
  const [academicYear, setAcademicYear] = useState('')
  const [semester, setSemester] = useState('')
  const [status, setStatus] = useState('')
  const [teacherId, setTeacherId] = useState('')
  const teachers = useTeachers(canEdit)
  const q = useDebounced(search.trim())
  const list = usePagedList(academicApi.listClasses, { filters: { q, department_id: departmentId, academic_year: academicYear, semester, status, teacher_id: teacherId } })
  const [viewing, setViewing] = useState(null) // class id
  const [editing, setEditing] = useState(null) // null | 'new' | class id
  const filtered = Boolean(q || departmentId || academicYear || semester || status || teacherId)

  const columns = [
    { key: 'class_name', header: 'Class', render: (c) => <span className="font-medium">{c.class_name}</span> },
    { key: 'section', header: 'Section' },
    { key: 'department', header: 'Department', render: (c) => c.department?.code ?? '—' },
    { key: 'semester', header: 'Semester', numeric: true },
    { key: 'academic_year', header: 'Year' },
    { key: 'teacher_count', header: 'Teachers', numeric: true },
    { key: 'subject_count', header: 'Subjects', numeric: true },
    { key: 'student_count', header: 'Students', numeric: true },
    { key: 'status', header: 'Status', render: (c) => <StatusBadge status={c.status} /> },
    {
      key: 'actions',
      header: 'Actions',
      align: 'right',
      render: (c) => (
        <div className="flex justify-end gap-space-xs">
          <Button size="sm" variant="ghost" onClick={() => setViewing(c.id)} aria-label={`View ${c.class_name} section ${c.section}`}>View</Button>
          {canEdit ? <Button size="sm" variant="ghost" onClick={() => setEditing(c.id)} aria-label={`Edit ${c.class_name} section ${c.section}`}>Edit</Button> : null}
        </div>
      ),
    },
  ]

  const cannotCreate = lookups && (!lookups.departments.some((d) => d.status === 'active') || lookups.years.length === 0)
  const saved = () => {
    setEditing(null)
    list.reload()
  }

  return (
    <>
      <Toolbar action={canEdit ? <Button icon="add" onClick={() => setEditing('new')} disabled={!lookups || cannotCreate}>Add class</Button> : null}>
        <SearchBox label="Search classes" value={search} onChange={setSearch} />
        <CompactSelect label="Filter by department" value={departmentId} onChange={setDepartmentId}
          options={[{ value: '', label: 'All departments' }, ...(lookups?.departments ?? []).map((d) => ({ value: d.id, label: d.code }))]} />
        <CompactSelect label="Filter by academic year" value={academicYear} onChange={setAcademicYear}
          options={[{ value: '', label: 'All years' }, ...(lookups?.years ?? []).map((y) => ({ value: y, label: y }))]} />
        <CompactSelect label="Filter by semester" value={semester} onChange={setSemester}
          options={[{ value: '', label: 'All semesters' }, ...SEMESTERS.map((s) => ({ value: String(s), label: `Semester ${s}` }))]} />
        <CompactSelect label="Filter by status" value={status} onChange={setStatus} options={STATUS_OPTIONS} />
        {canEdit ? (
          <CompactSelect label="Filter by teacher" value={teacherId} onChange={setTeacherId}
            options={[{ value: '', label: 'All teachers' }, ...(teachers ?? []).map((u) => ({ value: u.id, label: u.full_name }))]} />
        ) : null}
      </Toolbar>
      {canEdit && cannotCreate ? (
        <p className="mb-space-md text-body-sm text-on-surface-variant">Add an active department and an academic term before creating classes.</p>
      ) : null}
      <Card padding="none">
        <ListError error={list.error} onRetry={list.reload} />
        <DataTable caption="Classes" columns={columns} rows={list.items} loading={list.loading}
          emptyState={
            <EmptyState
              title={filtered ? 'No classes match' : canEdit ? 'No classes yet' : 'No classes assigned to you'}
              description={filtered ? 'Try another filter.' : canEdit ? 'Create a class and assign its teachers and subjects.' : 'An administrator assigns teachers to classes.'}
            />
          } />
        {list.total > list.pageSize ? (
          <div className="border-t border-outline-variant p-space-md">
            <Pagination page={list.page} pageSize={list.pageSize} total={list.total} onPageChange={list.setPage} noun="classes" />
          </div>
        ) : null}
      </Card>
      {viewing ? (
        <ClassDetail id={viewing} canEdit={canEdit} onClose={() => setViewing(null)} onEdit={(id) => { setViewing(null); setEditing(id) }} />
      ) : null}
      {editing === 'new' && lookups ? <ClassForm klass={null} lookups={lookups} onClose={() => setEditing(null)} onSaved={saved} /> : null}
      {editing && editing !== 'new' && lookups ? <EditClass id={editing} lookups={lookups} onClose={() => setEditing(null)} onSaved={saved} /> : null}
    </>
  )
}
