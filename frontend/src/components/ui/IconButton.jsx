import { cn } from '../../lib/cn'
import Icon from './Icon'

/** Square ghost icon button. `label` is required: it is the accessible name. */
export default function IconButton({ icon, label, size = 'md', className = '', ...rest }) {
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      className={cn(
        'inline-flex shrink-0 items-center justify-center rounded-lg text-on-surface-variant transition-colors duration-150',
        'hover:bg-surface-container-low hover:text-on-surface disabled:cursor-not-allowed disabled:opacity-50',
        size === 'sm' ? 'h-7 w-7' : 'h-9 w-9',
        className,
      )}
      {...rest}
    >
      <Icon name={icon} size={size === 'sm' ? 18 : 20} />
    </button>
  )
}
