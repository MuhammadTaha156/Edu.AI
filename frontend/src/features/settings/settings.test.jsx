import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import * as authApi from '../../api/auth'
import * as healthApi from '../../api/health'
import * as settingsApi from '../../api/settings'
import { apiError, meFixture, renderApp, resetSession } from '../../tests/helpers'
import { toBody, toFormValues, validateGroup } from './settingsForm'

vi.mock('../../api/auth')
vi.mock('../../api/health')
vi.mock('../../api/settings')

const TERM = { id: 't1', academic_year: '2025-26', term: 'Fall', label: 'Fall 2025-26', start_date: '2025-08-01', end_date: '2025-12-20', is_current: true }
const PUBLIC = { category_thresholds: { at_risk_below: 50, good_from: 70 }, attendance: { threshold: 75, target: 90 }, current_term: TERM }
const RISK = { version: 1, weights: { model: 50, attendance: 20, trend: 15, assignments: 15 }, attendance_gap: 15, declining_drop_points: 10, medium_from: 30, high_from: 60 }
const ADMIN = {
  ...PUBLIC,
  risk_policy: RISK,
  engagement_rules: { study_hours_max: 80, study_hours_step: 0.5 },
  participation_range: { min: 0, max: 100 },
  model: { status: 'not_available', training_thresholds: null, note: 'No trained model exists yet.' },
  warnings: [],
  is_default: true,
  updated_at: null,
  updated_by: null,
}

beforeEach(() => {
  vi.resetAllMocks()
  healthApi.getHealth.mockResolvedValue({ status: 'ok' })
  resetSession()
})

describe('settings form rules', () => {
  it('requires the risk weights to add up to 100', () => {
    const values = toFormValues('risk_policy', RISK)
    expect(validateGroup('risk_policy', values)).toEqual({ errors: {}, problem: '' })
    const off = { ...values, 'weights.model': '55' }
    expect(validateGroup('risk_policy', off).problem).toMatch(/add up to 100\. They add up to 105/)
  })

  it('checks the order of thresholds and ranges', () => {
    expect(validateGroup('category_thresholds', { at_risk_below: '70', good_from: '50' }).problem).toMatch(/lower than Good from/)
    expect(validateGroup('attendance', { threshold: '95', target: '90' }).problem).toMatch(/not be higher/)
    expect(validateGroup('attendance', { threshold: '', target: '101' }).errors).toEqual({ threshold: 'Enter a number.', target: 'Use 0 to 100.' })
    expect(validateGroup('risk_policy', { ...toFormValues('risk_policy', RISK), medium_from: '60', high_from: '30' }).problem).toMatch(/Medium risk/)
  })

  it('builds nested numeric request bodies', () => {
    expect(toBody(toFormValues('risk_policy', RISK))).toEqual({ ...RISK, version: undefined, weights: RISK.weights })
    expect(toBody({ study_hours_max: '40', study_hours_step: '0.25' })).toEqual({ study_hours_max: 40, study_hours_step: 0.25 })
  })
})

