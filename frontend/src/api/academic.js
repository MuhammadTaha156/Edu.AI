import { API_PREFIX, apiClient } from './client'

/**
 * Academic structure endpoints (backend Phase 4, implementation_plan.md 10.3).
 * List functions accept { page, pageSize, ...filters } and return the backend page { items, total, page, page_size }.
 * Empty filter values are not sent.
 */
function params({ page = 1, pageSize = 20, ...filters } = {}) {
  const out = { page, page_size: pageSize }
  for (const [key, value] of Object.entries(filters)) {
    if (value !== undefined && value !== null && value !== '') out[key] = value
  }
  return out
}

async function get(path, query) {
  const { data } = await apiClient.get(`${API_PREFIX}${path}`, { params: query })
  return data
}
async function post(path, body) {
  const { data } = await apiClient.post(`${API_PREFIX}${path}`, body)
  return data
}
async function patch(path, body) {
  const { data } = await apiClient.patch(`${API_PREFIX}${path}`, body)
  return data
}

// departments: read admin + teacher, write admin
export const listDepartments = (q) => get('/departments', params(q))
export const createDepartment = (body) => post('/departments', body)
export const updateDepartment = (id, body) => patch(`/departments/${id}`, body)

// subjects: read admin + teacher, write admin
export const listSubjects = (q) => get('/subjects', params(q))
export const createSubject = (body) => post('/subjects', body)
export const updateSubject = (id, body) => patch(`/subjects/${id}`, body)

// academic terms: read everyone signed in, write admin
export const listTerms = (q) => get('/terms', params(q))
export const createTerm = (body) => post('/terms', body)
export const updateTerm = (id, body) => patch(`/terms/${id}`, body)

// classes: admin all, teacher only their own (the server enforces this), write admin
export const listClasses = (q) => get('/classes', params(q))
export const getClass = (id) => get(`/classes/${id}`)
export const createClass = (body) => post('/classes', body)
export const updateClass = (id, body) => patch(`/classes/${id}`, body)

/** Fetch every page of a list (for pickers: active teachers, subjects, departments). Capped for safety. */
export async function listAll(fetcher, filters = {}, cap = 500) {
  const items = []
  for (let page = 1; items.length < cap; page += 1) {
    const data = await fetcher({ ...filters, page, pageSize: 100 })
    items.push(...data.items)
    if (items.length >= data.total || data.items.length === 0) break
  }
  return items.slice(0, cap)
}
