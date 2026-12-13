import Badge from '../../components/ui/Badge'
import Icon from '../../components/ui/Icon'
import Notice from '../../components/ui/Notice'
import Select from '../../components/ui/Select'
import { friendlyError } from '../../lib/errors'

export function StatusBadge({ status }) {
  return <Badge variant={status === 'active' ? 'success' : 'neutral'}>{status === 'active' ? 'Active' : 'Inactive'}</Badge>
}

export function SearchBox({ label, value, onChange }) {
  return (
    <div className="relative w-full sm:w-64">
      <Icon name="search" size={16} className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-on-surface-variant" />
      <input
        type="search"
        aria-label={label}
        placeholder={label}
        value={value}
        maxLength={100}
        onChange={(e) => onChange(e.target.value)}
        className="h-9 w-full rounded-lg border border-outline-variant bg-surface-container-lowest pl-8 pr-space-sm text-body-sm focus:border-primary-container focus:ring-2 focus:ring-primary-container/20 focus:outline-none"
      />
    </div>
  )
}

export function Toolbar({ children, action }) {
  return (
    <div className="mb-space-md flex flex-wrap items-center justify-between gap-space-sm">
      <div className="flex flex-wrap items-center gap-space-sm">{children}</div>
      {action}
    </div>
  )
}

export function CompactSelect({ label, value, onChange, options }) {
  return (
    <div className="w-44">
      <Select aria-label={label} value={value} onChange={(e) => onChange(e.target.value)} options={options} className="h-9" />
    </div>
  )
}

export function ListError({ error, onRetry }) {
  if (!error) return null
  return (
    <div className="p-space-md">
      <Notice tone="error" title="Could not load the list">
        {friendlyError(error)}{' '}
        <button type="button" className="text-primary underline" onClick={onRetry}>
          Try again
        </button>
      </Notice>
    </div>
  )
}
