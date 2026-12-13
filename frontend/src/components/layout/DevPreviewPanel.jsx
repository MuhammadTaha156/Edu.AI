import { useNavigate } from 'react-router-dom'
import { useApiHealth } from '../../hooks/useApiHealth'
import { useAuth } from '../../hooks/useAuth'
import { ROLE_LABELS, ROLES } from '../../lib/constants'
import { cn } from '../../lib/cn'

const STATUS_STYLE = {
  ok: { dot: 'bg-success', text: 'API online' },
  degraded: { dot: 'bg-warning', text: 'API degraded' },
  offline: { dot: 'bg-danger', text: 'API offline' },
  checking: { dot: 'bg-outline', text: 'Checking API' },
}

/**
 * Development-only footer for the sidebar: switch the preview role and see backend /health status.
 * Rendered only when the stub auth allows previews (npm run dev). Never shown in a production build.
 */
export default function DevPreviewPanel({ collapsed }) {
  const { role, previewSignIn, isPreview } = useAuth()
  const navigate = useNavigate()
  const health = useApiHealth()
  const status = STATUS_STYLE[health.status]

  if (collapsed) {
    return (
      <div className="hidden justify-center py-1 lg:flex" title={`Dev preview. ${status.text}`}>
        <span aria-hidden="true" className={cn('h-2.5 w-2.5 rounded-full', status.dot)} />
        <span className="sr-only">{status.text}</span>
      </div>
    )
  }

  return (
    <div className="space-y-space-xs py-1">
      <div className="text-label-sm uppercase text-on-surface-variant">{isPreview ? 'Dev layout preview (not auth)' : 'Development'}</div>
      {isPreview ? (
        <>
          <label className="sr-only" htmlFor="dev-role">
            Preview role
          </label>
          <select
            id="dev-role"
            value={role ?? ''}
            onChange={(e) => {
              previewSignIn(e.target.value)
              navigate('/dashboard')
            }}
            className="h-8 w-full rounded-lg border border-outline-variant bg-surface px-space-sm text-label-md text-on-surface"
          >
            {Object.values(ROLES).map((r) => (
              <option key={r} value={r}>
                {ROLE_LABELS[r]}
              </option>
            ))}
          </select>
        </>
      ) : null}
      <div className="flex items-center gap-space-xs text-label-md text-on-surface-variant" aria-live="polite">
        <span aria-hidden="true" className={cn('h-2 w-2 rounded-full', status.dot)} />
        {status.text}
      </div>
    </div>
  )
}
