import { useId, useMemo, useState } from 'react'
import { cn } from '../../lib/cn'
import Icon from './Icon'

/**
 * Multi-select as a searchable list of checkboxes (assigning teachers and subjects to a class).
 * options: [{ value, label, hint?, disabled? }]; value: array of selected values.
 * Selected options that are no longer in `options` (for example a teacher who was deactivated) are listed first,
 * marked, and can still be removed.
 */
export default function CheckboxList({ label, options, value, onChange, error, emptyText = 'Nothing to choose from yet.', missingLabel = 'no longer available' }) {
  const id = useId()
  const [query, setQuery] = useState('')
  const known = useMemo(() => new Set(options.map((o) => o.value)), [options])
  const missing = value.filter((v) => !known.has(v)).map((v) => ({ value: v, label: v, hint: missingLabel, missing: true }))
  const all = [...missing, ...options]
  const q = query.trim().toLowerCase()
  const shown = q ? all.filter((o) => `${o.label} ${o.hint ?? ''}`.toLowerCase().includes(q)) : all

  function toggle(v) {
    onChange(value.includes(v) ? value.filter((x) => x !== v) : [...value, v])
  }

  return (
    <fieldset className="space-y-space-xs" aria-describedby={error ? `${id}-error` : undefined}>
      <legend className="flex w-full items-center justify-between text-label-md text-on-surface">
        <span>{label}</span>
        <span className="tabular text-on-surface-variant">{value.length} selected</span>
      </legend>
      {all.length > 6 ? (
        <div className="relative">
          <Icon name="search" size={16} className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-on-surface-variant" />
          <input
            type="search"
            aria-label={`Filter ${label.toLowerCase()}`}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Filter…"
            className="h-9 w-full rounded-lg border border-outline-variant bg-surface-container-lowest pl-8 pr-space-sm text-body-sm focus:border-primary-container focus:ring-2 focus:ring-primary-container/20 focus:outline-none"
          />
        </div>
      ) : null}
      <div className={cn('max-h-56 overflow-y-auto rounded-lg border', error ? 'border-error' : 'border-outline-variant')}>
        {shown.length === 0 ? (
          <p className="p-space-sm text-body-sm text-on-surface-variant">{all.length === 0 ? emptyText : 'No matches.'}</p>
        ) : (
          <ul className="divide-y divide-outline-variant">
            {shown.map((o) => {
              const inputId = `${id}-${o.value}`
              return (
                <li key={o.value}>
                  <label htmlFor={inputId} className={cn('flex cursor-pointer items-center gap-space-sm px-space-sm py-2 hover:bg-surface', o.disabled && 'cursor-not-allowed opacity-60')}>
                    <input
                      id={inputId}
                      type="checkbox"
                      className="h-4 w-4 accent-primary-container"
                      checked={value.includes(o.value)}
                      disabled={o.disabled && !value.includes(o.value)}
                      onChange={() => toggle(o.value)}
                    />
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-body-md text-on-surface">{o.label}</span>
                      {o.hint ? <span className={cn('block truncate text-body-sm', o.missing ? 'text-warning' : 'text-on-surface-variant')}>{o.hint}</span> : null}
                    </span>
                  </label>
                </li>
              )
            })}
          </ul>
        )}
      </div>
      {error ? (
        <p id={`${id}-error`} role="alert" className="text-body-sm text-error">
          {error}
        </p>
      ) : null}
    </fieldset>
  )
}
