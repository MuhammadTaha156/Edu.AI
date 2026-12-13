import { cn } from '../../lib/cn'
import Icon from './Icon'
import { pageRange, pageWindow } from './paginationUtils'

/**
 * "Showing a–b of N" with Previous / numbered pages / Next, as in the Stitch student directory.
 * The API returns {items, total, page, page_size}; this component only needs those three numbers.
 */
export default function Pagination({ page, pageSize, total, onPageChange, noun = 'results' }) {
  const totalPages = Math.max(1, Math.ceil(total / pageSize))
  const { from, to } = pageRange(page, pageSize, total)
  const go = (p) => onPageChange(Math.min(totalPages, Math.max(1, p)))

  return (
    <nav aria-label="Pagination" className="flex flex-wrap items-center justify-between gap-space-sm">
      <p className="tabular text-body-sm text-on-surface-variant">
        Showing {from}–{to} of {total} {noun}
      </p>
      <div className="flex items-center gap-space-xs">
        <button
          type="button"
          onClick={() => go(page - 1)}
          disabled={page <= 1}
          className="inline-flex h-8 items-center gap-1 rounded-lg border border-outline-variant bg-surface-container-lowest px-space-sm text-label-md hover:bg-surface disabled:cursor-not-allowed disabled:opacity-50"
        >
          <Icon name="chevron_left" size={16} />
          Previous
        </button>
        {pageWindow(page, totalPages).map((p, i) =>
          p === null ? (
            <span key={`gap-${i}`} aria-hidden="true" className="px-1 text-on-surface-variant">
              …
            </span>
          ) : (
            <button
              key={p}
              type="button"
              onClick={() => go(p)}
              aria-label={`Page ${p}`}
              aria-current={p === page ? 'page' : undefined}
              className={cn(
                'tabular h-8 min-w-8 rounded-lg px-space-sm text-label-md',
                p === page
                  ? 'bg-primary-container text-on-primary'
                  : 'border border-transparent text-on-surface-variant hover:bg-surface-container-low',
              )}
            >
              {p}
            </button>
          ),
        )}
        <button
          type="button"
          onClick={() => go(page + 1)}
          disabled={page >= totalPages}
          className="inline-flex h-8 items-center gap-1 rounded-lg border border-outline-variant bg-surface-container-lowest px-space-sm text-label-md hover:bg-surface disabled:cursor-not-allowed disabled:opacity-50"
        >
          Next
          <Icon name="chevron_right" size={16} />
        </button>
      </div>
    </nav>
  )
}
