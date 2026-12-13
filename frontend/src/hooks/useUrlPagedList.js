import { useCallback, useEffect, useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'

/**
 * A server-paginated list whose filters and page live in the URL (?q=…&class_id=…&page=2), so a filtered view can be
 * reloaded, bookmarked and shared, and Back restores it.
 *
 * - `keys` are the filter names read from the URL and passed to `fetcher` (empty values are left out).
 * - Changing a filter returns to page 1. `setFilter` replaces the history entry so typing does not flood Back.
 * - A response for an outdated request is ignored; `loading` is true until the current request answers.
 */
export function useUrlPagedList(fetcher, keys, { pageSize = 20 } = {}) {
  const [params, setParams] = useSearchParams()
  const filters = useMemo(() => Object.fromEntries(keys.map((k) => [k, params.get(k) ?? ''])), [keys, params])
  const page = Math.max(1, Number.parseInt(params.get('page') ?? '1', 10) || 1)
  const [revision, setRevision] = useState(0)
  const [result, setResult] = useState({ requestKey: null, items: [], total: 0, error: null, extra: {} })
  const requestKey = `${JSON.stringify(filters)}|${page}|${pageSize}|${revision}`

  useEffect(() => {
    let current = true
    fetcher({ ...filters, page, pageSize })
      .then((data) => {
        if (!current) return
        const { items, total, ...extra } = data
        setResult({ requestKey, items, total, error: null, extra })
      })
      .catch((error) => {
        if (current) setResult((r) => ({ ...r, requestKey, error }))
      })
    return () => {
      current = false
    }
  }, [fetcher, filters, page, pageSize, requestKey])

  const setFilter = useCallback(
    (key, value) =>
      setParams(
        (prev) => {
          const next = new URLSearchParams(prev)
          if (value) next.set(key, value)
          else next.delete(key)
          next.delete('page')
          return next
        },
        { replace: true },
      ),
    [setParams],
  )
  const setPage = useCallback(
    (p) =>
      setParams((prev) => {
        const next = new URLSearchParams(prev)
        if (p > 1) next.set('page', String(p))
        else next.delete('page')
        return next
      }),
    [setParams],
  )
  const reload = useCallback(() => setRevision((r) => r + 1), [])

  return {
    filters,
    setFilter,
    items: result.items,
    total: result.total,
    extra: result.extra,
    error: result.requestKey === requestKey ? result.error : null,
    loading: result.requestKey !== requestKey,
    page,
    pageSize,
    setPage,
    reload,
  }
}
