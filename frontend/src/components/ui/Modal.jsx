import { useEffect, useId, useRef } from 'react'
import { createPortal } from 'react-dom'
import { cn } from '../../lib/cn'
import IconButton from './IconButton'

const SIZES = { sm: 'max-w-sm', md: 'max-w-lg', lg: 'max-w-2xl' }
const FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'

/**
 * Modal dialog: role="dialog", closes on Escape and backdrop click, keeps keyboard focus inside,
 * locks page scroll and returns focus to the opener on close.
 */
export default function Modal({ open, onClose, title, description, footer, size = 'md', children }) {
  const titleId = useId()
  const descId = useId()
  const panelRef = useRef(null)

  useEffect(() => {
    if (!open) return undefined
    const opener = document.activeElement
    const previousOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'

    const panel = panelRef.current
    const first = panel?.querySelector(FOCUSABLE)
    ;(first ?? panel)?.focus()

    function onKeyDown(event) {
      if (event.key === 'Escape') {
        event.stopPropagation()
        onClose?.()
        return
      }
      if (event.key !== 'Tab' || !panel) return
      const items = [...panel.querySelectorAll(FOCUSABLE)]
      if (items.length === 0) {
        event.preventDefault()
        return
      }
      const firstEl = items[0]
      const lastEl = items[items.length - 1]
      if (event.shiftKey && document.activeElement === firstEl) {
        event.preventDefault()
        lastEl.focus()
      } else if (!event.shiftKey && document.activeElement === lastEl) {
        event.preventDefault()
        firstEl.focus()
      }
    }
    document.addEventListener('keydown', onKeyDown)
    return () => {
      document.removeEventListener('keydown', onKeyDown)
      document.body.style.overflow = previousOverflow
      if (opener instanceof HTMLElement) opener.focus()
    }
  }, [open, onClose])

  if (!open) return null

  return createPortal(
    <div className="fixed inset-0 z-50 flex items-center justify-center p-space-md">
      <div className="absolute inset-0 bg-on-surface/30" aria-hidden="true" onClick={onClose} />
      <div
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        aria-describedby={description ? descId : undefined}
        tabIndex={-1}
        className={cn(
          'relative w-full rounded-xl border border-outline-variant bg-surface-container-lowest shadow-overlay',
          SIZES[size],
        )}
      >
        <div className="flex items-start justify-between gap-space-md border-b border-outline-variant p-space-lg">
          <div className="min-w-0">
            <h2 id={titleId} className="text-title-lg text-on-surface">
              {title}
            </h2>
            {description ? (
              <p id={descId} className="mt-space-xs text-body-sm text-on-surface-variant">
                {description}
              </p>
            ) : null}
          </div>
          <IconButton icon="close" label="Close dialog" size="sm" onClick={onClose} />
        </div>
        <div className="max-h-[60vh] overflow-y-auto p-space-lg">{children}</div>
        {footer ? <div className="flex justify-end gap-space-sm border-t border-outline-variant p-space-md">{footer}</div> : null}
      </div>
    </div>,
    document.body,
  )
}
