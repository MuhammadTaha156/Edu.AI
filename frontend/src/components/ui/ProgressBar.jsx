import { cn } from '../../lib/cn'

const TONES = {
  primary: 'bg-primary-container',
  success: 'bg-success',
  warning: 'bg-warning',
  danger: 'bg-danger',
  neutral: 'bg-outline',
}

/** Horizontal progress bar with a label row (attendance breakdown, department performance in the designs). */
export default function ProgressBar({ label, value, max = 100, tone = 'primary', valueLabel, className = '' }) {
  const pct = max > 0 ? Math.min(100, Math.max(0, (value / max) * 100)) : 0
  return (
    <div className={cn('space-y-1', className)}>
      {label ? (
        <div className="flex items-center justify-between gap-space-sm text-body-sm">
          <span className="text-on-surface">{label}</span>
          <span className="tabular text-on-surface-variant">{valueLabel ?? `${Math.round(pct)}%`}</span>
        </div>
      ) : null}
      <div
        role="progressbar"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={max}
        aria-valuenow={value}
        className="h-2 w-full overflow-hidden rounded-full bg-surface-container"
      >
        <div className={cn('h-full rounded-full', TONES[tone])} style={{ width: `${pct}%` }} />
      </div>
    </div>
  )
}
