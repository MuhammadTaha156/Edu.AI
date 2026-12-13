import { useRef } from 'react'
import { cn } from '../../lib/cn'
import { panelId, tabId } from './tabIds'

/**
 * Accessible tab list (role="tablist"), controlled by `value`.
 * Left/Right/Home/End move between tabs. Use <TabPanel> for the content.
 * variant "underline" matches the Stitch sign-in tabs and the student-profile tabs,
 * variant "pill" matches the At-Risk filter tabs.
 * `tabs` is [{ id, label, count? }].
 */
export default function Tabs({ tabs, value, onChange, idPrefix = 'tabs', variant = 'underline', label, className = '' }) {
  const refs = useRef({})

  function onKeyDown(event, index) {
    const keys = { ArrowRight: 1, ArrowLeft: -1 }
    let next = null
    if (event.key in keys) next = (index + keys[event.key] + tabs.length) % tabs.length
    if (event.key === 'Home') next = 0
    if (event.key === 'End') next = tabs.length - 1
    if (next === null) return
    event.preventDefault()
    const target = tabs[next]
    onChange(target.id)
    refs.current[target.id]?.focus()
  }

  return (
    <div
      role="tablist"
      aria-label={label}
      className={cn(
        variant === 'underline' ? 'flex border-b border-outline-variant' : 'inline-flex gap-space-xs rounded-lg bg-surface-container p-0.5',
        className,
      )}
    >
      {tabs.map((tab, index) => {
        const selected = tab.id === value
        return (
          <button
            key={tab.id}
            ref={(el) => {
              refs.current[tab.id] = el
            }}
            id={tabId(idPrefix, tab.id)}
            type="button"
            role="tab"
            aria-selected={selected}
            aria-controls={panelId(idPrefix, tab.id)}
            tabIndex={selected ? 0 : -1}
            onClick={() => onChange(tab.id)}
            onKeyDown={(e) => onKeyDown(e, index)}
            className={cn(
              'text-label-lg transition-colors duration-150',
              variant === 'underline'
                ? cn(
                    'flex-1 border-b-2 pb-space-sm text-center',
                    selected
                      ? 'border-primary-container text-primary'
                      : 'border-transparent text-on-surface-variant hover:text-on-surface',
                  )
                : cn(
                    'rounded-lg px-space-md py-1.5',
                    selected
                      ? 'bg-surface-container-lowest text-on-surface shadow-card'
                      : 'text-on-surface-variant hover:text-on-surface',
                  ),
            )}
          >
            {tab.label}
            {tab.count !== undefined ? <span className="tabular ml-1 text-on-surface-variant">({tab.count})</span> : null}
          </button>
        )
      })}
    </div>
  )
}

export function TabPanel({ idPrefix = 'tabs', tab, active, children, className = '' }) {
  if (!active) return null
  return (
    <div role="tabpanel" id={panelId(idPrefix, tab)} aria-labelledby={tabId(idPrefix, tab)} className={className}>
      {children}
    </div>
  )
}
