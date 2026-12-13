import { useEffect, useState } from 'react'
import * as academicApi from '../../api/academic'
import { listAll } from '../../api/academic'
import * as settingsApi from '../../api/settings'

/** Loads once on mount. Returns null while loading, then the value (or `fallback` on failure). */
function useOnce(load, fallback) {
  const [value, setValue] = useState(null)
  useEffect(() => {
    let live = true
    Promise.resolve()
      .then(load)
      .then((v) => live && setValue(v ?? fallback))
      .catch(() => live && setValue(fallback))
    return () => {
      live = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])
  return value
}

/** Classes the signed-in staff member may use (the server returns only a teacher's own classes). */
export function useClasses({ status = 'active' } = {}) {
  return useOnce(() => listAll(academicApi.listClasses, status ? { status } : {}), [])
}

export function useDepartments() {
  return useOnce(() => listAll(academicApi.listDepartments), [])
}

export function useTerms() {
  return useOnce(() => listAll(academicApi.listTerms), [])
}

/** Category thresholds from settings (every role can read them). */
export function useThresholds() {
  return useOnce(() => settingsApi.getSettings().then((s) => s.category_thresholds), null)
}

/** Full class (with its subjects) for a selected class id. */
export function useClassDetail(classId) {
  const [state, setState] = useState({ id: null, data: null })
  useEffect(() => {
    if (!classId) return undefined
    let live = true
    academicApi
      .getClass(classId)
      .then((data) => live && setState({ id: classId, data }))
      .catch(() => live && setState({ id: classId, data: null }))
    return () => {
      live = false
    }
  }, [classId])
  return state.id === classId ? state.data : null
}
