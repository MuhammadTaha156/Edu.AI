/**
 * In-page header: optional description on the left and actions (buttons) on the right.
 * The page title itself lives in the top bar, as in the Stitch screens.
 */
export default function PageHeader({ description, actions, children }) {
  if (!description && !actions && !children) return null
  return (
    <div className="mb-space-lg flex flex-wrap items-start justify-between gap-space-md">
      <div className="min-w-0 max-w-2xl">
        {description ? <p className="text-body-md text-on-surface-variant">{description}</p> : null}
        {children}
      </div>
      {actions ? <div className="flex flex-wrap items-center gap-space-sm">{actions}</div> : null}
    </div>
  )
}
