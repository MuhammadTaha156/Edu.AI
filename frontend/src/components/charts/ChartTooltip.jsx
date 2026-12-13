/** White tooltip card with a 1 px border and soft shadow (DESIGN.md). Works for Recharts `content`. */
export default function ChartTooltip({ active, payload, label, valueSuffix = '', labelFormatter, valueFormatter }) {
  if (!active || !payload || payload.length === 0) return null
  const heading = labelFormatter ? labelFormatter(label, payload) : (label ?? payload[0]?.payload?.name)
  return (
    <div className="rounded-lg border border-outline-variant bg-surface-container-lowest px-space-sm py-space-xs text-body-sm shadow-overlay">
      {heading !== undefined && heading !== null && heading !== '' ? (
        <div className="mb-1 text-label-md text-on-surface-variant">{heading}</div>
      ) : null}
      {payload.map((item) => (
        <div key={`${item.dataKey}-${item.name}`} className="flex items-center gap-space-sm">
          <span aria-hidden="true" className="h-2 w-2 rounded-full" style={{ backgroundColor: item.color || item.payload?.fill }} />
          <span className="text-on-surface-variant">{item.name}</span>
          <span className="tabular ml-auto pl-space-sm font-medium text-on-surface">
            {valueFormatter ? valueFormatter(item.value, item) : `${item.value}${valueSuffix}`}
          </span>
        </div>
      ))}
    </div>
  )
}
