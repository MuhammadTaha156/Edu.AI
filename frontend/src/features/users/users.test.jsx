import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import * as academicApi from '../../api/academic'
import * as authApi from '../../api/auth'
import * as healthApi from '../../api/health'
import * as usersApi from '../../api/users'
import { apiError, meFixture, renderApp, resetSession } from '../../tests/helpers'

vi.mock('../../api/auth')
vi.mock('../../api/health')
vi.mock('../../api/users')
vi.mock('../../api/academic', async (importOriginal) => {
  const actual = await importOriginal()
  const mocked = {}
  for (const [name, value] of Object.entries(actual)) mocked[name] = name === 'listAll' ? value : vi.fn()
  return mocked
})

const page = (items) => ({ items, total: items.length, page: 1, page_size: 20 })
const DEPT = { id: '665f1c2e8f1b2a3c4d5e6f21', code: 'CS', name: 'Computer Science', status: 'active' }
const user = (over) => ({
  role: 'teacher', account_status: 'active', must_change_password: false, phone: null, teacher_profile: null, last_login_at: null,
  created_at: '2025-08-01T00:00:00Z', updated_at: '2025-08-01T00:00:00Z', ...over,
})
const ME = user({ id: '665f1c2e8f1b2a3c4d5e6f01', full_name: 'Admin One', email: 'admin@institution.edu', role: 'admin' })
const TEACHER = user({ id: '665f1c2e8f1b2a3c4d5e6f11', full_name: 'Meera Nair', email: 'meera@institution.edu', teacher_profile: { department_id: DEPT.id } })
const STUDENT = user({ id: '665f1c2e8f1b2a3c4d5e6f61', full_name: 'Sara Ali', email: 'sara@student.edu', role: 'student', account_status: 'pending_verification' })
const SETUP = { temporary_password: 'Tmp-9xQ2-Lm4P', expires_at: '2026-12-15T10:00:00Z', note: 'Give this to the user securely. It is shown only once.' }

function setup(users = [ME, TEACHER, STUDENT]) {
  authApi.getMe.mockResolvedValue(meFixture({ id: ME.id, role: 'admin', full_name: ME.full_name }))
  academicApi.listDepartments.mockResolvedValue(page([DEPT]))
  usersApi.listUsers.mockResolvedValue(page(users))
}

async function openPage() {
  renderApp('/users', { token: 'live' })
  expect(await screen.findByRole('heading', { level: 1, name: 'Users & Teachers' })).toBeInTheDocument()
  await screen.findByText('Meera Nair')
}

beforeEach(() => {
  vi.resetAllMocks()
  healthApi.getHealth.mockResolvedValue({ status: 'ok' })
  resetSession()
})

