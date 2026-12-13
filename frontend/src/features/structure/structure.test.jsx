import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import * as academicApi from '../../api/academic'
import * as authApi from '../../api/auth'
import * as healthApi from '../../api/health'
import * as recordsApi from '../../api/records'
import * as usersApi from '../../api/users'
import { apiError, meFixture, renderApp, resetSession } from '../../tests/helpers'
import { academicYearError, academicYearFor } from './utils'

vi.mock('../../api/auth')
vi.mock('../../api/health')
vi.mock('../../api/users')
vi.mock('../../api/records')
// Keep the real listAll (it pages through whichever fetcher it is given); mock every endpoint.
vi.mock('../../api/academic', async (importOriginal) => {
  const actual = await importOriginal()
  const mocked = {}
  for (const [name, value] of Object.entries(actual)) mocked[name] = name === 'listAll' ? value : vi.fn()
  return mocked
})

const page = (items) => ({ items, total: items.length, page: 1, page_size: 20 })
const ADMIN_ID = '665f1c2e8f1b2a3c4d5e6f01'
const T1 = '665f1c2e8f1b2a3c4d5e6f11'
const T2 = '665f1c2e8f1b2a3c4d5e6f12'
const DEPT = { id: '665f1c2e8f1b2a3c4d5e6f21', code: 'CS', name: 'Computer Science', status: 'active', head: null }
const OLD_DEPT = { id: '665f1c2e8f1b2a3c4d5e6f22', code: 'OLD', name: 'Old Department', status: 'inactive', head: null }
const SUBJECT = { id: '665f1c2e8f1b2a3c4d5e6f31', code: 'CS301', name: 'Data Structures', status: 'active', credit_hours: 3, department: DEPT }
const TERM = { id: '665f1c2e8f1b2a3c4d5e6f41', academic_year: '2025-26', term: 'Fall', label: 'Fall 2025-26', start_date: '2025-08-01', end_date: '2025-12-20', is_current: true }
const teacher = (id, name) => ({ id, full_name: name, email: `${name.split(' ')[0].toLowerCase()}@institution.edu`, role: 'teacher', account_status: 'active' })
const CLASS = {
  id: '665f1c2e8f1b2a3c4d5e6f51', class_name: 'BSCS', section: 'A', department: DEPT, semester: 3, academic_year: '2025-26', status: 'active',
  teacher_count: 1, subject_count: 1, student_count: 0, created_at: '2025-08-01T00:00:00Z', updated_at: '2025-08-01T00:00:00Z',
}

function setup({ role = 'admin', classes = [CLASS], terms = [TERM], departments = [DEPT, OLD_DEPT] } = {}) {
  authApi.getMe.mockResolvedValue(meFixture({ id: role === 'admin' ? ADMIN_ID : T1, role }))
  academicApi.listDepartments.mockResolvedValue(page(departments))
  academicApi.listSubjects.mockResolvedValue(page([SUBJECT]))
  academicApi.listTerms.mockResolvedValue(page(terms))
  academicApi.listClasses.mockResolvedValue(page(classes))
  recordsApi.getRoster.mockResolvedValue({ total: 1, term: { label: 'Fall 2025-26' }, items: [{ id: 'st1', student_code: 'STU-2026-0001', full_name: 'Isha Rao',
    attendance_pct: 68.5, below_threshold: true, avg_marks: 71, performance_status: 'Good' }] })
  usersApi.listUsers.mockImplementation(async ({ role: r }) => page(r === 'teacher' ? [teacher(T1, 'Meera Nair'), teacher(T2, 'Omar Khan')] : []))
}

const dialog = () => screen.findByRole('dialog')

beforeEach(() => {
  vi.resetAllMocks()
  healthApi.getHealth.mockResolvedValue({ status: 'ok' })
  resetSession()
})

