import { useCallback, useEffect, useState } from 'react'

/**
 * Loads one page of a server list and reloads when the page or filters change.
 * `fetcher({ page, pageSize, ...filters })` must return { items, total }; it should be a stable function.
 *
 * - Changing the filters returns to page 1.
 * - A response for an outdated request (filters or page changed meanwhile) is ignored, so fast typing in a
 *   search box never shows stale rows.
 * - `loading` is derived: true until the response for the current request arrives.
 */
export function usePagedList(fetcher, { filters = {}, pageSize = 20 } = {}) {
  const filterKey = JSON.stringify(filters)
  const [paging, setPaging] = useState({ filterKey, page: 1 })
  const [revision, setRevision] = useState(0)
  const [result, setResult] = useState({ requestKey: null, items: [], total: 0, error: null })

  const page = paging.filterKey === filterKey ? paging.page : 1
  const requestKey = `${filterKey}|${page}|${pageSize}|${revision}`

  useEffect(() => {
    let current = true
    fetcher({ ...JSON.parse(filterKey), page, pageSize })
      .then((data) => {
        if (current) setResult({ requestKey, items: data.items, total: data.total, error: null })
      })
      .catch((error) => {
        if (current) setResult((r) => ({ ...r, requestKey, error }))
      })
    return () => {
      current = false
    }
  }, [fetcher, filterKey, page, pageSize, requestKey])

  const setPage = useCallback((p) => setPaging({ filterKey, page: p }), [filterKey])
  const reload = useCallback(() => setRevision((r) => r + 1), [])

  return {
    items: result.items,
    total: result.total,
    error: result.requestKey === requestKey ? result.error : null,
    loading: result.requestKey !== requestKey,
    page,
    pageSize,
    setPage,
    reload,
  }
}
