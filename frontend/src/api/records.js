import { API_PREFIX, apiClient } from './client'

/**
 * Phase 5 endpoints: students and rosters (10.4), attendance (10.5), assignments, examinations and engagement (10.6).
 * List functions take { page, pageSize, ...filters } and return the backend page { items, total, page, page_size }.
 * Empty filter values are not sent. Student endpoints accept the id "me" for the signed-in student's own record.
 */
function params({ page, pageSize, ...filters } = {}) {
  const out = {}
  if (page) out.page = page
  if (pageSize) out.page_size = pageSize
  for (const [key, value] of Object.entries(filters)) {
    if (value !== undefined && value !== null && value !== '') out[key] = value
  }
  return out
}

const get = async (path, query) => (await apiClient.get(`${API_PREFIX}${path}`, { params: query })).data
const post = async (path, body) => (await apiClient.post(`${API_PREFIX}${path}`, body)).data
const put = async (path, body) => (await apiClient.put(`${API_PREFIX}${path}`, body)).data
const patch = async (path, body) => (await apiClient.patch(`${API_PREFIX}${path}`, body)).data

// ---------------------------------------------------------------- students
export const listStudents = (q) => get('/students', params(q))
export const createStudent = (body) => post('/students', body)
export const getStudent = (id, q) => get(`/students/${id}`, params(q))
export const getStudentHistory = (id) => get(`/students/${id}/history`)
export const updateStudent = (id, body) => patch(`/students/${id}`, body)
export const deactivateStudent = async (id) => {
  await apiClient.delete(`${API_PREFIX}/students/${id}`)
}
export const getRoster = (classId, q) => get(`/classes/${classId}/students`, params(q))

// ---------------------------------------------------------------- attendance
export const saveAttendance = (body) => post('/attendance', body)
export const listAttendance = (q) => get('/attendance', params(q))
export const getAttendanceClassSummary = (q) => get('/attendance/class-summary', params(q))
export const getStudentAttendance = (id, q) => get(`/attendance/student/${id}`, params(q))
export const getAttendanceSummary = (id, q) => get(`/attendance/summary/${id}`, params(q))

// ---------------------------------------------------------------- assignments
export const listAssignments = (q) => get('/assignments', params(q))
export const createAssignment = (body) => post('/assignments', body)
export const getAssignment = (id) => get(`/assignments/${id}`)
export const updateAssignment = (id, body) => patch(`/assignments/${id}`, body)
export const saveAssignmentScores = (id, scores) => put(`/assignments/${id}/scores`, { scores })
export const getStudentAssignments = (id, q) => get(`/assignments/student/${id}`, params(q))

// ---------------------------------------------------------------- examinations
export const createExamSession = (body) => post('/academic-records', body)
export const listExamSessions = (q) => get('/academic-records/exams', params(q))
export const getExamSession = (groupId) => get(`/academic-records/exams/${groupId}`)
export const saveExamResults = (groupId, records) => put(`/academic-records/exams/${groupId}/records`, { records })
export const correctRecord = (id, body) => patch(`/academic-records/${id}`, body)
export const getStudentResults = (id, q) => get(`/academic-records/student/${id}`, params(q))

// ---------------------------------------------------------------- engagement (D-03)
export const reportStudyHours = (body) => put('/engagement/study-hours', body)
export const getStudyHours = (id = 'me') => get(`/engagement/study-hours/${id}`)
export const getParticipation = (q) => get('/engagement/participation', params(q))
export const saveParticipation = (body) => put('/engagement/participation', body)
export const correctEngagement = (id, body) => patch(`/engagement/${id}`, body)
