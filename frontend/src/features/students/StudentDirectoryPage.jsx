import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import * as recordsApi from '../../api/records'
import Avatar from '../../components/ui/Avatar'
import Button from '../../components/ui/Button'
import Card from '../../components/ui/Card'
import DataTable from '../../components/ui/DataTable'
import EmptyState from '../../components/ui/EmptyState'
import Modal from '../../components/ui/Modal'
import Notice from '../../components/ui/Notice'
import Pagination from '../../components/ui/Pagination'
import { useToast } from '../../components/ui/useToast'
import { useAuth } from '../../hooks/useAuth'
import { useDebounced } from '../../hooks/useDebounced'
import { useUrlPagedList } from '../../hooks/useUrlPagedList'
import { ROLES } from '../../lib/constants'
import { friendlyError } from '../../lib/errors'
import { CategoryBadge, StudentStatusBadge } from '../records/badges'
import { classLabel, pct } from '../records/format'
import { useClasses, useDepartments } from '../records/useLookups'
import { CompactSelect, ListError, SearchBox } from '../structure/shared'
import StudentForm from './StudentForm'

const FILTER_KEYS = ['q', 'department_id', 'class_id', 'semester', 'status', 'performance']
const SEMESTERS = Array.from({ length: 12 }, (_, i) => ({ value: String(i + 1), label: `Semester ${i + 1}` }))

function ConfirmStatus({ student, onClose, onDone }) {
  const toast = useToast()
  const [busy, setBusy] = useState(false)
  const [failure, setFailure] = useState('')
  const deactivating = student.status === 'active'
  async function confirm() {
    setBusy(true)
    setFailure('')
    try {
      if (deactivating) await recordsApi.deactivateStudent(student.id)
      else await recordsApi.updateStudent(student.id, { status: 'active' })
      toast.push({ title: deactivating ? 'Student deactivated' : 'Student reactivated', message: student.full_name, tone: 'success' })
      onDone()
    } catch (error) {
      setFailure(friendlyError(error))
      setBusy(false)
    }
  }
  return (
    <Modal open onClose={busy ? () => {} : onClose} size="sm" title={deactivating ? 'Deactivate student?' : 'Reactivate student?'}
      description={`${student.student_code} · ${student.full_name}`}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={busy}>Cancel</Button>
          <Button variant={deactivating ? 'danger' : 'primary'} onClick={confirm} loading={busy}>{deactivating ? 'Deactivate' : 'Reactivate'}</Button>
        </>
      }>
      <div className="space-y-space-sm">
        <p className="text-body-md text-on-surface">
          {deactivating
            ? 'The student is removed from rosters and cannot receive new attendance or marks. If they have signed up, their sign-in account is deactivated too and their sessions end. Nothing is deleted: records and the audit history stay, and both can be reactivated.'
            : 'The student appears in class rosters again. A sign-in account that was deactivated together with the record is reactivated; an account an administrator disabled separately stays disabled.'}
        </p>
        {failure ? <Notice tone="error">{failure}</Notice> : null}
      </div>
    </Modal>
  )
}

