import { designFor, findPage, titleFor } from '../../app/navigation'
import Badge from '../../components/ui/Badge'
import Card, { CardHeader } from '../../components/ui/Card'
import Notice from '../../components/ui/Notice'
import PageHeader from '../../components/layout/PageHeader'
import { useAuth } from '../../hooks/useAuth'
import { ROLE_LABELS } from '../../lib/constants'

/**
 * Documented placeholder for pages that are built in a later phase. It states what the page will do,
 * which Stitch screen it follows, and which backend endpoints it will use. It shows no fabricated data
 * and calls no endpoint.
 */
export default function PlaceholderPage({ pageKey }) {
  const { role } = useAuth()
  const page = findPage(pageKey)
  if (!page) return null
  const design = designFor(page, role)

  return (
    <div>
      <PageHeader description={page.summary} actions={<Badge variant="primary">Planned: Phase {page.phase}</Badge>} />

      {page.mlPending ? (
        <Notice tone="warning" title="Machine learning is pending" className="mb-space-lg">
          This page depends on scikit-learn and SHAP, which cannot run on the current development machine
          (Windows Smart App Control blocks them). It stays pending until a safe way to run them is agreed.
        </Notice>
      ) : null}

      <div className="grid gap-space-lg lg:grid-cols-2">
        <Card>
          <CardHeader title="Status" subtitle={`Viewing as ${ROLE_LABELS[role]}`} />
          <p className="text-body-md text-on-surface-variant">
            {titleFor(page, role)} is not built yet. The layout, navigation and access rules around it are in
            place; the page content arrives in Phase {page.phase} of the implementation plan.
          </p>
        </Card>

        <Card>
          <CardHeader title="Design reference" subtitle="design-preference/ (Google Stitch export)" />
          {design ? (
            <p className="text-body-md text-on-surface">
              <code className="rounded-sm bg-surface-container px-1.5 py-0.5 text-body-sm">{design}</code>
            </p>
          ) : (
            <p className="text-body-md text-on-surface-variant">
              No Stitch screen exists for this page. It is a design addition and will be composed from the
              existing components.
            </p>
          )}
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader title="Planned endpoints" subtitle="Documented in implementation_plan.md section 10. Not connected yet." />
          <ul className="space-y-space-xs">
            {page.endpoints.map((endpoint) => (
              <li key={endpoint}>
                <code className="rounded-sm bg-surface-container px-1.5 py-0.5 text-body-sm text-on-surface">{endpoint}</code>
              </li>
            ))}
          </ul>
        </Card>
      </div>
    </div>
  )
}
