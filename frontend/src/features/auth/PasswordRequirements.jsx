import Icon from '../../components/ui/Icon'
import { cn } from '../../lib/cn'
import { passwordChecks } from './validation'

const ITEMS = [
  ['length', 'At least 8 characters'],
  ['letter', 'A letter'],
  ['number', 'A number'],
]

/** Live checklist for the password policy. Meets or not is shown with an icon and text, not colour alone. */
export default function PasswordRequirements({ password }) {
  const checks = passwordChecks(password)
  return (
    <ul className="space-y-0.5 text-body-sm" aria-label="Password requirements">
      {ITEMS.map(([key, label]) => (
        <li key={key} className={cn('flex items-center gap-space-xs', checks[key] ? 'text-success' : 'text-on-surface-variant')}>
          <Icon name={checks[key] ? 'check_circle' : 'info'} size={14} />
          <span>
            {label}
            <span className="sr-only">{checks[key] ? ' (met)' : ' (not met yet)'}</span>
          </span>
        </li>
      ))}
    </ul>
  )
}
