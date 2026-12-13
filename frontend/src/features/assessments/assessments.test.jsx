import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import * as academicApi from '../../api/academic'
import * as authApi from '../../api/auth'
import * as healthApi from '../../api/health'
import * as recordsApi from '../../api/records'
import * as settingsApi from '../../api/settings'
import { meFixture, renderApp, resetSession } from '../../tests/helpers'

vi.mock('../../api/auth')
vi.mock('../../api/health')
vi.mock('../../api/records')
vi.mock('../../api/settings')
vi.mock('../../api/academic', async (importOriginal) => {
  const actual = await importOriginal()
  return Object.fromEntries(Object.entries(actual).map(([k, v]) => [k, k === 'listAll' ? v : vi.fn()]))
})

const ME = 'u1'
const page = (items) => ({ items, total: items.length, page: 1, page_size: 20 })
const SUBJECT = { id: 'sub1', code: 'CS301', name: 'Data Structures', status: 'active' }
const CLASS = { id: 'c1', class_name: 'CS-301', section: 'A', semester: 5, academic_year: '2026-27', status: 'active' }
const TERM = { id: 't1', label: 'Fall 2026-27', academic_year: '2026-27', is_current: true }
const ROSTER = [
  { id: 's1', student_code: 'STU-2026-0001', full_name: 'Aarav Sharma' },
  { id: 's2', student_code: 'STU-2026-0002', full_name: 'Maya Lin' },
]
const assignment = (over = {}) => ({
  id: 'a1', title: 'Neural Networks Lab 3', class: CLASS, subject: SUBJECT, term: TERM, maximum_marks: 20,
  deadline: '2026-11-25T17:00:00+00:00', status: 'active', scored: 1, scored_active: 1, roster_size: 2, avg_pct: 86.4, late: 0,
  created_by: { id: ME, full_name: 'Meera Nair' }, ...over,
})

function setup(role) {
  authApi.getMe.mockResolvedValue(meFixture({ id: ME, role }))
  academicApi.listClasses.mockResolvedValue(page([CLASS]))
  academicApi.getClass.mockResolvedValue({ ...CLASS, subjects: [SUBJECT], teachers: [] })
  academicApi.listTerms.mockResolvedValue(page([TERM]))
  settingsApi.getSettings.mockResolvedValue({ category_thresholds: { at_risk_below: 50, good_from: 70 } })
  recordsApi.listAssignments.mockResolvedValue(page([assignment()]))
  recordsApi.listExamSessions.mockResolvedValue(page([]))
  recordsApi.getRoster.mockResolvedValue({ items: ROSTER, total: 2 })
}

beforeEach(() => {
  vi.resetAllMocks()
  healthApi.getHealth.mockResolvedValue({ status: 'ok' })
  resetSession()
})

