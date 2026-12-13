import { cn } from '../../lib/cn'
import Badge from './Badge'
import Card from './Card'
import Icon from './Icon'

const TONES = {
  positive: 'text-success',
  negative: 'text-error',
  neutral: 'text-on-surface-variant',
}

/**
 * KPI summary card, as used on every dashboard in the Stitch export:
 * label, icon tile, large tabular value, and a delta / helper line.
 * `value` and `delta` are supplied by the caller. Nothing here is computed or hard-coded.
 */
export default function KpiCard({ label, value, icon, delta, deltaTone = 'neutral', helper, badge, className = '' }) {
  return (
    <Card padding="md" className={cn('flex flex-col justify-between gap-space-md', className)}>
      <div className="flex items-start justify-between gap-space-sm">
        <span className="text-label-md text-on-surface-variant">{label}</span>
        {badge ? (
          <Badge variant={badge.variant ?? 'danger'}>{badge.label}</Badge>
        ) : icon ? (
          <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-primary-fixed text-primary">
            <Icon name={icon} size={18} />
          </span>
        ) : null}
      </div>
      <div>
        <div className="tabular text-headline-md text-on-surface">{value}</div>
        {delta || helper ? (
          <div className="mt-space-xs flex flex-wrap items-center gap-x-space-xs text-label-md">
            {delta ? <span className={cn('tabular font-medium', TONES[deltaTone])}>{delta}</span> : null}
            {helper ? <span className="text-on-surface-variant">{helper}</span> : null}
          </div>
        ) : null}
      </div>
    </Card>
  )
}