describe('settings page (administrator)', () => {
  const open = async () => {
    authApi.getMe.mockResolvedValue(meFixture({ role: 'admin' }))
    settingsApi.getSettings.mockResolvedValue(ADMIN)
    renderApp('/settings', { token: 'live' })
    expect(await screen.findByRole('heading', { level: 1, name: 'Settings' })).toBeInTheDocument()
    return screen.findByRole('form', { name: 'Risk scoring policy' })
  }

  it('shows defaults, the model note, the current term and the policy version', async () => {
    await open()
    expect(screen.getByText('Default values: nothing saved yet')).toBeInTheDocument()
    expect(screen.getByText('No trained model exists yet.')).toBeInTheDocument()
    expect(screen.getByText('Fall 2025-26')).toBeInTheDocument()
    expect(screen.getByText('Version 1')).toBeInTheDocument()
    expect(screen.getByText(/recorded as a whole number from 0 to 100/)).toBeInTheDocument()
  })

  it('blocks weights that do not add up to 100, then saves the corrected policy', async () => {
    const form = within(await open())
    const save = form.getByRole('button', { name: 'Save' })
    expect(save).toBeDisabled()
    const model = form.getByLabelText('Model outlook (max points) (points)')
    await userEvent.clear(model)
    await userEvent.type(model, '60')
    expect(form.getByText('110')).toBeInTheDocument()
    await userEvent.click(save)
    expect(form.getByText(/must add up to 100/)).toBeInTheDocument()
    expect(settingsApi.updateSettings).not.toHaveBeenCalled()

    const trend = form.getByLabelText('Performance trend (max points) (points)')
    await userEvent.clear(trend)
    await userEvent.type(trend, '5')
    settingsApi.updateSettings.mockResolvedValue({ ...ADMIN, is_default: false, risk_policy: { ...RISK, version: 2, weights: { model: 60, attendance: 20, trend: 5, assignments: 15 } } })
    await userEvent.click(save)
    await waitFor(() =>
      expect(settingsApi.updateSettings).toHaveBeenCalledWith({
        risk_policy: { weights: { model: 60, attendance: 20, trend: 5, assignments: 15 }, attendance_gap: 15, declining_drop_points: 10, medium_from: 30, high_from: 60 },
      }),
    )
    expect(await screen.findByText('Version 2')).toBeInTheDocument()
    expect(screen.getByText('Risk scoring policy saved')).toBeInTheDocument()
  })

  it('saves one group at a time', async () => {
    await open()
    const form = within(screen.getByRole('form', { name: 'Attendance' }))
    await userEvent.clear(form.getByLabelText('Threshold (%)'))
    await userEvent.type(form.getByLabelText('Threshold (%)'), '80')
    settingsApi.updateSettings.mockResolvedValue({ ...ADMIN, attendance: { threshold: 80, target: 90 } })
    await userEvent.click(form.getByRole('button', { name: 'Save' }))
    await waitFor(() => expect(settingsApi.updateSettings).toHaveBeenCalledWith({ attendance: { threshold: 80, target: 90 } }))
  })

  it('shows server validation messages on the matching field', async () => {
    await open()
    const form = within(screen.getByRole('form', { name: 'Engagement inputs' }))
    await userEvent.clear(form.getByLabelText('Maximum study hours per week (h)'))
    await userEvent.type(form.getByLabelText('Maximum study hours per week (h)'), '100')
    settingsApi.updateSettings.mockRejectedValue(
      apiError(422, 'VALIDATION_ERROR', 'The request data is invalid.', [{ field: 'engagement_rules.study_hours_max', message: 'Input should be less than or equal to 99' }]),
    )
    await userEvent.click(form.getByRole('button', { name: 'Save' }))
    expect(await form.findByText('Input should be less than or equal to 99')).toBeInTheDocument()
  })

  it('discards unsaved changes', async () => {
    await open()
    const form = within(screen.getByRole('form', { name: 'Performance categories' }))
    const field = form.getByLabelText('Good from (%)')
    await userEvent.clear(field)
    await userEvent.type(field, '75')
    await userEvent.click(form.getByRole('button', { name: 'Discard changes' }))
    expect(field).toHaveValue(70)
  })
})

describe('institution time zone', () => {
  it('warns while unset, then saves the chosen IANA zone', async () => {
    authApi.getMe.mockResolvedValue(meFixture({ role: 'admin' }))
    const warning = 'The institution time zone is not set.'
    settingsApi.getSettings.mockResolvedValue({ ...ADMIN, institution: { timezone: null }, warnings: [warning] })
    settingsApi.updateSettings.mockResolvedValue({ ...ADMIN, institution: { timezone: 'Europe/London' }, warnings: [] })
    renderApp('/settings', { token: 'live' })
    const form = within(await screen.findByRole('form', { name: 'Institution' }))
    expect(screen.getByText(warning)).toBeInTheDocument()
    expect(form.getByRole('button', { name: 'Save' })).toBeDisabled()
    await userEvent.selectOptions(form.getByLabelText('Time zone'), 'Europe/London')
    await userEvent.click(form.getByRole('button', { name: 'Save' }))
    await waitFor(() => expect(settingsApi.updateSettings).toHaveBeenCalledWith({ institution: { timezone: 'Europe/London' } }))
    expect(await screen.findByText('Currently Europe/London.')).toBeInTheDocument()
    expect(screen.queryByText(warning)).not.toBeInTheDocument()
  })
})

describe('settings page (teacher and student)', () => {
  it.each(['teacher', 'student'])('shows the %s a read-only view of the thresholds', async (role) => {
    authApi.getMe.mockResolvedValue(meFixture({ role }))
    settingsApi.getSettings.mockResolvedValue(PUBLIC)
    renderApp('/settings', { token: 'live' })
    expect(await screen.findByText('Institution thresholds')).toBeInTheDocument()
    expect(screen.getByText('75%')).toBeInTheDocument()
    expect(screen.getByText('Fall 2025-26')).toBeInTheDocument()
    expect(screen.queryByRole('form')).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Save' })).not.toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Change password' })).toHaveAttribute('href', '/change-password')
  })

  it('offers a retry when loading fails', async () => {
    authApi.getMe.mockResolvedValue(meFixture())
    settingsApi.getSettings.mockRejectedValueOnce(apiError(503, 'SERVICE_UNAVAILABLE', 'down')).mockResolvedValue(PUBLIC)
    renderApp('/settings', { token: 'live' })
    expect(await screen.findByText('Could not load settings')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByText('Institution thresholds')).toBeInTheDocument()
  })
})
