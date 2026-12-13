import { CHART_COLORS } from './chartTheme'

/**
 * Ring gauge for a single score, as the "72 / 100 Expected Marks" ring on the prediction screen.
 * Drawn in SVG (no chart library needed). Exposes the value as text for assistive technology.
 */
export default function ScoreRing({ value, max = 100, label = 'Expected Marks', size = 176, stroke = 14, color = CHART_COLORS.primary }) {
  const radius = (size - stroke) / 2
  const circumference = 2 * Math.PI * radius
  const ratio = max > 0 ? Math.min(1, Math.max(0, value / max)) : 0
  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }} role="img" aria-label={`${label}: ${value} out of ${max}`}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={radius} fill="none" stroke={CHART_COLORS.track} strokeWidth={stroke} />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={circumference * (1 - ratio)}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <div className="tabular text-on-surface">
          <span className="text-headline-lg">{value}</span>
          <span className="text-body-md text-on-surface-variant">/{max}</span>
        </div>
        <span className="text-body-sm text-on-surface-variant">{label}</span>
      </div>
    </div>
  )
}
