import { Link } from 'react-router-dom'

/** "Home / Students" trail shown above the page title in the top bar (Stitch pattern). */
export default function Breadcrumbs({ items }) {
  return (
    <nav aria-label="Breadcrumb" className="truncate text-label-sm text-on-surface-variant">
      <ol className="flex items-center gap-1">
        {items.map((item, index) => {
          const last = index === items.length - 1
          return (
            <li key={item.label} className="flex items-center gap-1">
              {index > 0 ? <span aria-hidden="true">/</span> : null}
              {last || !item.to ? (
                <span aria-current={last ? 'page' : undefined}>{item.label}</span>
              ) : (
                <Link to={item.to} className="hover:text-on-surface hover:underline">
                  {item.label}
                </Link>
              )}
            </li>
          )
        })}
      </ol>
    </nav>
  )
}
