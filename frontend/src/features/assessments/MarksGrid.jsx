import { cn } from '../../lib/cn'
import { CategoryBadge } from '../records/badges'
import { categoryFor, num } from '../records/format'

/**
 * Numeric marks entry for a list of students (design: "Quick Student Marks Entry").
 * The badge shows the observed performance category (D-04 thresholds) instead of the design's letter grades,
 * because the PRD defines no grading scale (D-06).
 * rows: [{ student: { id, full_name, student_code }, enrolled }]. values: { [studentId]: string }.
 */
export default function MarksGrid({ rows, values, onChange, max, thresholds, errors = {}, disabled = false, extra, caption }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse text-body-md">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr className="border-b border-outline-variant bg-surface">
            <th scope="col" className="px-space-md py-space-sm text-left text-label-sm uppercase text-on-surface-variant">Student</th>
            <th scope="col" className="px-space-md py-space-sm text-right text-label-sm uppercase text-on-surface-variant">Marks (max {num(max)})</th>
            <th scope="col" className="px-space-md py-space-sm text-left text-label-sm uppercase text-on-surface-variant">Category</th>
            {extra ? <th scope="col" className="px-space-md py-space-sm text-left text-label-sm uppercase text-on-surface-variant">{extra.header}</th> : null}
          </tr>
        </thead>
        <tbody className="divide-y divide-outline-variant">
          {rows.map((r) => {
            const id = r.student.id
            const raw = values[id] ?? ''
            const value = raw === '' ? null : Number(raw)
            const pctValue = value === null || Number.isNaN(value) || !max ? null : (value / max) * 100
            const error = errors[id]
            return (
              <tr key={id}>
                <td className="px-space-md py-space-sm">
                  <span className="block text-on-surface">{r.student.full_name}{r.enrolled === false ? <span className="text-body-sm text-on-surface-variant"> (no longer in class)</span> : null}</span>
                  <span className="tabular block text-body-sm text-on-surface-variant">ID: {r.student.student_code}</span>
                </td>
                <td className="px-space-md py-space-sm text-right">
                  <input type="number" inputMode="decimal" min="0" max={max} step="0.5" value={raw} disabled={disabled}
                    aria-label={`Marks for ${r.student.full_name}`} aria-invalid={error ? true : undefined}
                    onChange={(e) => onChange(id, e.target.value)}
                    className={cn('tabular h-10 w-24 rounded-lg border bg-surface-container-lowest px-space-sm text-right focus:outline-none focus:ring-2 focus:ring-primary-container/20',
                      error ? 'border-error' : 'border-outline-variant focus:border-primary-container')} />
                  {error ? <p role="alert" className="mt-1 text-body-sm text-error">{error}</p> : null}
                </td>
                <td className="px-space-md py-space-sm"><CategoryBadge category={categoryFor(pctValue, thresholds)} /></td>
                {extra ? <td className="px-space-md py-space-sm">{extra.render(r)}</td> : null}
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