describe('helpers', () => {
  it('checks academic years like the server', () => {
    expect(academicYearError('2025-26')).toBe('')
    expect(academicYearError('2025-27')).not.toBe('')
    expect(academicYearError('25-26')).not.toBe('')
    expect(academicYearFor(new Date(Date.UTC(2026, 6, 1)))).toBe('2026-27')
    expect(academicYearFor(new Date(Date.UTC(2026, 5, 30)))).toBe('2025-26')
  })
})

describe('academic structure (administrator)', () => {
  it('opens on the Classes tab and lists classes with their counts', async () => {
    setup()
    renderApp('/classes', { token: 'live' })
    expect(await screen.findByRole('heading', { level: 1, name: 'Classes' })).toBeInTheDocument()
    expect(await screen.findByRole('tab', { name: 'Classes' })).toHaveAttribute('aria-selected', 'true') // the page loads lazily
    expect(await screen.findByText('BSCS')).toBeInTheDocument()
    expect(academicApi.listClasses).toHaveBeenCalledWith(expect.objectContaining({ page: 1, pageSize: 20 }))
  })

  it('keeps the selected tab in the URL', async () => {
    setup()
    const { router } = renderApp('/classes?tab=terms', { token: 'live' })
    expect(await screen.findByRole('tab', { name: 'Academic terms' })).toHaveAttribute('aria-selected', 'true')
    expect(await screen.findByText('Fall 2025-26')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('tab', { name: 'Departments' }))
    expect(router.state.location.search).toBe('?tab=departments')
  })

  it('validates a department locally, then creates it with the code in capitals', async () => {
    setup()
    academicApi.createDepartment.mockResolvedValue({ ...DEPT, id: 'x', code: 'EE', name: 'Electrical Engineering' })
    renderApp('/classes?tab=departments', { token: 'live' })
    await userEvent.click(await screen.findByRole('button', { name: 'Add department' }))
    const form = within(await dialog())
    await userEvent.click(form.getByRole('button', { name: 'Create department' }))
    expect(form.getByText('Enter a name of 2 to 100 characters.')).toBeInTheDocument()
    expect(academicApi.createDepartment).not.toHaveBeenCalled()

    await userEvent.type(form.getByLabelText('Name'), 'Electrical Engineering')
    await userEvent.type(form.getByLabelText('Code'), 'ee')
    await userEvent.click(form.getByRole('button', { name: 'Create department' }))
    await waitFor(() => expect(academicApi.createDepartment).toHaveBeenCalledWith({ name: 'Electrical Engineering', code: 'EE', head_user_id: null }))
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    expect(await screen.findByText('Department created')).toBeInTheDocument()
  })

  it('shows a duplicate code from the server next to the field', async () => {
    setup()
    academicApi.createDepartment.mockRejectedValue(apiError(409, 'CONFLICT', 'A department with this code already exists.', [{ field: 'code', message: 'A department with this code already exists.' }]))
    renderApp('/classes?tab=departments', { token: 'live' })
    await userEvent.click(await screen.findByRole('button', { name: 'Add department' }))
    const form = within(await dialog())
    await userEvent.type(form.getByLabelText('Name'), 'Computing')
    await userEvent.type(form.getByLabelText('Code'), 'CS')
    await userEvent.click(form.getByRole('button', { name: 'Create department' }))
    expect(await form.findByText('A department with this code already exists.')).toBeInTheDocument()
    expect(screen.getByRole('dialog')).toBeInTheDocument()
  })

  it('creates a subject in an active department; inactive departments are not offered', async () => {
    setup()
    academicApi.createSubject.mockResolvedValue({ ...SUBJECT, code: 'CS302', name: 'Algorithms' })
    renderApp('/classes?tab=subjects', { token: 'live' })
    await userEvent.click(await screen.findByRole('button', { name: 'Add subject' }))
    const form = within(await dialog())
    const department = form.getByLabelText('Department')
    expect(within(department).queryByRole('option', { name: /Old Department/ })).not.toBeInTheDocument()
    await userEvent.type(form.getByLabelText('Code'), 'cs302')
    await userEvent.type(form.getByLabelText('Name'), 'Algorithms')
    await userEvent.type(form.getByLabelText('Credit hours'), '3.3')
    await userEvent.selectOptions(department, DEPT.id)
    await userEvent.click(form.getByRole('button', { name: 'Create subject' }))
    expect(form.getByText('Use 0 to 20 in steps of 0.5.')).toBeInTheDocument()
    await userEvent.clear(form.getByLabelText('Credit hours'))
    await userEvent.type(form.getByLabelText('Credit hours'), '3.5')
    await userEvent.click(form.getByRole('button', { name: 'Create subject' }))
    await waitFor(() =>
      expect(academicApi.createSubject).toHaveBeenCalledWith({ code: 'CS302', name: 'Algorithms', department_id: DEPT.id, credit_hours: 3.5 }),
    )
  })

  it('rejects a term that ends before it starts, and sends a valid one', async () => {
    setup()
    academicApi.createTerm.mockResolvedValue({ ...TERM, id: 'new', term: 'Spring', label: 'Spring 2025-26' })
    renderApp('/classes?tab=terms', { token: 'live' })
    await userEvent.click(await screen.findByRole('button', { name: 'Add term' }))
    const form = within(await dialog())
    await userEvent.clear(form.getByLabelText('Academic year'))
    await userEvent.type(form.getByLabelText('Academic year'), '2025-26')
    await userEvent.selectOptions(form.getByLabelText('Term'), 'Spring')
    await userEvent.type(form.getByLabelText('Start date'), '2026-05-30')
    await userEvent.type(form.getByLabelText('End date'), '2026-01-10')
    await userEvent.click(form.getByRole('button', { name: 'Create term' }))
    expect(form.getByText('The end date must be after the start date.')).toBeInTheDocument()
    await userEvent.clear(form.getByLabelText('Start date'))
    await userEvent.type(form.getByLabelText('Start date'), '2026-01-05')
    await userEvent.clear(form.getByLabelText('End date'))
    await userEvent.type(form.getByLabelText('End date'), '2026-05-30')
    await userEvent.click(form.getByRole('button', { name: 'Create term' }))
    await waitFor(() =>
      expect(academicApi.createTerm).toHaveBeenCalledWith({ academic_year: '2025-26', term: 'Spring', start_date: '2026-01-05', end_date: '2026-05-30', is_current: false }),
    )
  })

  it('creates a class with the chosen teachers and subjects', async () => {
    setup({ classes: [] })
    academicApi.createClass.mockResolvedValue({ ...CLASS, section: 'B', teachers: [], subjects: [] })
    renderApp('/classes', { token: 'live' })
    expect(await screen.findByText('No classes yet')).toBeInTheDocument()
    const add = screen.getByRole('button', { name: 'Add class' })
    await waitFor(() => expect(add).toBeEnabled())
    await userEvent.click(add)
    const form = within(await dialog())
    await userEvent.type(form.getByLabelText('Class name'), 'BSCS')
    await userEvent.type(form.getByLabelText('Section'), 'b')
    await userEvent.selectOptions(form.getByLabelText('Department'), DEPT.id)
    await userEvent.selectOptions(form.getByLabelText('Semester'), '3')
    await userEvent.click(await form.findByLabelText(/Omar Khan/))
    await userEvent.click(form.getByLabelText(/CS301 · Data Structures/))
    expect(form.getByLabelText('Academic year')).toHaveValue('2025-26')
    await userEvent.click(form.getByRole('button', { name: 'Create class' }))
    await waitFor(() =>
      expect(academicApi.createClass).toHaveBeenCalledWith({
        class_name: 'BSCS', section: 'B', department_id: DEPT.id, semester: 3, academic_year: '2025-26', teacher_ids: [T2], subject_ids: [SUBJECT.id],
      }),
    )
  })

  it('does not allow creating a class before any academic term exists', async () => {
    setup({ classes: [], terms: [] })
    renderApp('/classes', { token: 'live' })
    expect(await screen.findByText('Add an active department and an academic term before creating classes.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Add class' })).toBeDisabled()
  })

  it('edits a class and keeps a teacher who is no longer active until removed', async () => {
    setup()
    const gone = { id: '665f1c2e8f1b2a3c4d5e6f99', full_name: 'Former Teacher', email: 'former@institution.edu', role: 'teacher', account_status: 'inactive' }
    academicApi.getClass.mockResolvedValue({ ...CLASS, teachers: [gone], subjects: [SUBJECT] })
    academicApi.updateClass.mockResolvedValue({ ...CLASS, teachers: [], subjects: [SUBJECT] })
    renderApp('/classes', { token: 'live' })
    await userEvent.click(await screen.findByRole('button', { name: 'Edit BSCS section A' }))
    const form = within(await screen.findByRole('dialog', { name: 'Edit BSCS · A' }))
    const former = await form.findByLabelText(/Former Teacher/)
    expect(former).toBeChecked()
    expect(form.getByText(/no longer an active teacher/)).toBeInTheDocument()
    await userEvent.click(former)
    await userEvent.click(form.getByRole('button', { name: 'Save changes' }))
    await waitFor(() => expect(academicApi.updateClass).toHaveBeenCalledWith(CLASS.id, expect.objectContaining({ teacher_ids: [], subject_ids: [SUBJECT.id], status: 'active' })))
  })

  it('filters classes by semester and status', async () => {
    setup()
    renderApp('/classes', { token: 'live' })
    await screen.findByText('BSCS')
    await userEvent.selectOptions(screen.getByLabelText('Filter by semester'), '3')
    await userEvent.selectOptions(screen.getByLabelText('Filter by status'), 'inactive')
    await waitFor(() => expect(academicApi.listClasses).toHaveBeenLastCalledWith(expect.objectContaining({ semester: '3', status: 'inactive', page: 1 })))
  })
})

