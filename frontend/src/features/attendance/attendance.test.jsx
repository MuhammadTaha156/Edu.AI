import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import * as academicApi from '../../api/academic'
import * as authApi from '../../api/auth'
import * as healthApi from '../../api/health'
import * as recordsApi from '../../api/records'
import { apiError, meFixture, renderApp, resetSession } from '../../tests/helpers'
import { localToday } from '../records/format'

vi.mock('../../api/auth')
vi.mock('../../api/health')
vi.mock('../../api/records')
vi.mock('../../api/settings')
vi.mock('../../api/academic', async (importOriginal) => {
  const actual = await importOriginal()
  return Object.fromEntries(Object.entries(actual).map(([k, v]) => [k, k === 'listAll' ? v : vi.fn()]))
})

const page = (items) => ({ items, total: items.length, page: 1, page_size: 100 })
const SUBJECT = { id: 'sub1', code: 'CS301', name: 'Data Structures', status: 'active' }
const CLASS = { id: 'c1', class_name: 'CS-301', section: 'A', semester: 5, academic_year: '2026-27', status: 'active', department: { code: 'CS' } }
const ROSTER = {
  total: 2,
  items: [
    { id: 's1', student_code: 'STU-2026-0001', full_name: 'Aarav Sharma', attendance_pct: 94.2, below_threshold: false },
    { id: 's2', student_code: 'STU-2026-0002', full_name: 'Liam Chen', attendance_pct: 68.5, below_threshold: true },
  ],
}
const SUMMARY = {
  term: { id: 't1', label: 'Fall 2026-27' }, threshold: 75, day: { pct: null },
  low_attendance: { count: 1, students: [{ id: 's2', full_name: 'Liam Chen', pct: 68.5 }] },
  trend: [{ date: '2026-11-12', pct: 75 }, { date: '2026-11-13', pct: 90 }], last_30_days: { pct: 82.5 },
}

function setup(role, saved = []) {
  authApi.getMe.mockResolvedValue(meFixture({ role }))
  academicApi.listClasses.mockResolvedValue(page([CLASS]))
  academicApi.getClass.mockResolvedValue({ ...CLASS, subjects: [SUBJECT], teachers: [] })
  recordsApi.getRoster.mockResolvedValue(ROSTER)
  recordsApi.listAttendance.mockResolvedValue(page(saved))
  recordsApi.getAttendanceClassSummary.mockResolvedValue(SUMMARY)
}

async function chooseClass() {
  renderApp('/attendance', { token: 'live' })
  await waitFor(() => expect(screen.getByLabelText('Select class')).toHaveTextContent('CS-301'))
  await userEvent.selectOptions(screen.getByLabelText('Select class'), 'c1')
  return screen.findByRole('table')
}

beforeEach(() => {
  vi.resetAllMocks()
  healthApi.getHealth.mockResolvedValue({ status: 'ok' })
  resetSession()
})

