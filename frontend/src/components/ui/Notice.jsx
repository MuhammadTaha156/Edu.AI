import { cn } from '../../lib/cn'
import Icon from './Icon'

const TONES = {
  info: { box: 'bg-surface-container-low border-outline-variant text-on-surface', icon: 'info', iconColor: 'text-primary' },
  success: { box: 'bg-success-container/60 border-success/30 text-on-surface', icon: 'check_circle', iconColor: 'text-success' },
  warning: { box: 'bg-warning-container/60 border-warning/30 text-on-surface', icon: 'warning', iconColor: 'text-warning' },
  error: { box: 'bg-error-container/60 border-error/30 text-on-surface', icon: 'error', iconColor: 'text-error' },
}

/** Inline message banner (info notes, form feedback). Errors are announced; others are polite. */
export default function Notice({ tone = 'info', title, children, className = '' }) {
  const t = TONES[tone]
  return (
    <div
      role={tone === 'error' ? 'alert' : 'status'}
      className={cn('flex items-start gap-space-sm rounded-lg border p-space-sm text-body-sm', t.box, className)}
    >
      <Icon name={t.icon} size={18} className={cn('mt-0.5', t.iconColor)} />
      <div className="min-w-0">
        {title ? <div className="text-label-lg">{title}</div> : null}
        <div className={title ? 'text-on-surface-variant' : ''}>{children}</div>
      </div>
    </div>
  )
}