describe('my classes (teacher)', () => {
  it('shows only the read-only class list without tabs or write actions', async () => {
    setup({ role: 'teacher' })
    academicApi.getClass.mockResolvedValue({ ...CLASS, teachers: [teacher(T1, 'Meera Nair')], subjects: [SUBJECT] })
    renderApp('/classes', { token: 'live' })
    expect(await screen.findByRole('heading', { level: 1, name: 'My Classes' })).toBeInTheDocument()
    await screen.findByText('BSCS')
    expect(screen.queryByRole('tablist')).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Add class' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /^Edit/ })).not.toBeInTheDocument()
    expect(usersApi.listUsers).not.toHaveBeenCalled()

    await userEvent.click(screen.getByRole('button', { name: 'View BSCS section A' }))
    const detail = within(await screen.findByRole('dialog', { name: 'BSCS · Section A' }))
    expect(await detail.findByText('Meera Nair')).toBeInTheDocument()
    expect(detail.getByText('CS301 · Data Structures')).toBeInTheDocument()
    expect(detail.queryByRole('button', { name: 'Edit class' })).not.toBeInTheDocument()
    // the roster (deferred from Phase 4) lists the class's students with their figures
    expect(await detail.findByRole('link', { name: /Isha Rao/ })).toHaveAttribute('href', '/students/st1')
    expect(detail.getByText('Attendance 68.5%')).toHaveClass('text-error')
    expect(detail.getByText('Students (1)')).toBeInTheDocument()
    expect(recordsApi.getRoster).toHaveBeenCalledWith(CLASS.id)
  })

  it('explains an empty list', async () => {
    setup({ role: 'teacher', classes: [] })
    renderApp('/classes', { token: 'live' })
    expect(await screen.findByText('No classes assigned to you')).toBeInTheDocument()
  })

  it('is not available to students', async () => {
    setup({ role: 'student' })
    renderApp('/classes', { token: 'live' })
    expect(await screen.findByText(/do not have access|not allowed|permission/i)).toBeInTheDocument()
    expect(academicApi.listClasses).not.toHaveBeenCalled()
  })
})
