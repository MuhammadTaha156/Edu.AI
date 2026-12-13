import { useNavigate } from 'react-router-dom'
import Button from '../../../components/ui/Button'
import { useAuth } from '../../../hooks/useAuth'
import { ROLE_LABELS, ROLES } from '../../../lib/constants'

/**
 * Development only (loaded through a build-time `import.meta.env.DEV` check, so it is absent from production).
 * Opens the layout as a role. It is NOT authentication: the backend refuses any request without a valid token.
 */
export default function DevPreviewLogin() {
  const { previewSignIn } = useAuth()
  const navigate = useNavigate()
  return (
    <div className="space-y-space-sm rounded-lg border border-dashed border-outline-variant p-space-sm">
      <p className="text-label-md text-on-surface-variant">
        Development layout preview only. This is not authentication and cannot call the API.
      </p>
      <div className="flex flex-wrap gap-space-xs">
        {Object.values(ROLES).map((role) => (
          <Button
            key={role}
            size="sm"
            variant="secondary"
            onClick={() => {
              previewSignIn(role)
              navigate('/dashboard')
            }}
          >
            Preview as {ROLE_LABELS[role]}
          </Button>
        ))}
      </div>
    </div>
  )
}
