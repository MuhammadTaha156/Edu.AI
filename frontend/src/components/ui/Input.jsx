import { useId } from 'react'
import { cn } from '../../lib/cn'
import { CONTROL_BASE, CONTROL_ERROR, CONTROL_OK } from './fieldStyles'
import Icon from './Icon'

/** Text input with label, hint and error. Associates all three with the control for screen readers. */
export default function Input({
  label,
  hint,
  error,
  leftIcon,
  rightSlot,
  className = '',
  id,
  required,
  ...rest
}) {
  const autoId = useId()
  const inputId = id ?? autoId
  const hintId = hint ? `${inputId}-hint` : undefined
  const errorId = error ? `${inputId}-error` : undefined
  const describedBy = [errorId, hintId].filter(Boolean).join(' ') || undefined

  return (
    <div className="space-y-space-xs">
      {label ? (
        <label htmlFor={inputId} className="block text-label-md text-on-surface">
          {label}
          {required ? <span className="text-error" aria-hidden="true"> *</span> : null}
        </label>
      ) : null}
      <div className="relative">
        {leftIcon ? (
          <Icon
            name={leftIcon}
            size={18}
            className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-on-surface-variant"
          />
        ) : null}
        <input
          id={inputId}
          required={required}
          aria-invalid={error ? true : undefined}
          aria-describedby={describedBy}
          className={cn(
            CONTROL_BASE,
            error ? CONTROL_ERROR : CONTROL_OK,
            'h-10',
            leftIcon ? 'pl-9' : 'pl-space-sm',
            rightSlot ? 'pr-10' : 'pr-space-sm',
            className,
          )}
          {...rest}
        />
        {rightSlot ? <div className="absolute right-1.5 top-1/2 -translate-y-1/2">{rightSlot}</div> : null}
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