describe('attendance (teacher)', () => {
  it('loads the roster for the class, subject and today, with KPI cards', async () => {
    setup('teacher')
    const table = within(await chooseClass())
    expect(table.getByText('Aarav Sharma')).toBeInTheDocument()
    expect(table.getByText('68.5%')).toHaveClass('text-error')
    const today = localToday()
    expect(recordsApi.getRoster).toHaveBeenCalledWith('c1', { subject_id: 'sub1' })
    expect(recordsApi.listAttendance).toHaveBeenCalledWith(expect.objectContaining({ class_id: 'c1', subject_id: 'sub1', date_from: today, date_to: today }))
    expect(screen.getByText('1 Student')).toBeInTheDocument()
    expect(screen.getByText('< 75% threshold')).toBeInTheDocument()
    expect(screen.getByText('82.5%')).toBeInTheDocument()
    expect(screen.getByLabelText('Select date')).toHaveAttribute('max', today)
  })

  it('requires every student to be marked, then saves the whole sheet', async () => {
    setup('teacher')
    recordsApi.saveAttendance.mockResolvedValue({ saved: 2, summary: { pct: 50 } })
    await chooseClass()
    const save = screen.getByRole('button', { name: 'Save Attendance' })
    expect(save).toBeDisabled()
    expect(screen.getByText('Mark every student before saving (0 of 2 marked).')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Mark All Present' }))
    expect(screen.getByText('100%')).toBeInTheDocument() // live percentage for the day
    const liam = within(screen.getByRole('radiogroup', { name: 'Attendance for Liam Chen' }))
    await userEvent.click(liam.getByRole('radio', { name: 'Leave' }))
    expect(liam.getByRole('radio', { name: 'Leave' })).toHaveAttribute('aria-checked', 'true')
    expect(screen.getByText('50%')).toBeInTheDocument()
    expect(screen.getByText('Unsaved changes')).toBeInTheDocument()
    await userEvent.click(save)
    await waitFor(() => expect(recordsApi.saveAttendance).toHaveBeenCalledWith({
      class_id: 'c1', subject_id: 'sub1', date: localToday(),
      records: [{ student_id: 's1', status: 'present' }, { student_id: 's2', status: 'leave' }],
    }))
    expect(await screen.findByText('Attendance saved')).toBeInTheDocument()
  })

  it('shows statuses already saved for that day', async () => {
    setup('teacher', [{ id: 'a1', student: { id: 's1' }, status: 'absent' }, { id: 'a2', student: { id: 's2' }, status: 'present' }])
    await chooseClass()
    expect(within(screen.getByRole('radiogroup', { name: 'Attendance for Aarav Sharma' })).getByRole('radio', { name: 'Absent' }))
      .toHaveAttribute('aria-checked', 'true')
    expect(screen.getByText('Saved')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Save Attendance' })).toBeEnabled()
  })

  it('reports a server refusal without losing the sheet', async () => {
    setup('teacher')
    recordsApi.saveAttendance.mockRejectedValue(apiError(422, 'VALIDATION_ERROR', 'The request data is invalid.', [{ field: 'date', message: 'No academic term covers this date.' }]))
    await chooseClass()
    await userEvent.click(screen.getByRole('button', { name: 'Mark All Present' }))
    await userEvent.click(screen.getByRole('button', { name: 'Save Attendance' }))
    expect(await screen.findByText('Attendance not saved')).toBeInTheDocument()
    expect(screen.getByText('Unsaved changes')).toBeInTheDocument()
  })
})

describe('attendance (administrator and student)', () => {
  it('lets administrators view but not record', async () => {
    setup('admin', [{ id: 'a1', student: { id: 's1' }, status: 'present' }])
    await chooseClass()
    expect(screen.queryByRole('button', { name: 'Save Attendance' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Mark All Present' })).not.toBeInTheDocument()
    expect(within(screen.getByRole('radiogroup', { name: 'Attendance for Aarav Sharma' })).getByRole('radio', { name: 'Present' })).toBeDisabled()
    expect(screen.getByText(/Teachers assigned to the class record it/)).toBeInTheDocument()
  })

  it('shows a student only their own attendance', async () => {
    authApi.getMe.mockResolvedValue(meFixture({ role: 'student' }))
    recordsApi.getAttendanceSummary.mockResolvedValue({ held: 5, attended: 3, present: 3, absent: 1, leave: 1, overall_pct: 60, threshold: 75,
      below_threshold: true, by_subject: [], monthly: [] })
    recordsApi.getStudentAttendance.mockResolvedValue(page([]))
    renderApp('/attendance', { token: 'live' })
    expect(await screen.findByText('Overall attendance')).toBeInTheDocument()
    expect(screen.getByText('60%')).toBeInTheDocument()
    expect(recordsApi.getAttendanceSummary).toHaveBeenCalledWith('me')
    expect(academicApi.listClasses).not.toHaveBeenCalled()
  })
})
