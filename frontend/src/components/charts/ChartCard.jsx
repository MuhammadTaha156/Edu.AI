import Card, { CardHeader } from '../ui/Card'
import { DEFAULT_HEIGHT } from './chartTheme'

/** Card shell for a chart: title, subtitle, optional action, legend, fixed-height plot area. */
export default function ChartCard({ title, subtitle, action, legend, height = DEFAULT_HEIGHT, children, className = '' }) {
  return (
    <Card className={className}>
      <CardHeader title={title} subtitle={subtitle} action={action} />
      {legend && legend.length > 0 ? (
        <ul className="mb-space-sm flex flex-wrap gap-x-space-md gap-y-space-xs text-label-md text-on-surface-variant">
          {legend.map((item) => (
            <li key={item.label} className="inline-flex items-center gap-space-xs">
              <span aria-hidden="true" className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: item.color }} />
              {item.label}
            </li>
          ))}
        </ul>
      ) : null}
      <div style={{ height }}>{children}</div>
    </Card>
  )
}