describe('assignments', () => {
  it('lists assignments with the derived status and a class-wise chart', async () => {
    setup('teacher')
    renderApp('/assignments', { token: 'live' })
    expect(await screen.findByRole('heading', { level: 1, name: 'Assignments' })).toBeInTheDocument()
    expect(await screen.findByRole('tab', { name: 'Assignments' })).toHaveAttribute('aria-selected', 'true')
    const table = within(await screen.findByRole('table', { name: 'Assignments' }))
    expect(await table.findByText('Neural Networks Lab 3')).toBeInTheDocument()
    expect(table.getByText('86.4%')).toBeInTheDocument()
    expect(table.getByText('Active')).toBeInTheDocument()
    expect(table.getByText('1/2')).toBeInTheDocument()
    expect(await screen.findByText('Class-wise Performance')).toBeInTheDocument()
  })

  it('creates an assignment with the deadline as an ISO time', async () => {
    setup('teacher')
    recordsApi.createAssignment.mockResolvedValue(assignment({ id: 'a2', title: 'Lab 4' }))
    renderApp('/assignments', { token: 'live' })
    const create = await screen.findByRole('button', { name: 'Create Assignment' })
    await waitFor(() => expect(create).toBeEnabled())
    await userEvent.click(create)
    const form = within(await screen.findByRole('dialog', { name: 'Create assignment' }))
    await userEvent.click(form.getByRole('button', { name: 'Create assignment' }))
    expect(form.getByText('Enter a title of 2 to 120 characters.')).toBeInTheDocument()
    await userEvent.type(form.getByLabelText('Title'), 'Lab 4')
    await userEvent.selectOptions(form.getByLabelText('Class'), 'c1')
    await waitFor(() => expect(form.getByLabelText('Subject')).toBeEnabled())
    await userEvent.selectOptions(form.getByLabelText('Subject'), 'sub1')
    await userEvent.type(form.getByLabelText('Maximum marks'), '25')
    await userEvent.type(form.getByLabelText('Deadline'), '2026-11-30T17:00')
    await userEvent.click(form.getByRole('button', { name: 'Create assignment' }))
    await waitFor(() => expect(recordsApi.createAssignment).toHaveBeenCalledWith({
      title: 'Lab 4', description: null, maximum_marks: 25, deadline: new Date('2026-11-30T17:00').toISOString(), class_id: 'c1', subject_id: 'sub1',
    }))
  })

  it('enters marks: rejects values above the maximum and sends only changes', async () => {
    setup('teacher')
    recordsApi.getAssignment.mockResolvedValue({
      ...assignment(),
      scores: [
        { student: { ...ROSTER[0] }, enrolled: true, marks_obtained: 18, submitted_at: null, late: false },
        { student: { ...ROSTER[1] }, enrolled: true, marks_obtained: null, submitted_at: null, late: false },
      ],
    })
    recordsApi.saveAssignmentScores.mockResolvedValue({ saved: { added: 1, changed: 0, removed: 0 } })
    renderApp('/assignments', { token: 'live' })
    await userEvent.click(await screen.findByRole('button', { name: 'Enter marks for Neural Networks Lab 3' }))
    const dialog = within(await screen.findByRole('dialog', { name: 'Marks: Neural Networks Lab 3' }))
    const maya = await dialog.findByLabelText('Marks for Maya Lin')
    expect(dialog.getByLabelText('Marks for Aarav Sharma')).toHaveValue(18)
    expect(dialog.getByText('Good')).toBeInTheDocument() // 18 / 20 = 90 %
    await userEvent.type(maya, '21')
    await userEvent.click(dialog.getByRole('button', { name: 'Save Marks' }))
    expect(dialog.getByText('At most 20.')).toBeInTheDocument()
    expect(recordsApi.saveAssignmentScores).not.toHaveBeenCalled()
    await userEvent.clear(maya)
    await userEvent.type(maya, '9')
    expect(dialog.getByText('At Risk')).toBeInTheDocument() // 45 %
    await userEvent.click(dialog.getByRole('button', { name: 'Save Marks' }))
    await waitFor(() => expect(recordsApi.saveAssignmentScores).toHaveBeenCalledWith('a1', [{ student_id: 's2', marks_obtained: 9, submitted_at: null }]))
  })

  it('administrators view marks but cannot create or edit', async () => {
    setup('admin')
    renderApp('/assignments', { token: 'live' })
    await screen.findByText('Neural Networks Lab 3')
    expect(screen.queryByRole('button', { name: 'Create Assignment' })).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'View marks for Neural Networks Lab 3' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Edit Neural Networks Lab 3' })).not.toBeInTheDocument()
  })

  it('students see their own assignments, read-only', async () => {
    authApi.getMe.mockResolvedValue(meFixture({ role: 'student' }))
    recordsApi.getStudentAssignments.mockResolvedValue({ items: [{ ...assignment(), marks_obtained: 16, pct: 80, category: 'Good', state: 'late' }], total: 1, average_pct: 80 })
    renderApp('/assignments', { token: 'live' })
    expect(await screen.findByText('Graded (late)')).toBeInTheDocument()
    expect(screen.getByText('16 / 20')).toBeInTheDocument()
    expect(recordsApi.getStudentAssignments).toHaveBeenCalledWith('me')
    expect(recordsApi.listAssignments).not.toHaveBeenCalled()
  })
})

