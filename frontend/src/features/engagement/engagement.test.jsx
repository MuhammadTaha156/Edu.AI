import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import * as academicApi from '../../api/academic'
import * as analyticsApi from '../../api/analytics'
import * as authApi from '../../api/auth'
import * as healthApi from '../../api/health'
import * as recordsApi from '../../api/records'
import { studentOverview, teacherOverview } from '../../tests/dashboardFixtures'
import { apiError, meFixture, renderApp, resetSession } from '../../tests/helpers'
import { addDays, mondayOf, monthStart } from '../records/format'

vi.mock('../../api/auth')
vi.mock('../../api/health')
vi.mock('../../api/analytics')
vi.mock('../../api/records')
vi.mock('../../api/settings')
vi.mock('../../api/academic', async (importOriginal) => {
  const actual = await importOriginal()
  return Object.fromEntries(Object.entries(actual).map(([k, v]) => [k, k === 'listAll' ? v : vi.fn()]))
})

const page = (items) => ({ items, total: items.length, page: 1, page_size: 100 })
const RULES = { study_hours_max: 80, study_hours_step: 0.5 }

beforeEach(() => {
  vi.resetAllMocks()
  analyticsApi.getOverview.mockResolvedValue(studentOverview())
  healthApi.getHealth.mockResolvedValue({ status: 'ok' })
  resetSession()
})

describe('helpers', () => {
  it('finds the Monday of a week and the first of a month', () => {
    expect(mondayOf('2026-11-18')).toBe('2026-11-16')
    expect(mondayOf('2026-11-16')).toBe('2026-11-16')
    expect(mondayOf('2026-11-22')).toBe('2026-11-16')
    expect(addDays('2026-11-16', -7)).toBe('2026-11-09')
    expect(monthStart('2026-11-18')).toBe('2026-11-01')
    expect(monthStart('2026-01-18', -1)).toBe('2025-12-01')
  })
})

describe('log study hours (student dashboard)', () => {
  function student(items = []) {
    authApi.getMe.mockResolvedValue(meFixture({ role: 'student' }))
    recordsApi.getStudyHours.mockResolvedValue({ items, rules: RULES })
    renderApp('/dashboard', { token: 'live' })
    // The card sits inside the student dashboard, which also loads the chart library chunk: allow for a slow first import.
    return screen.findByRole('form', { name: 'Log study hours' }, { timeout: 10000 })
  }

  it('validates the value and steps, then saves for this week', async () => {
    recordsApi.reportStudyHours.mockResolvedValue({ value: 12.5, outcome: 'created' })
    const form = within(await student())
    expect(screen.getByRole('heading', { level: 1, name: 'Student Dashboard' })).toBeInTheDocument()
    await userEvent.click(form.getByRole('button', { name: 'Save' }))
    expect(form.getByText('Enter the number of hours.')).toBeInTheDocument()
    await userEvent.type(form.getByLabelText('Hours'), '12.3')
    await userEvent.click(form.getByRole('button', { name: 'Save' }))
    expect(form.getByText(/Use steps of 0.5 hours/)).toBeInTheDocument()
    await userEvent.clear(form.getByLabelText('Hours'))
    await userEvent.type(form.getByLabelText('Hours'), '81')
    await userEvent.click(form.getByRole('button', { name: 'Save' }))
    expect(form.getByText('Enter between 0 and 80 hours.')).toBeInTheDocument()
    expect(recordsApi.reportStudyHours).not.toHaveBeenCalled()
    await userEvent.clear(form.getByLabelText('Hours'))
    await userEvent.type(form.getByLabelText('Hours'), '12.5')
    await userEvent.click(form.getByRole('button', { name: 'Save' }))
    await waitFor(() => expect(recordsApi.reportStudyHours).toHaveBeenCalledWith({ period_start: mondayOf(), hours: 12.5 }))
    expect(await screen.findByText('Study hours saved')).toBeInTheDocument()
  })

  it('asks for confirmation above 60 hours', async () => {
    recordsApi.reportStudyHours.mockResolvedValue({ value: 65, outcome: 'created' })
    const form = within(await student())
    await userEvent.type(form.getByLabelText('Hours'), '65')
    await userEvent.click(form.getByRole('button', { name: 'Save' }))
    expect(await screen.findByText('Please confirm')).toBeInTheDocument()
    expect(recordsApi.reportStudyHours).not.toHaveBeenCalled()
    await userEvent.click(screen.getByRole('button', { name: 'Yes, save it' }))
    await waitFor(() => expect(recordsApi.reportStudyHours).toHaveBeenCalledWith({ period_start: mondayOf(), hours: 65 }))
  })

  it('offers only this week and last week, shows history and server refusals', async () => {
    const last = addDays(mondayOf(), -7)
    recordsApi.reportStudyHours.mockRejectedValue(apiError(422, 'VALIDATION_ERROR', 'The request data is invalid.', [{ field: 'period_start', message: 'No academic term covers this period.' }]))
    const form = within(await student([{ id: 'e1', period_start: last, value: 9, source: 'student_self_report' }]))
    const options = within(form.getByLabelText('Week')).getAllByRole('option').map((o) => o.value)
    expect(options).toEqual([mondayOf(), last])
    expect(await screen.findByText('9 h')).toBeInTheDocument()
    await userEvent.selectOptions(form.getByLabelText('Week'), last)
    expect(form.getByText('Saved: 9 h')).toBeInTheDocument()
    expect(form.getByRole('button', { name: 'Update' })).toBeInTheDocument()
    await userEvent.type(form.getByLabelText('Hours'), '10')
    await userEvent.click(form.getByRole('button', { name: 'Update' }))
    expect(await screen.findByText('No academic term covers this period.')).toBeInTheDocument()
  })

  it('is not shown to staff dashboards', async () => {
    authApi.getMe.mockResolvedValue(meFixture({ role: 'teacher' }))
    analyticsApi.getOverview.mockResolvedValue(teacherOverview())
    renderApp('/dashboard', { token: 'live' })
    expect(await screen.findByRole('heading', { level: 1, name: 'Teacher Dashboard' })).toBeInTheDocument()
    expect(await screen.findByText('Assigned Students')).toBeInTheDocument()
    expect(screen.queryByRole('form', { name: 'Log study hours' })).not.toBeInTheDocument()
  })
})

