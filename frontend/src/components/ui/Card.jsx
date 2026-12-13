import { cn } from '../../lib/cn'

/** White surface, 1 px outline-variant border, 12 px radius, soft ambient shadow (DESIGN.md "Cards"). */
export default function Card({ as: Component = 'div', padding = 'lg', className = '', children, ...rest }) {
  const pad = padding === 'none' ? '' : padding === 'md' ? 'p-space-md' : 'p-space-lg'
  return (
    <Component
      className={cn('rounded-xl border border-outline-variant bg-surface-container-lowest shadow-card', pad, className)}
      {...rest}
    >
      {children}
    </Component>
  )
}

export function CardHeader({ title, subtitle, action, className = '' }) {
  return (
    <div className={cn('mb-space-md flex items-start justify-between gap-space-md', className)}>
      <div className="min-w-0">
        <h2 className="text-title-md text-on-surface">{title}</h2>
        {subtitle ? <p className="mt-0.5 text-body-sm text-on-surface-variant">{subtitle}</p> : null}
      </div>
      {action ? <div className="shrink-0">{action}</div> : null}
    </div>
  )
}
