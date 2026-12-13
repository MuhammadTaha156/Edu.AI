import { useEffect, useState } from 'react'
import { getHealth } from '../api/health'

/** Polls GET /health once on mount. status: 'checking' | 'ok' | 'degraded' | 'offline'. */
export function useApiHealth() {
  const [state, setState] = useState({ status: 'checking', data: null })

  useEffect(() => {
    const controller = new AbortController()
    getHealth(controller.signal)
      .then((data) => setState({ status: data.status === 'ok' ? 'ok' : 'degraded', data }))
      .catch((error) => {
        if (controller.signal.aborted || error?.code === 'ERR_CANCELED') return
        setState({ status: 'offline', data: null })
      })
    return () => controller.abort()
  }, [])

  return state
}
