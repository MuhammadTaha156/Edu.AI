import { useCallback, useMemo, useRef, useState } from 'react'
import { cn } from '../../lib/cn'
import Icon from './Icon'
import IconButton from './IconButton'
import { ToastContext } from './toastContext'

const TONES = {
  success: { icon: 'check_circle', color: 'text-success' },
  info: { icon: 'info', color: 'text-primary' },
  error: { icon: 'error', color: 'text-error' },
}

export default function ToastProvider({ children, duration = 4000 }) {
  const [toasts, setToasts] = useState([])
  const counter = useRef(0)

  const dismiss = useCallback((id) => setToasts((list) => list.filter((t) => t.id !== id)), [])

  const push = useCallback(
    ({ title, message, tone = 'info' }) => {
      counter.current += 1
      const id = counter.current
      setToasts((list) => [...list, { id, title, message, tone }])
      setTimeout(() => dismiss(id), duration)
      return id
    },
    [dismiss, duration],
  )

  const value = useMemo(() => ({ push, dismiss }), [push, dismiss])

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div aria-live="polite" className="pointer-events-none fixed bottom-space-md right-space-md z-[60] flex w-full max-w-sm flex-col gap-space-sm">
        {toasts.map((t) => {
          const tone = TONES[t.tone] ?? TONES.info
          return (
            <div
              key={t.id}
              role={t.tone === 'error' ? 'alert' : 'status'}
              className="pointer-events-auto flex items-start gap-space-sm rounded-xl border border-outline-variant bg-surface-container-lowest p-space-md shadow-overlay"
            >
              <Icon name={tone.icon} size={20} className={cn('mt-0.5', tone.color)} />
              <div className="min-w-0 flex-1">
                <div className="text-label-lg text-on-surface">{t.title}</div>
                {t.message ? <div className="text-body-sm text-on-surface-variant">{t.message}</div> : null}
              </div>
              <IconButton icon="close" label="Dismiss notification" size="sm" onClick={() => dismiss(t.id)} />
            </div>
          )
        })}
      </div>
    </ToastContext.Provider>
  )
}
