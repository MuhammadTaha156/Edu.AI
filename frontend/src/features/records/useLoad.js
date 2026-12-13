import { useCallback, useEffect, useState } from 'react'

/**
 * Runs `load()` when `deps` change and keeps only the newest answer.
 * Returns { data, error, loading, reload }. `loading` is derived (true until the current request answers).
 */
export function useLoad(load, deps) {
  const key = JSON.stringify(deps)
  const [revision, setRevision] = useState(0)
  const [state, setState] = useState({ key: null, data: null, error: null })
  const requestKey = `${key}|${revision}`
  useEffect(() => {
    let live = true
    Promise.resolve()
      .then(load) // also turns a synchronous throw into an error state
      .then((data) => live && setState({ key: requestKey, data, error: null }))
      .catch((error) => live && setState({ key: requestKey, data: null, error }))
    return () => {
      live = false
    }
    // `load` is a new closure every render; `deps` (via requestKey) decide when to run it.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [requestKey])
  const reload = useCallback(() => setRevision((r) => r + 1), [])
  const current = state.key === requestKey
  return { data: current ? state.data : null, error: current ? state.error : null, loading: !current, reload }
}
