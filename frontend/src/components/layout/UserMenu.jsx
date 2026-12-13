import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { ROLE_LABELS, ROLES } from '../../lib/constants'
import Avatar from '../ui/Avatar'
import Icon from '../ui/Icon'

/** Avatar + name + role with a dropdown: Profile Settings, Institution Preferences (admin), Sign Out. */
export default function UserMenu({ user, onSignOut }) {
  const [open, setOpen] = useState(false)
  const ref = useRef(null)

  useEffect(() => {
    if (!open) return undefined
    const onPointer = (e) => {
      if (ref.current && !ref.current.contains(e.target)) setOpen(false)
    }
    const onKey = (e) => {
      if (e.key === 'Escape') setOpen(false)
    }
    document.addEventListener('mousedown', onPointer)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onPointer)
      document.removeEventListener('keydown', onKey)
    }
  }, [open])

  const itemClass = 'flex w-full items-center gap-space-sm rounded-lg px-space-sm py-2 text-left text-body-md text-on-surface hover:bg-surface-container-low'

  return (
    <div ref={ref} className="relative">
      <button
        type="button"
        aria-haspopup="menu"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
        className="flex items-center gap-space-sm rounded-lg py-1 pl-1 pr-space-sm hover:bg-surface-container-low"
      >
        <Avatar name={user.fullName} />
        <span className="hidden min-w-0 text-left md:block">
          <span className="block max-w-36 truncate text-label-lg text-on-surface">{user.fullName}</span>
          <span className="block text-label-sm text-on-surface-variant">{ROLE_LABELS[user.role]}</span>
        </span>
        <Icon name="expand_more" size={18} className="text-on-surface-variant" />
      </button>
      {open ? (
        <div
          role="menu"
          aria-label="Account"
          className="absolute right-0 top-full z-50 mt-1 w-60 rounded-xl border border-outline-variant bg-surface-container-lowest p-space-xs shadow-overlay"
        >
          <Link role="menuitem" to="/profile" onClick={() => setOpen(false)} className={itemClass}>
            <Icon name="person" size={18} className="text-on-surface-variant" />
            Profile Settings
          </Link>
          {user.role === ROLES.STUDENT ? (
            <Link role="menuitem" to="/my-record" onClick={() => setOpen(false)} className={itemClass}>
              <Icon name="school" size={18} className="text-on-surface-variant" />
              My Academic Record
            </Link>
          ) : null}
          {user.role === ROLES.ADMIN ? (
            <Link role="menuitem" to="/settings" onClick={() => setOpen(false)} className={itemClass}>
              <Icon name="settings" size={18} className="text-on-surface-variant" />
              Institution Preferences
            </Link>
          ) : null}
          <div className="my-space-xs border-t border-outline-variant" />
          <button
            type="button"
            role="menuitem"
            onClick={() => {
              setOpen(false)
              onSignOut()
            }}
            className={itemClass}
          >
            <Icon name="logout" size={18} className="text-on-surface-variant" />
            Sign Out
          </button>
        </div>
      ) : null}
    </div>
  )
}
