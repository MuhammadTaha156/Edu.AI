import { cn } from '../../lib/cn'

/**
 * Status chip: compact pill, tinted background, high-contrast text (DESIGN.md "Chips & Status Badges").
 * Text uses the darker `on-*-container` tones so contrast stays above 4.5:1 (PRD NFR-04).
 */
const VARIANTS = {
  neutral: 'bg-surface-container text-on-surface-variant',
  primary: 'bg-primary-fixed text-on-primary-fixed-variant',
  success: 'bg-success-container text-on-success-container',
  warning: 'bg-warning-container text-on-warning-container',
  danger: 'bg-danger-container text-on-danger-container',
}

const DOTS = {
  neutral: 'bg-outline',
  primary: 'bg-primary-container',
  success: 'bg-success',
  warning: 'bg-warning',
  danger: 'bg-danger',
}

export default function Badge({ variant = 'neutral', dot = false, className = '', children }) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-space-xs rounded-full px-2.5 py-0.5 text-label-md whitespace-nowrap',
        VARIANTS[variant],
        className,
      )}
    >
      {dot ? <span aria-hidden="true" className={cn('h-1.5 w-1.5 rounded-full', DOTS[variant])} /> : null}
      {children}
    </span>
  )
}
