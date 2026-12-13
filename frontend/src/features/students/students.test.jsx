import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import * as academicApi from '../../api/academic'
import * as authApi from '../../api/auth'
import * as healthApi from '../../api/health'
import * as recordsApi from '../../api/records'
import * as settingsApi from '../../api/settings'
import { apiError, meFixture, renderApp, resetSession } from '../../tests/helpers'

vi.mock('../../api/auth')
vi.mock('../../api/health')
vi.mock('../../api/records')
vi.mock('../../api/settings')
vi.mock('../../api/users')
vi.mock('../../api/academic', async (importOriginal) => {
  const actual = await importOriginal()
  return Object.fromEntries(Object.entries(actual).map(([k, v]) => [k, k === 'listAll' ? v : vi.fn()]))
})

const page = (items, extra = {}) => ({ items, total: items.length, page: 1, page_size: 20, ...extra })
const DEPT = { id: 'd1', code: 'CS', name: 'Computer Science', status: 'active' }
const CLASS = { id: 'c1', class_name: 'CS-301', section: 'A', semester: 5, academic_year: '2026-27', status: 'active', department: DEPT }
const TERM = { id: 't1', label: 'Fall 2026-27', academic_year: '2026-27', is_current: true }
const student = (over = {}) => ({
  id: 's1', student_code: 'STU-2026-0001', full_name: 'Aarav Sharma', email: 'aarav@student.test', phone: null, address: null,
  program: 'B.Tech CSE', semester: 5, enrollment_date: '2026-08-01', status: 'active', account_linked: false,
  department: DEPT, class: CLASS, avg_marks: 92.4, attendance_pct: 96, performance_status: 'Good', ...over,
})
const PROFILE = {
  ...student(),
  term: TERM,
  kpis: {
    attendance: { held: 4, attended: 2, present: 2, absent: 1, leave: 1, pct: 50, threshold: 75, below_threshold: true },
    attendance_all_time: { held: 4, attended: 2, present: 2, absent: 1, leave: 1, pct: 50 },
    assignments: { due: 2, scored: 1, missing: 1, late: 1, on_time: 0, completion_pct: 50, avg_pct: 80 },
    exams: { avg_pct: 60, results: 1, category: 'Average' },
  },
  indicators: [
    { key: 'attendance', label: 'Attendance', status: 'watch', detail: '50% of 4 classes (below the 75% threshold).' },
    { key: 'exams', label: 'Examination results', status: 'on_track', detail: 'Average 60% across 1 result (Average).' },
  ],
  prediction: { status: 'pending', note: 'Predictions appear once a trained model is available.' },
}

function signIn(role = 'admin') {
  authApi.getMe.mockResolvedValue(meFixture({ id: 'u1', role }))
  academicApi.listDepartments.mockResolvedValue(page([DEPT]))
  academicApi.listClasses.mockResolvedValue(page([CLASS]))
  settingsApi.getSettings.mockResolvedValue({ category_thresholds: { at_risk_below: 50, good_from: 70 } })
  recordsApi.getStudentHistory.mockResolvedValue({ student: {}, terms: [] })
  recordsApi.getStudyHours.mockResolvedValue({ items: [], rules: { study_hours_max: 80, study_hours_step: 0.5 } })
}

beforeEach(() => {
  vi.resetAllMocks()
  healthApi.getHealth.mockResolvedValue({ status: 'ok' })
  resetSession()
})

