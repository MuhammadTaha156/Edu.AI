import { useId } from 'react'

/** CSS tooltip shown on hover and keyboard focus. Wrap a single focusable child. */
export default function Tooltip({ content, children, side = 'top' }) {
  const id = useId()
  const position = side === 'bottom' ? 'top-full mt-1.5' : 'bottom-full mb-1.5'
  return (
    <span className="group relative inline-flex" aria-describedby={id}>
      {children}
      <span
        id={id}
        role="tooltip"
        className={`pointer-events-none invisible absolute left-1/2 z-40 w-max max-w-56 -translate-x-1/2 rounded-lg border border-outline-variant bg-surface-container-lowest px-space-sm py-1 text-label-md text-on-surface opacity-0 shadow-overlay transition-opacity group-focus-within:visible group-focus-within:opacity-100 group-hover:visible group-hover:opacity-100 ${position}`}
      >
        {content}
      </span>
    </span>
  )
}
