import { cn } from '../../lib/cn'
import EmptyState from './EmptyState'
import Skeleton from './Skeleton'

const ALIGN = { left: 'text-left', right: 'text-right', center: 'text-center' }

/**
 * Data table following DESIGN.md "Lists & Data Tables": sticky uppercase header in label-sm,
 * 1 px row dividers, row hover, tabular numbers on numeric columns, horizontal scroll on small screens.
 *
 * columns: [{ key, header, render?(row), align?, numeric?, className? }]
 * Pass `loading` for skeleton rows and `emptyState` for the no-data view.
 */
export default function DataTable({
  columns,
  rows,
  rowKey = 'id',
  caption,
  loading = false,
  loadingRows = 5,
  emptyState,
  onRowClick,
  className = '',
}) {
  const showEmpty = !loading && rows.length === 0

  return (
    <div className={cn('overflow-x-auto', className)}>
      <table className="w-full min-w-[640px] border-collapse text-body-md" aria-busy={loading || undefined}>
        {caption ? <caption className="sr-only">{caption}</caption> : null}
        <thead>
          <tr className="border-b border-outline-variant bg-surface">
            {columns.map((col) => (
              <th
                key={col.key}
                scope="col"
                className={cn(
                  'sticky top-0 whitespace-nowrap px-space-md py-space-sm text-label-sm uppercase text-on-surface-variant',
                  ALIGN[col.align ?? (col.numeric ? 'right' : 'left')],
                )}
              >
                {col.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-outline-variant">
          {loading
            ? Array.from({ length: loadingRows }, (_, i) => (
                <tr key={`sk-${i}`}>
                  {columns.map((col) => (
                    <td key={col.key} className="px-space-md py-space-md">
                      <Skeleton className="h-4 w-full max-w-32" />
                    </td>
                  ))}
                </tr>
              ))
            : rows.map((row, index) => (
                <tr
                  key={row[rowKey] ?? index}
                  onClick={onRowClick ? () => onRowClick(row) : undefined}
                  className={cn('hover:bg-surface', onRowClick && 'cursor-pointer')}
                >
                  {columns.map((col) => (
                    <td
                      key={col.key}
                      className={cn(
                        'px-space-md py-space-md text-on-surface',
                        ALIGN[col.align ?? (col.numeric ? 'right' : 'left')],
                        col.numeric && 'tabular',
                        col.className,
                      )}
                    >
                      {col.render ? col.render(row) : row[col.key]}
                    </td>
                  ))}
                </tr>
              ))}
        </tbody>
      </table>
      {showEmpty ? (emptyState ?? <EmptyState title="No records found" description="There is nothing to show yet." />) : null}
    </div>
  )
}
