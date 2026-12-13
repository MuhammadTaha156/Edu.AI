import { useId } from 'react'
import { cn } from '../../lib/cn'

/** Switch (role="switch"), used for the Settings toggles in the Stitch export. */
export default function Toggle({ checked, onChange, label, description, disabled = false, id }) {
  const autoId = useId()
  const baseId = id ?? autoId
  return (
    <div className="flex items-start justify-between gap-space-md">
      <div className="min-w-0">
        <div id={`${baseId}-label`} className="text-label-lg text-on-surface">
          {label}
        </div>
        {description ? <div className="text-body-sm text-on-surface-variant">{description}</div> : null}
      </div>
      <button
        type="button"
        role="switch"
        aria-checked={checked}
        aria-labelledby={`${baseId}-label`}
        disabled={disabled}
        onClick={() => onChange?.(!checked)}
        className={cn(
          'relative inline-flex h-6 w-11 shrink-0 items-center rounded-full transition-colors duration-150',
          'disabled:cursor-not-allowed disabled:opacity-50',
          checked ? 'bg-primary-container' : 'bg-outline-variant',
        )}
      >
        <span
          className={cn(
            'inline-block h-5 w-5 rounded-full bg-white shadow-card transition-transform duration-150',
            checked ? 'translate-x-5' : 'translate-x-0.5',
          )}
        />
      </button>
    </div>
  )
}
