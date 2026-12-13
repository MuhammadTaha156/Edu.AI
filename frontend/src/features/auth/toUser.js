/** Map the backend's user JSON (snake_case, from GET /auth/me and the login response) to the shape the UI uses. */
export function toUser(me) {
  return {
    id: me.id,
    fullName: me.full_name,
    email: me.email,
    role: me.role,
    accountStatus: me.account_status,
    mustChangePassword: Boolean(me.must_change_password),
    phone: me.phone ?? '',
    studentId: me.student_id ?? null,
    studentCode: me.student_code ?? null,
    teacherProfile: me.teacher_profile ?? null,
  }
}
