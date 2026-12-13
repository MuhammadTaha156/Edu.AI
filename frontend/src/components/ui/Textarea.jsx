import { useId } from 'react'
import { cn } from '../../lib/cn'
import { CONTROL_BASE, CONTROL_ERROR, CONTROL_OK } from './fieldStyles'

export default function Textarea({ label, hint, error, rows = 4, className = '', id, ...rest }) {
  const autoId = useId()
  const areaId = id ?? autoId
  const errorId = error ? `${areaId}-error` : undefined
  const hintId = hint ? `${areaId}-hint` : undefined
  return (
    <div className="space-y-space-xs">
      {label ? (
        <label htmlFor={areaId} className="block text-label-md text-on-surface">
          {label}
        </label>
      ) : null}
      <textarea
        id={areaId}
        rows={rows}
        aria-invalid={error ? true : undefined}
        aria-describedby={[errorId, hintId].filter(Boolean).join(' ') || undefined}
        className={cn(CONTROL_BASE, error ? CONTROL_ERROR : CONTROL_OK, 'resize-y px-space-sm py-space-sm', className)}
        {...rest}
      />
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