describe('student directory', () => {
  it('lists students with the design columns and the term the figures cover', async () => {
    signIn()
    recordsApi.listStudents.mockResolvedValue(page([student()], { metrics_term: TERM }))
    renderApp('/students', { token: 'live' })
    expect(await screen.findByRole('heading', { level: 1, name: 'Student Directory' })).toBeInTheDocument()
    const table = within(await screen.findByRole('table', { name: 'Students' }))
    expect(await table.findByText('STU-2026-0001')).toBeInTheDocument()
    expect(table.getByRole('link', { name: /Aarav Sharma/ })).toHaveAttribute('href', '/students/s1')
    expect(table.getByText('92.4%')).toBeInTheDocument()
    expect(table.getByText('96%')).toBeInTheDocument()
    expect(table.getByText('Good')).toBeInTheDocument()
    expect(screen.getByText('Marks and attendance cover Fall 2026-27.')).toBeInTheDocument()
  })

  it('keeps filters and the page in the URL', async () => {
    signIn()
    recordsApi.listStudents.mockResolvedValue(page([student()], { total: 45 }))
    const { router } = renderApp('/students?class_id=c1&page=2', { token: 'live' })
    await screen.findByText('STU-2026-0001')
    expect(recordsApi.listStudents).toHaveBeenLastCalledWith(expect.objectContaining({ class_id: 'c1', page: 2, pageSize: 20 }))
    await userEvent.selectOptions(screen.getByLabelText('Filter by status'), 'inactive')
    await waitFor(() => expect(router.state.location.search).toBe('?class_id=c1&status=inactive'))
    await waitFor(() => expect(recordsApi.listStudents).toHaveBeenLastCalledWith(expect.objectContaining({ class_id: 'c1', status: 'inactive', page: 1 })))
  })

  it('adds a student: validates locally, then sends the record without a Student ID', async () => {
    signIn('teacher')
    recordsApi.listStudents.mockResolvedValue(page([]))
    recordsApi.createStudent.mockResolvedValue(student({ id: 's9', student_code: 'STU-2026-0009', full_name: 'Maya Patel' }))
    renderApp('/students', { token: 'live' })
    expect(await screen.findByText('No students yet')).toBeInTheDocument()
    const add = screen.getByRole('button', { name: 'Add Student' })
    await waitFor(() => expect(add).toBeEnabled())
    await userEvent.click(add)
    const form = within(await screen.findByRole('dialog', { name: 'Add student' }))
    await userEvent.click(form.getByRole('button', { name: 'Add student' }))
    expect(form.getByText('Enter the full name (2 to 100 characters).')).toBeInTheDocument()
    expect(recordsApi.createStudent).not.toHaveBeenCalled()
    await userEvent.type(form.getByLabelText('Full name'), 'Maya Patel')
    await userEvent.type(form.getByLabelText('Registered email'), 'maya@student.test')
    await userEvent.type(form.getByLabelText('Program'), 'B.Tech CSE')
    await userEvent.selectOptions(form.getByLabelText('Class'), 'c1')
    await userEvent.clear(form.getByLabelText('Enrollment date'))
    await userEvent.type(form.getByLabelText('Enrollment date'), '2026-08-01')
    await userEvent.click(form.getByRole('button', { name: 'Add student' }))
    await waitFor(() => expect(recordsApi.createStudent).toHaveBeenCalledWith({
      full_name: 'Maya Patel', email: 'maya@student.test', phone: null, address: null, class_id: 'c1', program: 'B.Tech CSE', enrollment_date: '2026-08-01',
    }))
    expect(await screen.findByText('Student added')).toBeInTheDocument()
  })

  it('shows a duplicate email from the server next to the field', async () => {
    signIn()
    recordsApi.listStudents.mockResolvedValue(page([]))
    recordsApi.createStudent.mockRejectedValue(apiError(409, 'CONFLICT', 'A student with this email already exists.', [{ field: 'email', message: 'A student with this email already exists.' }]))
    renderApp('/students', { token: 'live' })
    const add = await screen.findByRole('button', { name: 'Add Student' })
    await waitFor(() => expect(add).toBeEnabled())
    await userEvent.click(add)
    const form = within(await screen.findByRole('dialog'))
    await userEvent.type(form.getByLabelText('Full name'), 'Maya Patel')
    await userEvent.type(form.getByLabelText('Registered email'), 'maya@student.test')
    await userEvent.type(form.getByLabelText('Program'), 'BSc')
    await userEvent.selectOptions(form.getByLabelText('Class'), 'c1')
    await userEvent.click(form.getByRole('button', { name: 'Add student' }))
    expect(await form.findByText('A student with this email already exists.')).toBeInTheDocument()
  })

  it('lets administrators deactivate after confirmation; teachers cannot', async () => {
    signIn()
    recordsApi.listStudents.mockResolvedValue(page([student()]))
    recordsApi.deactivateStudent.mockResolvedValue()
    renderApp('/students', { token: 'live' })
    await userEvent.click(await screen.findByRole('button', { name: 'Deactivate Aarav Sharma' }))
    const dialog = within(await screen.findByRole('dialog', { name: 'Deactivate student?' }))
    expect(dialog.getByText(/Nothing is deleted/)).toBeInTheDocument()
    await userEvent.click(dialog.getByRole('button', { name: 'Deactivate' }))
    await waitFor(() => expect(recordsApi.deactivateStudent).toHaveBeenCalledWith('s1'))
  })

  it('hides Deactivate from teachers', async () => {
    signIn('teacher')
    recordsApi.listStudents.mockResolvedValue(page([student()]))
    renderApp('/students', { token: 'live' })
    await screen.findByText('STU-2026-0001')
    expect(screen.queryByRole('button', { name: 'Deactivate Aarav Sharma' })).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Edit Aarav Sharma' })).toBeInTheDocument()
  })

  it('is not available to students', async () => {
    signIn('student')
    renderApp('/students', { token: 'live' })
    expect(await screen.findByText('You do not have access to this page')).toBeInTheDocument()
    expect(recordsApi.listStudents).not.toHaveBeenCalled()
  })
})

