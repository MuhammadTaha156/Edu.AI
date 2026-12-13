import { cn } from '../../lib/cn'
import Icon from './Icon'

const VARIANTS = {
  primary: 'bg-primary-container text-on-primary hover:bg-primary disabled:hover:bg-primary-container',
  secondary:
    'bg-surface-container-lowest text-on-surface border border-outline-variant hover:bg-surface disabled:hover:bg-surface-container-lowest',
  ghost: 'bg-transparent text-on-surface-variant hover:bg-surface-container-low hover:text-on-surface',
  danger: 'bg-error text-on-error hover:opacity-90',
}

const SIZES = {
  sm: 'h-9 px-space-md',
  md: 'h-10 px-space-md',
}

/**
 * Button. `as` lets it render a router Link or anchor with the same styling.
 * `loading` shows a spinner and disables the control.
 */
export default function Button({
  as: Component = 'button',
  variant = 'primary',
  size = 'md',
  loading = false,
  disabled = false,
  icon,
  fullWidth = false,
  className = '',
  children,
  type,
  ...rest
}) {
  const isButton = Component === 'button'
  const isDisabled = disabled || loading
  return (
    <Component
      type={isButton ? (type ?? 'button') : undefined}
      disabled={isButton ? isDisabled : undefined}
      aria-disabled={!isButton && isDisabled ? true : undefined}
      aria-busy={loading || undefined}
      className={cn(
        'inline-flex items-center justify-center gap-space-xs rounded-lg text-label-lg whitespace-nowrap transition-colors duration-150',
        'disabled:cursor-not-allowed disabled:opacity-60',
        VARIANTS[variant],
        SIZES[size],
        fullWidth && 'w-full',
        className,
      )}
      {...rest}
    >
      {loading ? <Icon name="progress" size={16} className="animate-spin" /> : icon ? <Icon name={icon} size={16} /> : null}
      {children}
    </Component>
  )
}
