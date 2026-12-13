/**
 * Page numbers to show, with null as an ellipsis. Always includes first, last and the pages around current.
 * Example: pages(5, 20) -> [1, null, 4, 5, 6, null, 20]
 */
export function pageWindow(current, totalPages, siblings = 1) {
  if (totalPages <= 1) return [1]
  const items = new Set([1, totalPages])
  for (let p = current - siblings; p <= current + siblings; p += 1) {
    if (p >= 1 && p <= totalPages) items.add(p)
  }
  const sorted = [...items].sort((a, b) => a - b)
  const result = []
  sorted.forEach((p, i) => {
    if (i > 0 && p - sorted[i - 1] > 1) result.push(null)
    result.push(p)
  })
  return result
}

export function pageRange(page, pageSize, total) {
  if (total === 0) return { from: 0, to: 0 }
  return { from: (page - 1) * pageSize + 1, to: Math.min(page * pageSize, total) }
}
