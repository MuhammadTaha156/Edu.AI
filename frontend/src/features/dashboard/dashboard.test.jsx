import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import * as analyticsApi from '../../api/analytics'
import * as authApi from '../../api/auth'
import * as healthApi from '../../api/health'
import * as recordsApi from '../../api/records'
import { adminOverview, studentOverview, teacherOverview } from '../../tests/dashboardFixtures'
import { apiError, meFixture, renderApp, resetSession } from '../../tests/helpers'
import { delta, relativeTime } from './dashboardFormat'

vi.mock('../../api/auth')
vi.mock('../../api/health')
vi.mock('../../api/analytics')
vi.mock('../../api/records')

const kpi = (label) => within(screen.getByText(label).closest('.rounded-xl'))

const open = async (role, overview) => {
  authApi.getMe.mockResolvedValue(meFixture({ role }))
  if (overview instanceof Error) analyticsApi.getOverview.mockRejectedValue(overview)
  else analyticsApi.getOverview.mockResolvedValue(overview)
  renderApp('/dashboard', { token: 'live' })
}

beforeEach(() => {
  vi.resetAllMocks()
  healthApi.getHealth.mockResolvedValue({ status: 'ok' })
  recordsApi.getStudyHours.mockResolvedValue({ items: [], rules: { study_hours_max: 80, study_hours_step: 0.5 } })
  resetSession()
})

describe('formatting helpers', () => {
  it('shows a comparison only when both values exist', () => {
    expect(delta(70, 65)).toEqual({ text: '+5 pts', helper: 'vs previous term', tone: 'positive' })
    expect(delta(60, 62.5, 'last month')).toEqual({ text: '-2.5 pts', helper: 'vs last month', tone: 'negative' })
    expect(delta(70, null)).toBeNull()
    expect(delta(null, 70)).toBeNull()
  })

  it('formats activity times relative to now', () => {
    const now = Date.parse('2026-11-18T10:00:00Z')
    expect(relativeTime('2026-11-18T09:55:00Z', now)).toBe('5 minutes ago')
    expect(relativeTime('2026-11-18T07:00:00Z', now)).toBe('3 hours ago')
    expect(relativeTime('2026-11-17T08:00:00Z', now)).toBe('Yesterday')
  })
})

describe('administrator dashboard', () => {
  it('shows the API values in the KPI cards, charts, attendance, departments, activity and attention list', async () => {
    await open('admin', adminOverview())
    expect(await screen.findByText('Total Students')).toBeInTheDocument()
    expect(screen.getByText('1.5:1 student ratio')).toBeInTheDocument()
    expect(screen.getByText('1 active department')).toBeInTheDocument()
    expect(kpi('Average Attendance').getByText('70%')).toBeInTheDocument() // 7 / 10
    expect(kpi('Average Attendance').getByText('+5 pts')).toBeInTheDocument() // vs previous term 65 %
    expect(screen.getByText('3 examination results')).toBeInTheDocument() // no previous performance: no comparison invented
    expect(screen.getByText('Action Needed')).toBeInTheDocument()
    expect(screen.getByText('66.7% of active students')).toBeInTheDocument()
    expect(screen.getByRole('progressbar', { name: 'Present' })).toHaveAttribute('aria-valuenow', '70')
    expect(screen.getByRole('progressbar', { name: 'Leave' })).toHaveAttribute('aria-valuenow', '10')
    expect(screen.getByRole('progressbar', { name: 'Computer Science' })).toHaveAttribute('aria-valuenow', '66.7')
    expect(screen.getByText('Target: 70%')).toBeInTheDocument()
    // charts carry a screen-reader table with the same values
    const dist = within(screen.getByRole('table', { name: 'Student Performance Distribution' }))
    expect(dist.getAllByRole('row')).toHaveLength(6)
    expect(dist.getByRole('row', { name: '<60% 1 33.3%' })).toBeInTheDocument()
    // activity and the interim attention list
    expect(screen.getByText('Examination results entered')).toBeInTheDocument()
    expect(screen.getByText(/5 minutes ago/)).toBeInTheDocument()
    const attention = within(screen.getByRole('table', { name: 'Students Needing Attention' }))
    expect(attention.getByText('Asha One')).toBeInTheDocument()
    expect(attention.getAllByText('Low attendance')).toHaveLength(2)
    expect(attention.getByRole('link', { name: 'View profile of Asha One' })).toHaveAttribute('href', '/students/s1')
    expect(screen.getByText(/Risk levels come from ML predictions, which are pending/)).toBeInTheDocument()
    expect(screen.queryByText(/High risk|Low Risk|Critical/i)).not.toBeInTheDocument()
  })

  it('shows empty states, not zeros or invented values, for a new institution', async () => {
    const empty = adminOverview({
      kpis: { students: 0, teachers: 0, classes: 0, departments: 0, students_per_teacher: null,
        attendance: { held: 0, attended: 0, present: 0, absent: 0, leave: 0, pct: null, previous_pct: null },
        performance: { avg_pct: null, results: 0, previous_avg_pct: null, category: null }, needs_attention: { count: 0, pct: null } },
      distribution: adminOverview().distribution.map((b) => ({ ...b, students: 0, pct: null })),
      trend: [], attendance_breakdown: { held: 0, attended: 0, present: 0, absent: 0, leave: 0, pct: null }, by_department: [], needs_attention: [], activity: [],
    })
    await open('admin', empty)
    expect(await screen.findByText('No active teachers')).toBeInTheDocument()
    expect(screen.getByText('No attendance recorded')).toBeInTheDocument()
    expect(screen.getAllByText('No data yet').length).toBe(2)
    expect(screen.getByText('No attendance yet')).toBeInTheDocument()
    expect(screen.getByText('No students need attention')).toBeInTheDocument()
    expect(screen.getByText('No activity yet')).toBeInTheDocument()
    expect(screen.queryByText('Action Needed')).not.toBeInTheDocument()
    expect(screen.queryByText('0%')).not.toBeInTheDocument()
  })

  it('shows a loading skeleton, then an error with a working retry', async () => {
    authApi.getMe.mockResolvedValue(meFixture({ role: 'admin' }))
    let fail
    analyticsApi.getOverview.mockReturnValueOnce(new Promise((_, reject) => { fail = reject })).mockResolvedValue(adminOverview())
    renderApp('/dashboard', { token: 'live' })
    expect(await screen.findByLabelText('Loading dashboard')).toBeInTheDocument() // held open until we fail it
    fail(apiError(503, 'SERVICE_UNAVAILABLE', 'down'))
    expect(await screen.findByText('Could not load the dashboard')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByText('Total Students')).toBeInTheDocument()
  })
})