/** Student Directory (design: edu.ai_student_directory) plus a status filter, Deactivate and the Add/Edit form. */
export default function StudentDirectoryPage() {
  const { role } = useAuth()
  const isAdmin = role === ROLES.ADMIN
  const list = useUrlPagedList(recordsApi.listStudents, FILTER_KEYS)
  const departments = useDepartments()
  const classes = useClasses({ status: '' })
  const [search, setSearch] = useState(list.filters.q)
  const debounced = useDebounced(search.trim())
  const { setFilter } = list
  const urlQuery = list.filters.q
  useEffect(() => {
    if (debounced !== urlQuery) setFilter('q', debounced)
    // Only the typed text drives this; a URL change (Back) must not be undone here.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [debounced, setFilter])
  const [dialog, setDialog] = useState(null) // { kind: 'create' | 'edit' | 'status', student? }
  const activeClasses = (classes ?? []).filter((c) => c.status === 'active')
  const filtered = FILTER_KEYS.some((k) => list.filters[k])
  const term = list.extra.metrics_term

  const columns = [
    { key: 'student_code', header: 'Student ID', className: 'whitespace-nowrap', render: (s) => <span className="tabular font-medium">{s.student_code}</span> },
    {
      key: 'full_name',
      header: 'Student name',
      render: (s) => (
        <Link to={`/students/${s.id}`} className="flex min-w-0 items-center gap-space-sm hover:underline">
          <Avatar name={s.full_name} />
          <span className="min-w-0">
            <span className="block font-medium text-on-surface">{s.full_name}</span>
            <span className="block text-body-sm text-on-surface-variant">{s.email}</span>
          </span>
        </Link>
      ),
    },
    { key: 'department', header: 'Department', render: (s) => s.department?.name ?? '—' },
    { key: 'class', header: 'Class', className: 'whitespace-nowrap', render: (s) => classLabel(s.class) },
    { key: 'semester', header: 'Semester', className: 'whitespace-nowrap', render: (s) => `Sem ${s.semester}` },
    { key: 'avg_marks', header: 'Average marks', numeric: true, render: (s) => pct(s.avg_marks) },
    { key: 'attendance_pct', header: 'Attendance %', numeric: true, render: (s) => pct(s.attendance_pct, 0) },
    { key: 'performance_status', header: 'Performance status', render: (s) => <CategoryBadge category={s.performance_status} /> },
    { key: 'status', header: 'Status', render: (s) => <StudentStatusBadge status={s.status} /> },
    {
      key: 'actions',
      header: 'Actions',
      align: 'right',
      render: (s) => (
        <div className="flex justify-end gap-space-xs">
          <Button size="sm" variant="ghost" onClick={() => setDialog({ kind: 'edit', student: s })} aria-label={`Edit ${s.full_name}`}>Edit</Button>
          {isAdmin ? (
            <Button size="sm" variant="ghost" onClick={() => setDialog({ kind: 'status', student: s })}
              aria-label={`${s.status === 'active' ? 'Deactivate' : 'Reactivate'} ${s.full_name}`}>
              {s.status === 'active' ? 'Deactivate' : 'Reactivate'}
            </Button>
          ) : null}
        </div>
      ),
    },
  ]

  const closeAndReload = () => {
    setDialog(null)
    list.reload()
  }

  return (
    <>
      <Card padding="md" className="mb-space-lg">
        <div className="flex items-start justify-between gap-space-md">
          <div className="flex min-w-0 flex-1 flex-wrap items-center gap-space-sm">
            <SearchBox label="Search students by name, ID or email" value={search} onChange={setSearch} />
            <CompactSelect label="Filter by department" value={list.filters.department_id} onChange={(v) => setFilter('department_id', v)}
              options={[{ value: '', label: 'All departments' }, ...(departments ?? []).map((d) => ({ value: d.id, label: d.name }))]} />
            <CompactSelect label="Filter by class" value={list.filters.class_id} onChange={(v) => setFilter('class_id', v)}
              options={[{ value: '', label: 'All classes' }, ...(classes ?? []).map((c) => ({ value: c.id, label: classLabel(c) }))]} />
            <CompactSelect label="Filter by semester" value={list.filters.semester} onChange={(v) => setFilter('semester', v)}
              options={[{ value: '', label: 'All semesters' }, ...SEMESTERS]} />
            <CompactSelect label="Filter by status" value={list.filters.status} onChange={(v) => setFilter('status', v)}
              options={[{ value: '', label: 'All statuses' }, { value: 'active', label: 'Active' }, { value: 'inactive', label: 'Inactive' }]} />
            <CompactSelect label="Filter by performance" value={list.filters.performance} onChange={(v) => setFilter('performance', v)}
              options={[{ value: '', label: 'All performance' }, { value: 'Good', label: 'Good' }, { value: 'Average', label: 'Average' }, { value: 'At Risk', label: 'At Risk' }]} />
          </div>
          <Button icon="add" className="shrink-0" onClick={() => setDialog({ kind: 'create' })} disabled={!classes || activeClasses.length === 0}>Add Student</Button>
        </div>
      </Card>
      <Card padding="none">
        <ListError error={list.error} onRetry={list.reload} />
        <DataTable caption="Students" columns={columns} rows={list.items} loading={list.loading}
          emptyState={
            <EmptyState
              title={filtered ? 'No students match' : 'No students yet'}
              description={filtered ? 'Try another search or filter.' : role === ROLES.TEACHER
                ? 'Students of the classes you teach appear here. Add them with Add Student.'
                : 'Add students to classes with Add Student. They can then register with their Student ID and email.'}
            />
          } />
        <div className="flex flex-wrap items-center justify-between gap-space-sm border-t border-outline-variant p-space-md">
          <p className="text-body-sm text-on-surface-variant">
            {term ? `Marks and attendance cover ${term.label}.` : 'No current term is set, so marks and attendance cover all records.'}
          </p>
          {list.total > list.pageSize ? (
            <Pagination page={list.page} pageSize={list.pageSize} total={list.total} onPageChange={list.setPage} noun="students" />
          ) : null}
        </div>
      </Card>
      {dialog?.kind === 'create' ? <StudentForm classes={activeClasses} onClose={() => setDialog(null)} onSaved={closeAndReload} /> : null}
      {dialog?.kind === 'edit' ? <StudentForm student={dialog.student} classes={activeClasses} onClose={() => setDialog(null)} onSaved={closeAndReload} /> : null}
      {dialog?.kind === 'status' ? <ConfirmStatus student={dialog.student} onClose={() => setDialog(null)} onDone={closeAndReload} /> : null}
    </>
  )
}