describe('examinations', () => {
  it('adds examination results in two steps', async () => {
    setup('teacher')
    recordsApi.createExamSession.mockResolvedValue({ exam_group_id: 'g1', saved: 1, avg_pct: 80 })
    const { router } = renderApp('/assignments', { token: 'live' })
    await userEvent.click(await screen.findByRole('tab', { name: 'Examinations' }))
    expect(router.state.location.pathname).toBe('/examinations')
    const add = await screen.findByRole('button', { name: 'Add Examination Results' })
    await waitFor(() => expect(add).toBeEnabled())
    await userEvent.click(add)
    const dialog = within(await screen.findByRole('dialog', { name: 'Add Examination Results' }))
    await userEvent.click(dialog.getByRole('button', { name: 'Next: enter marks' }))
    expect(dialog.getByText('Choose a class.')).toBeInTheDocument()
    await userEvent.selectOptions(dialog.getByLabelText('Class'), 'c1')
    await waitFor(() => expect(dialog.getByLabelText('Subject')).toBeEnabled())
    await userEvent.selectOptions(dialog.getByLabelText('Subject'), 'sub1')
    await userEvent.selectOptions(dialog.getByLabelText('Exam type'), 'quiz')
    await userEvent.type(dialog.getByLabelText('Exam title'), 'Quiz 1')
    await userEvent.clear(dialog.getByLabelText('Exam date'))
    await userEvent.type(dialog.getByLabelText('Exam date'), '2026-11-10')
    await userEvent.type(dialog.getByLabelText('Total marks'), '10')
    expect(dialog.getByLabelText('Academic term')).toHaveValue('t1')
    await userEvent.click(dialog.getByRole('button', { name: 'Next: enter marks' }))
    await userEvent.type(await dialog.findByLabelText('Marks for Aarav Sharma'), '8')
    await userEvent.click(dialog.getByRole('button', { name: 'Save results' }))
    await waitFor(() => expect(recordsApi.createExamSession).toHaveBeenCalledWith({
      class_id: 'c1', subject_id: 'sub1', term_id: 't1', exam_type: 'quiz', exam_title: 'Quiz 1', exam_date: '2026-11-10', total_marks: 10,
      records: [{ student_id: 's1', marks_obtained: 8 }],
    }))
    expect(await screen.findByText('Results saved')).toBeInTheDocument()
  })

  it('administrators correct an existing mark with a reason', async () => {
    setup('admin')
    recordsApi.listExamSessions.mockResolvedValue(page([{ exam_group_id: 'g1', exam_title: 'Midterm', exam_type: 'midterm', subject: SUBJECT, class: CLASS,
      exam_date: '2026-10-20', total_marks: 50, recorded: 2, roster_size: 2, avg_pct: 70, status: 'completed' }]))
    recordsApi.getExamSession.mockResolvedValue({ exam_group_id: 'g1', exam_title: 'Midterm', exam_type: 'midterm', subject: SUBJECT, class: CLASS,
      exam_date: '2026-10-20', total_marks: 50, recorded: 2, roster_size: 2, avg_pct: 70, status: 'completed',
      results: [{ student: ROSTER[0], enrolled: true, record_id: 'r1', marks_obtained: 30 }, { student: ROSTER[1], enrolled: true, record_id: 'r2', marks_obtained: 40 }] })
    recordsApi.correctRecord.mockResolvedValue({})
    renderApp('/examinations', { token: 'live' })
    expect(screen.queryByRole('button', { name: 'Add Examination Results' })).not.toBeInTheDocument()
    await userEvent.click(await screen.findByRole('button', { name: 'Open results for Midterm' }))
    const dialog = within(await screen.findByRole('dialog', { name: 'Midterm' }))
    const aarav = await dialog.findByLabelText('Marks for Aarav Sharma')
    await userEvent.clear(aarav)
    await userEvent.type(aarav, '32')
    await userEvent.type(dialog.getByLabelText('Reason for the correction'), 'Re-marked Q3')
    await userEvent.click(dialog.getByRole('button', { name: 'Save corrections' }))
    await waitFor(() => expect(recordsApi.correctRecord).toHaveBeenCalledWith('r1', { marks_obtained: 32, reason: 'Re-marked Q3' }))
    expect(recordsApi.correctRecord).toHaveBeenCalledTimes(1)
  })
})
