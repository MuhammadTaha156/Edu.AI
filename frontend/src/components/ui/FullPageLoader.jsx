import Icon from './Icon'

/** Full-screen status shown while the session is being checked. */
export default function FullPageLoader({ label = 'Checking your session…' }) {
  return (
    <div role="status" className="flex min-h-screen flex-col items-center justify-center gap-space-sm bg-surface text-on-surface-variant">
      <Icon name="progress" size={28} className="animate-spin text-primary-container" />
      <span className="text-body-md">{label}</span>
    </div>
  )
}