describe('student profile', () => {
  it('shows the header, KPIs and indicators, with ML marked pending and no fabricated CGPA', async () => {
    signIn('teacher')
    recordsApi.getStudent.mockResolvedValue(PROFILE)
    renderApp('/students/s1', { token: 'live' })
    expect(await screen.findByRole('heading', { level: 2, name: 'Aarav Sharma' })).toBeInTheDocument()
    expect(within(screen.getByRole('navigation', { name: 'Breadcrumb' })).getByRole('link', { name: 'Students' })).toHaveAttribute('href', '/students')
    expect(screen.getByText('Student ID: STU-2026-0001')).toBeInTheDocument()
    expect(screen.getByText('Attendance Rate')).toBeInTheDocument()
    expect(screen.getByText('Below 75% threshold')).toBeInTheDocument()
    expect(screen.getByText('1 missing · 1 late')).toBeInTheDocument()
    expect(screen.getByText('Average Exam Score')).toBeInTheDocument()
    expect(screen.getByText('Watch')).toBeInTheDocument()
    expect(screen.getAllByText('Machine learning is pending').length).toBeGreaterThan(0)
    expect(screen.queryByText(/CGPA/)).not.toBeInTheDocument()
    expect(screen.queryByText(/LMS/)).not.toBeInTheDocument()
    expect(recordsApi.getStudent).toHaveBeenCalledWith('s1')
    expect(await screen.findByText('Study hours (self-reported)')).toBeInTheDocument()
  })

  it('switches tabs and loads each section on demand', async () => {
    signIn('admin')
    recordsApi.getStudent.mockResolvedValue(PROFILE)
    recordsApi.getAttendanceSummary.mockResolvedValue({ held: 4, attended: 2, present: 2, absent: 1, leave: 1, overall_pct: 50, threshold: 75,
      below_threshold: true, by_subject: [{ subject: { id: 'x', code: 'CS301', name: 'Data Structures' }, held: 4, attended: 2, pct: 50 }], monthly: [] })
    recordsApi.getStudentAttendance.mockResolvedValue(page([{ id: 'a1', date: '2026-11-16', status: 'absent', subject: { code: 'CS301', name: 'Data Structures' }, recorded_by: { full_name: 'Meera Nair' } }]))
    recordsApi.getStudentResults.mockResolvedValue({ items: [{ id: 'r1', exam_title: 'Midterm', exam_type: 'midterm', subject: { name: 'Data Structures' },
      term: TERM, exam_date: '2026-10-20', marks_obtained: 30, total_marks: 50, pct: 60, category: 'Average' }], total: 1, average_pct: 60, category: 'Average' })
    const { router } = renderApp('/students/s1', { token: 'live' })
    await userEvent.click(await screen.findByRole('tab', { name: 'Attendance' }))
    expect(router.state.location.search).toBe('?tab=attendance')
    expect((await screen.findAllByText('CS301 · Data Structures')).length).toBeGreaterThan(0)
    expect(await screen.findByText('Absent')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('tab', { name: 'Examinations' }))
    expect(await screen.findByText('30 / 50')).toBeInTheDocument()
    expect(screen.getAllByText('Midterm')).toHaveLength(2) // the title and the exam type
  })

  it('explains a student that is not visible to this teacher', async () => {
    signIn('teacher')
    recordsApi.getStudent.mockRejectedValue(apiError(404, 'NOT_FOUND', 'Student not found.'))
    renderApp('/students/s2', { token: 'live' })
    expect(await screen.findByText('Student not found')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Back to students' })).toHaveAttribute('href', '/students')
  })

  it('gives a student their own read-only record at /my-record', async () => {
    signIn('student')
    recordsApi.getStudent.mockResolvedValue({ ...PROFILE, account_linked: true })
    renderApp('/my-record', { token: 'live' })
    expect(await screen.findByRole('heading', { level: 1, name: 'My Academic Record' })).toBeInTheDocument()
    expect(await screen.findByRole('heading', { level: 2, name: 'Aarav Sharma' })).toBeInTheDocument()
    expect(recordsApi.getStudent).toHaveBeenCalledWith('me')
    expect(screen.queryByRole('button', { name: 'Edit student' })).not.toBeInTheDocument()
    expect(screen.queryByText('Study hours (self-reported)')).not.toBeInTheDocument()
  })

  it('tells a student whose account is not linked yet what to do', async () => {
    signIn('student')
    recordsApi.getStudent.mockRejectedValue(apiError(404, 'NOT_FOUND', 'Student record not found.'))
    renderApp('/my-record', { token: 'live' })
    expect(await screen.findByText('No student record is linked to your account')).toBeInTheDocument()
  })
})
