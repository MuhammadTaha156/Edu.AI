/**
 * Chart styling from DESIGN.md "Data Visualization": flat charts, 1 px dashed #E2E8F0 gridlines,
 * #64748B axis labels, primary series #4F46E5, semantic colours for risk-stratified series,
 * #94A3B8 / #CBD5E1 for baseline and historical comparison. Recharts needs literal colour values.
 */
export const CHART_COLORS = Object.freeze({
  primary: '#4F46E5',
  primaryDark: '#3730A3',
  success: '#16A34A',
  warning: '#D97706',
  danger: '#DC2626',
  baseline: '#94A3B8',
  baselineLight: '#CBD5E1',
  grid: '#E2E8F0',
  axis: '#64748B',
  track: '#EAEDFF',
})

export const AXIS_TICK = { fill: CHART_COLORS.axis, fontSize: 12 }

export const GRID_PROPS = {
  strokeDasharray: '3 3',
  stroke: CHART_COLORS.grid,
  vertical: false,
}

export const DEFAULT_HEIGHT = 280

/** Entry animations are skipped for users who ask for reduced motion (accessibility). */
export const ANIMATE_CHARTS =
  typeof window !== 'undefined' && typeof window.matchMedia === 'function'
    ? !window.matchMedia('(prefers-reduced-motion: reduce)').matches
    : false
