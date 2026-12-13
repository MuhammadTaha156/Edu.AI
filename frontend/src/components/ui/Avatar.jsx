import { cn } from '../../lib/cn'
import { initials } from './avatarUtils'

export default function Avatar({ name, size = 'md', className = '' }) {
  return (
    <span
      aria-hidden="true"
      className={cn(
        'inline-flex shrink-0 items-center justify-center rounded-full bg-primary-fixed text-primary',
        size === 'sm' ? 'h-7 w-7 text-label-sm' : 'h-9 w-9 text-label-md',
        className,
      )}
    >
      {initials(name)}
    </span>
  )
}
