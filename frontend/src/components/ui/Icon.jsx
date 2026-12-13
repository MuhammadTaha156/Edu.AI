import { icons } from '../../lib/icons'

/**
 * Renders an icon by its Material Symbols name from the Stitch export (see lib/icons.js).
 * Decorative by default; pass `label` to expose it to assistive technology.
 */
export default function Icon({ name, size = 20, className = '', label, strokeWidth = 1.5 }) {
  const Glyph = icons[name]
  if (!Glyph) return null
  const a11y = label ? { role: 'img', 'aria-label': label } : { 'aria-hidden': true }
  return <Glyph size={size} strokeWidth={strokeWidth} className={`shrink-0 ${className}`} {...a11y} />
}