describe('users and teachers', () => {
  it('lists users with role, status and department, and marks your own row', async () => {
    setup()
    await openPage()
    expect(screen.getByText('(you)')).toBeInTheDocument()
    const table = within(screen.getByRole('table', { name: 'Users' }))
    expect(table.getByText('Pending verification')).toBeInTheDocument()
    expect(table.getByRole('cell', { name: 'CS' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Deactivate Admin One' })).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Deactivate Meera Nair' })).toBeInTheDocument()
  })

  it('sends search and filters to the server', async () => {
    setup()
    await openPage()
    await userEvent.selectOptions(screen.getByLabelText('Filter by role'), 'teacher')
    await userEvent.selectOptions(screen.getByLabelText('Filter by status'), 'inactive')
    await waitFor(() => expect(usersApi.listUsers).toHaveBeenLastCalledWith(expect.objectContaining({ role: 'teacher', status: 'inactive', page: 1 })))
  })

  it('creates a teacher and shows the temporary password once', async () => {
    setup()
    usersApi.createUser.mockResolvedValue({ user: user({ id: 'n1', full_name: 'Omar Khan', email: 'omar@institution.edu', must_change_password: true }), setup: SETUP })
    await openPage()
    await userEvent.click(screen.getByRole('button', { name: 'Add staff account' }))
    const form = within(await screen.findByRole('dialog', { name: 'Add staff account' }))
    await userEvent.type(form.getByLabelText('Full name'), 'Omar Khan')
    await userEvent.type(form.getByLabelText('Email'), 'not-an-email')
    await userEvent.click(form.getByRole('button', { name: 'Create account' }))
    expect(form.getByText('Enter a valid email address.')).toBeInTheDocument()
    await userEvent.clear(form.getByLabelText('Email'))
    await userEvent.type(form.getByLabelText('Email'), ' omar@institution.edu ')
    await userEvent.type(form.getByLabelText('Employee ID'), 'E-104')
    await userEvent.selectOptions(form.getByLabelText('Department'), DEPT.id)
    await userEvent.click(form.getByRole('button', { name: 'Create account' }))
    await waitFor(() =>
      expect(usersApi.createUser).toHaveBeenCalledWith({
        full_name: 'Omar Khan', email: 'omar@institution.edu', role: 'teacher', teacher_profile: { employee_id: 'E-104', department_id: DEPT.id, designation: null },
      }),
    )
    const shown = within(await screen.findByRole('dialog', { name: 'Temporary password' }))
    expect(shown.getByTestId('temporary-password')).toHaveTextContent('Tmp-9xQ2-Lm4P')
    expect(shown.getByText('Shown only once')).toBeInTheDocument()
    await userEvent.click(shown.getByRole('button', { name: 'I have saved it' }))
    await waitFor(() => expect(screen.queryByText('Tmp-9xQ2-Lm4P')).not.toBeInTheDocument())
  })

  it('creates an administrator without a teacher profile', async () => {
    setup()
    usersApi.createUser.mockResolvedValue({ user: user({ id: 'n2', full_name: 'Second Admin', email: 'a2@institution.edu', role: 'admin' }), setup: SETUP })
    await openPage()
    await userEvent.click(screen.getByRole('button', { name: 'Add staff account' }))
    const form = within(await screen.findByRole('dialog', { name: 'Add staff account' }))
    await userEvent.type(form.getByLabelText('Full name'), 'Second Admin')
    await userEvent.type(form.getByLabelText('Email'), 'a2@institution.edu')
    await userEvent.selectOptions(form.getByLabelText('Role'), 'admin')
    expect(form.queryByLabelText('Employee ID')).not.toBeInTheDocument()
    await userEvent.click(form.getByRole('button', { name: 'Create account' }))
    await waitFor(() => expect(usersApi.createUser).toHaveBeenCalledWith({ full_name: 'Second Admin', email: 'a2@institution.edu', role: 'admin' }))
  })

  it('shows a duplicate email from the server', async () => {
    setup()
    usersApi.createUser.mockRejectedValue(apiError(409, 'CONFLICT', 'A user with this email already exists.'))
    await openPage()
    await userEvent.click(screen.getByRole('button', { name: 'Add staff account' }))
    const form = within(await screen.findByRole('dialog', { name: 'Add staff account' }))
    await userEvent.type(form.getByLabelText('Full name'), 'Meera Again')
    await userEvent.type(form.getByLabelText('Email'), 'meera@institution.edu')
    await userEvent.click(form.getByRole('button', { name: 'Create account' }))
    expect(await form.findByText('A user with this email already exists.')).toBeInTheDocument()
  })

  it('does not let you change your own role or status', async () => {
    setup()
    await openPage()
    await userEvent.click(screen.getByRole('button', { name: 'Edit Admin One' }))
    const form = within(await screen.findByRole('dialog', { name: 'Edit Admin One' }))
    expect(form.getByLabelText('Role')).toBeDisabled()
    expect(form.getByLabelText('Account status')).toBeDisabled()
  })

  it('issues a new temporary password from the edit form', async () => {
    setup()
    usersApi.updateUser.mockResolvedValue({ user: { ...TEACHER, must_change_password: true }, setup: SETUP })
    await openPage()
    await userEvent.click(screen.getByRole('button', { name: 'Edit Meera Nair' }))
    const form = within(await screen.findByRole('dialog', { name: 'Edit Meera Nair' }))
    expect(form.getByLabelText('Department')).toHaveValue(DEPT.id)
    await userEvent.click(form.getByLabelText(/Issue a new temporary password/))
    await userEvent.click(form.getByRole('button', { name: 'Save changes' }))
    await waitFor(() =>
      expect(usersApi.updateUser).toHaveBeenCalledWith(TEACHER.id, {
        full_name: 'Meera Nair', phone: '', teacher_profile: { employee_id: null, department_id: DEPT.id, designation: null }, issue_temporary_password: true,
      }),
    )
    expect(await screen.findByTestId('temporary-password')).toHaveTextContent('Tmp-9xQ2-Lm4P')
  })

  it('changing a role signs the user out everywhere', async () => {
    setup()
    usersApi.updateUser.mockResolvedValue({ user: { ...TEACHER, role: 'admin' }, setup: null })
    await openPage()
    await userEvent.click(screen.getByRole('button', { name: 'Edit Meera Nair' }))
    const form = within(await screen.findByRole('dialog', { name: 'Edit Meera Nair' }))
    await userEvent.selectOptions(form.getByLabelText('Role'), 'admin')
    const signOut = form.getByLabelText('Sign this user out on every device')
    expect(signOut).toBeChecked()
    expect(signOut).toBeDisabled()
    await userEvent.click(form.getByRole('button', { name: 'Save changes' }))
    await waitFor(() => expect(usersApi.updateUser).toHaveBeenCalledWith(TEACHER.id, { full_name: 'Meera Nair', phone: '', role: 'admin' }))
  })

  it('offers no role change or temporary password for students', async () => {
    setup()
    await openPage()
    await userEvent.click(screen.getByRole('button', { name: 'Edit Sara Ali' }))
    const form = within(await screen.findByRole('dialog', { name: 'Edit Sara Ali' }))
    expect(form.getByLabelText('Role')).toBeDisabled()
    expect(form.queryByLabelText(/Issue a new temporary password/)).not.toBeInTheDocument()
    expect(within(form.getByLabelText('Account status')).queryByRole('option', { name: 'Active' })).not.toBeInTheDocument()
  })

  it('deactivates after confirmation and reactivates inactive accounts', async () => {
    const inactive = user({ id: '665f1c2e8f1b2a3c4d5e6f12', full_name: 'Omar Khan', email: 'omar@institution.edu', account_status: 'inactive' })
    setup([ME, TEACHER, inactive])
    usersApi.deactivateUser.mockResolvedValue()
    usersApi.updateUser.mockResolvedValue({ user: { ...inactive, account_status: 'active' }, setup: null })
    await openPage()
    await userEvent.click(screen.getByRole('button', { name: 'Deactivate Meera Nair' }))
    const confirm = within(await screen.findByRole('dialog', { name: 'Deactivate account?' }))
    await userEvent.click(confirm.getByRole('button', { name: 'Deactivate' }))
    await waitFor(() => expect(usersApi.deactivateUser).toHaveBeenCalledWith(TEACHER.id))
    await userEvent.click(screen.getByRole('button', { name: 'Reactivate Omar Khan' }))
    await waitFor(() => expect(usersApi.updateUser).toHaveBeenCalledWith(inactive.id, { account_status: 'active' }))
  })

  it('shows the server reason when the last administrator cannot be removed', async () => {
    const other = user({ id: '665f1c2e8f1b2a3c4d5e6f02', full_name: 'Admin Two', email: 'a2@institution.edu', role: 'admin' })
    setup([ME, other, TEACHER])
    usersApi.deactivateUser.mockRejectedValue(apiError(409, 'CONFLICT', 'At least one active administrator must remain.'))
    await openPage()
    await userEvent.click(screen.getByRole('button', { name: 'Deactivate Admin Two' }))
    const confirm = within(await screen.findByRole('dialog', { name: 'Deactivate account?' }))
    await userEvent.click(confirm.getByRole('button', { name: 'Deactivate' }))
    expect(await confirm.findByText('At least one active administrator must remain.')).toBeInTheDocument()
  })

  it('is for administrators only', async () => {
    authApi.getMe.mockResolvedValue(meFixture({ role: 'teacher' }))
    renderApp('/users', { token: 'live' })
    expect(await screen.findByText('You do not have access to this page')).toBeInTheDocument()
    expect(usersApi.listUsers).not.toHaveBeenCalled()
  })
})
