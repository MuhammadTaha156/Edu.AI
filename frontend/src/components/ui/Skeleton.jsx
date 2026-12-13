import { cn } from '../../lib/cn'

/** Loading placeholder. Decorative; the surrounding region should carry aria-busy. */
export default function Skeleton({ className = '' }) {
  return <div aria-hidden="true" className={cn('animate-pulse rounded-lg bg-surface-container', className)} />
}
