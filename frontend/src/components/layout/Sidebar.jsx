import { NavLink } from 'react-router-dom'
import { cn } from '../../lib/cn'
import Icon from '../ui/Icon'
import IconButton from '../ui/IconButton'

/**
 * Left navigation (Stitch "SideNavBar"): 240 px expanded, 64 px collapsed on desktop (>= 1024 px),
 * off-canvas drawer below that. Active item: indigo text, 2 px left border, tinted background.
 * When collapsed, labels stay in the DOM as screen-reader text and as a tooltip title.
 */
export default function Sidebar({ items, collapsed, onToggleCollapse, mobileOpen, onCloseMobile, footer }) {
  return (
    <>
      {mobileOpen ? (
        <div className="fixed inset-0 z-30 bg-on-surface/30 lg:hidden" aria-hidden="true" onClick={onCloseMobile} />
      ) : null}
      <aside
        id="app-sidebar"
        aria-label="Sidebar"
        className={cn(
          'fixed inset-y-0 left-0 z-40 flex h-screen w-60 shrink-0 flex-col justify-between border-r border-outline-variant bg-surface-container-lowest px-space-sm py-space-md transition-all duration-200',
          'lg:sticky lg:top-0 lg:z-30 lg:translate-x-0',
          mobileOpen ? 'translate-x-0' : '-translate-x-full',
          collapsed && 'lg:w-16',
        )}
      >
        <div className="min-h-0">
          <div className={cn('mb-space-sm flex items-center justify-between px-space-sm pb-space-md', collapsed && 'lg:justify-center lg:px-0')}>
            <div className="flex min-w-0 items-center gap-space-sm">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-primary-container text-on-primary">
                <Icon name="school" size={18} />
              </div>
              <div className={cn('min-w-0', collapsed && 'lg:hidden')}>
                <div className="truncate text-headline-sm text-on-surface">Edu.AI</div>
                <div className="truncate text-label-sm text-on-surface-variant">Academic Analytics</div>
              </div>
            </div>
            <IconButton
              icon={collapsed ? 'dock_to_left' : 'dock_to_right'}
              label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
              size="sm"
              onClick={onToggleCollapse}
              aria-expanded={!collapsed}
              aria-controls="app-sidebar"
              className={cn('hidden lg:inline-flex', collapsed && 'lg:hidden')}
            />
          </div>

          {collapsed ? (
            <div className="mb-space-sm hidden justify-center lg:flex">
              <IconButton icon="dock_to_left" label="Expand sidebar" size="sm" onClick={onToggleCollapse} aria-expanded={false} aria-controls="app-sidebar" />
            </div>
          ) : null}

          <nav aria-label="Primary" className="max-h-[calc(100vh-190px)] space-y-0.5 overflow-y-auto pr-0.5">
            {items.map((item) => (
              <NavLink
                key={item.key}
                to={item.path}
                end={item.path === '/dashboard'}
                title={collapsed ? item.label : undefined}
                onClick={onCloseMobile}
                className={({ isActive }) =>
                  cn(
                    'flex items-center gap-space-sm px-space-sm py-2 text-label-lg transition-colors duration-150',
                    collapsed && 'lg:justify-center lg:px-0',
                    isActive
                      ? 'rounded-r-lg border-l-2 border-primary bg-surface-container-low/60 font-semibold text-primary'
                      : 'rounded-lg text-on-surface-variant hover:bg-surface-container-low hover:text-on-surface',
                  )
                }
              >
                <Icon name={item.icon} size={20} />
                <span className={cn('truncate', collapsed && 'lg:sr-only')}>{item.label}</span>
              </NavLink>
            ))}
          </nav>
        </div>

        {footer ? <div className="border-t border-outline-variant/60 px-space-sm pt-space-sm">{footer}</div> : null}
      </aside>
    </>
  )
}