describe('participation grid', () => {
  const CLASS = { id: 'c1', class_name: 'CS-301', section: 'A', semester: 5, academic_year: '2026-27', status: 'active' }
  function setup(role, editable = true) {
    authApi.getMe.mockResolvedValue(meFixture({ role }))
    academicApi.listClasses.mockResolvedValue(page([CLASS]))
    academicApi.getClass.mockResolvedValue({ ...CLASS, subjects: [{ id: 'sub1', code: 'CS301', name: 'Data Structures', status: 'active' }] })
    recordsApi.getParticipation.mockResolvedValue({
      subject: { id: 'sub1', name: 'Data Structures' }, editable,
      items: [
        { student: { id: 's1', student_code: 'STU-2026-0001', full_name: 'Aarav Sharma' }, score: 72, record_id: 'e1', source: 'teacher_observation', revision: 1 },
        { student: { id: 's2', student_code: 'STU-2026-0002', full_name: 'Liam Chen' }, score: null, record_id: null, source: null, revision: null },
      ],
    })
  }

  it('records whole-number scores for the month and sends only changes', async () => {
    setup('teacher')
    recordsApi.saveParticipation.mockResolvedValue({ created: 1, updated: 0 })
    renderApp('/participation', { token: 'live' })
    expect(await screen.findByRole('heading', { level: 1, name: 'Class Participation' })).toBeInTheDocument()
    await waitFor(() => expect(screen.getByLabelText('Class')).toHaveTextContent('CS-301'))
    await userEvent.selectOptions(screen.getByLabelText('Class'), 'c1')
    const liam = await screen.findByLabelText('Participation for Liam Chen')
    expect(screen.getByLabelText('Participation for Aarav Sharma')).toHaveValue(72)
    expect(screen.getByText('80–100: Participates consistently')).toBeInTheDocument()
    await userEvent.type(liam, '55.5')
    await userEvent.click(screen.getByRole('button', { name: 'Save participation' }))
    expect(screen.getByText('Whole number 0–100.')).toBeInTheDocument()
    await userEvent.clear(liam)
    await userEvent.type(liam, '55')
    await userEvent.click(screen.getByRole('button', { name: 'Save participation' }))
    await waitFor(() => expect(recordsApi.saveParticipation).toHaveBeenCalledWith({
      class_id: 'c1', subject_id: 'sub1', period_start: monthStart(), records: [{ student_id: 's2', score: 55 }],
    }))
    expect(recordsApi.getParticipation).toHaveBeenCalledWith({ class_id: 'c1', subject_id: 'sub1', period_start: monthStart() })
  })

  it('administrators correct one value with a reason', async () => {
    setup('admin', false)
    recordsApi.correctEngagement.mockResolvedValue({ value: 75 })
    renderApp('/participation', { token: 'live' })
    await waitFor(() => expect(screen.getByLabelText('Class')).toHaveTextContent('CS-301'))
    await userEvent.selectOptions(screen.getByLabelText('Class'), 'c1')
    expect(await screen.findByLabelText('Participation for Aarav Sharma')).toBeDisabled()
    expect(screen.queryByRole('button', { name: 'Save participation' })).not.toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Correct Aarav Sharma' }))
    const dialog = within(await screen.findByRole('dialog', { name: 'Correct value' }))
    await userEvent.clear(dialog.getByLabelText('New value (points)'))
    await userEvent.type(dialog.getByLabelText('New value (points)'), '75')
    await userEvent.click(dialog.getByRole('button', { name: 'Save correction' }))
    expect(dialog.getByText('Give a short reason (at least 3 characters).')).toBeInTheDocument()
    await userEvent.type(dialog.getByLabelText('Reason'), 'Agreed with tutor')
    await userEvent.click(dialog.getByRole('button', { name: 'Save correction' }))
    await waitFor(() => expect(recordsApi.correctEngagement).toHaveBeenCalledWith('e1', { value: 75, reason: 'Agreed with tutor' }))
  })

  it('is not available to students', async () => {
    authApi.getMe.mockResolvedValue(meFixture({ role: 'student' }))
    renderApp('/participation', { token: 'live' })
    expect(await screen.findByText('You do not have access to this page')).toBeInTheDocument()
  })
})
