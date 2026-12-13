import { useId } from 'react'
import { cn } from '../../lib/cn'
import { CONTROL_BASE, CONTROL_ERROR, CONTROL_OK } from './fieldStyles'
import Icon from './Icon'

/** Native select with label and error. `options` is [{ value, label }]. */
export default function Select({ label, hint, error, options = [], className = '', id, required, ...rest }) {
  const autoId = useId()
  const selectId = id ?? autoId
  const errorId = error ? `${selectId}-error` : undefined
  const hintId = hint ? `${selectId}-hint` : undefined
  return (
    <div className="space-y-space-xs">
      {label ? (
        <label htmlFor={selectId} className="block text-label-md text-on-surface">
          {label}
        </label>
      ) : null}
      <div className="relative">
        <select
          id={selectId}
          required={required}
          aria-invalid={error ? true : undefined}
          aria-describedby={[errorId, hintId].filter(Boolean).join(' ') || undefined}
          className={cn(CONTROL_BASE, error ? CONTROL_ERROR : CONTROL_OK, 'h-10 appearance-none pl-space-sm pr-9', className)}
          {...rest}
        >
          {options.map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </select>
        <Icon
          name="expand_more"
          size={18}
          className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-on-surface-variant"
        />
      </div>
      {hint && !error ? (
        <p id={hintId} className="text-body-sm text-on-surface-variant">
          {hint}
        </p>
      ) : null}
      {error ? (
        <p id={errorId} role="alert" className="text-body-sm text-error">
          {error}
        </p>
      ) : null}
    </div>
  )
}