describe('teacher dashboard', () => {
  it('shows the teacher KPIs, the three charts and the attention list', async () => {
    await open('teacher', teacherOverview())
    expect(await screen.findByText('Assigned Students')).toBeInTheDocument()
    expect(screen.getByText('2 subjects')).toBeInTheDocument()
    expect(kpi('Average Attendance').getByText('75%')).toBeInTheDocument()
    expect(kpi('Average Attendance').getByText('Target 90%')).toBeInTheDocument()
    expect(screen.getByText('Needs review')).toBeInTheDocument()
    expect(screen.getByText('Last 8 weeks')).toBeInTheDocument()
    const weekly = within(screen.getByRole('table', { name: 'Class Performance Trends' }))
    expect(weekly.getAllByRole('row')).toHaveLength(9) // header + 8 weeks
    expect(within(screen.getByRole('table', { name: /^Subject-wise Performance/ })).getByText('CS302 (Algorithms)')).toBeInTheDocument()
    expect(within(screen.getByRole('table', { name: 'Students Requiring Attention' })).getByText('Asha One')).toBeInTheDocument()
    expect(screen.getByText('No activity yet')).toBeInTheDocument()
    expect(screen.queryByText('Total Teachers')).not.toBeInTheDocument()
  })

  it('explains a teacher without classes', async () => {
    await open('teacher', teacherOverview({ kpis: { ...teacherOverview().kpis, classes: 0, students: 0 } }))
    expect(await screen.findByText('You are not assigned to a class yet')).toBeInTheDocument()
  })
})

describe('student dashboard', () => {
  it('shows only the student summary, with predictions marked pending and nothing invented', async () => {
    await open('student', studentOverview())
    expect(await screen.findByRole('heading', { level: 2, name: 'Welcome back, Asha One' })).toBeInTheDocument()
    expect(screen.getByText('Semester 5 · Active')).toBeInTheDocument()
    expect(screen.getByText('Below threshold')).toBeInTheDocument()
    expect(screen.getByText('1 of 1 graded · 0 missing')).toBeInTheDocument()
    expect(screen.getByText('1 result · At Risk')).toBeInTheDocument()
    expect(screen.getByText('Predicted Performance')).toBeInTheDocument()
    expect(screen.getByText('Pending')).toBeInTheDocument()
    expect(screen.queryByText(/\/100$/)).not.toBeInTheDocument() // no invented predicted score
    expect(within(screen.getByRole('table', { name: 'Recent results' })).getByText('8 / 10')).toBeInTheDocument()
    expect(screen.getByRole('table', { name: /^Subject-wise Performance/ })).toBeInTheDocument()
    expect(screen.getByText('No recommendations yet')).toBeInTheDocument()
    expect(await screen.findByRole('form', { name: 'Log study hours' })).toBeInTheDocument()
    expect(screen.queryByText('Students Needing Attention')).not.toBeInTheDocument()
  })

  it('explains an account without a linked student record', async () => {
    await open('student', apiError(404, 'NOT_FOUND', 'Student record not found.'))
    expect(await screen.findByText('No student record is linked to your account')).toBeInTheDocument()
  })
})

describe('no hard-coded statistics', () => {
  it('dashboard components contain no numeric literals presented as data', () => {
    const dir = join(process.cwd(), 'src', 'features', 'dashboard')
    for (const file of ['AdminDashboard.jsx', 'TeacherDashboard.jsx', 'StudentDashboard.jsx']) {
      const source = readFileSync(join(dir, file), 'utf8')
      // values like 91.4%, 2,480 or 82/100 in JSX text would be fabricated figures
      expect(source).not.toMatch(/>\s*\d[\d,]*(\.\d+)?\s*%?\s*</)
      expect(source).not.toMatch(/\d+\s*\/\s*100\b/)
    }
  })
})

it('waits for the overview once per visit', async () => {
  await open('admin', adminOverview())
  await screen.findByText('Total Students')
  await waitFor(() => expect(analyticsApi.getOverview).toHaveBeenCalledTimes(1))
})
