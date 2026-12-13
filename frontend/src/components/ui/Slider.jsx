import { useId } from 'react'

/**
 * Range slider with a linked number box and unit, as on the Stitch prediction screen
 * ("Attendance Percentage" slider next to a numeric field).
 */
export default function Slider({ label, value, onChange, min = 0, max = 100, step = 1, unit = '%', id }) {
  const autoId = useId()
  const baseId = id ?? autoId
  const clamp = (n) => Math.min(max, Math.max(min, Number.isNaN(n) ? min : n))
  return (
    <div className="space-y-space-sm">
      <div className="flex items-center justify-between gap-space-md">
        <label htmlFor={`${baseId}-range`} className="text-label-md text-on-surface">
          {label}
        </label>
        <div className="flex items-center gap-space-xs">
          <input
            aria-label={`${label} value`}
            type="number"
            inputMode="decimal"
            min={min}
            max={max}
            step={step}
            value={value}
            onChange={(e) => onChange(clamp(Number(e.target.value)))}
            className="tabular h-9 w-16 rounded-lg border border-outline-variant bg-surface-container-lowest px-space-sm text-center text-body-md focus:border-primary-container focus:ring-2 focus:ring-primary-container/20 focus:outline-none"
          />
          {unit ? <span className="text-body-sm text-on-surface-variant">{unit}</span> : null}
        </div>
      </div>
      <input
        id={`${baseId}-range`}
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(clamp(Number(e.target.value)))}
        className="h-2 w-full cursor-pointer accent-primary-container"
      />
    </div>
  )
}
