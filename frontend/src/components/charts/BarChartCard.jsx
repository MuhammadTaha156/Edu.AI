import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import ChartCard from './ChartCard'
import ChartTooltip from './ChartTooltip'
import { ANIMATE_CHARTS, AXIS_TICK, CHART_COLORS, GRID_PROPS } from './chartTheme'

/**
 * Bar chart: single, grouped or horizontal.
 * series: [{ key, label, color? }]. For a single series, `colorBy(row)` can colour each bar
 * (for example the performance distribution or risk-stratified bars).
 * layout="horizontal" draws horizontal bars (department-wise performance).
 */
export default function BarChartCard({
  title,
  subtitle,
  action,
  data,
  xKey = 'name',
  series,
  layout = 'vertical',
  colorBy,
  valueSuffix = '',
  yDomain,
  height,
  showLegend,
}) {
  const horizontal = layout === 'horizontal'
  const resolved = series.map((s, i) => ({ ...s, color: s.color ?? (i === 0 ? CHART_COLORS.primary : CHART_COLORS.baselineLight) }))
  const legend = (showLegend ?? resolved.length > 1) ? resolved.map((s) => ({ label: s.label, color: s.color })) : undefined

  return (
    <ChartCard title={title} subtitle={subtitle} action={action} legend={legend} height={height}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout={horizontal ? 'vertical' : 'horizontal'} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
          <CartesianGrid {...GRID_PROPS} vertical={horizontal} horizontal={!horizontal} />
          {horizontal ? (
            <>
              <XAxis type="number" domain={yDomain} tick={AXIS_TICK} axisLine={false} tickLine={false} />
              <YAxis type="category" dataKey={xKey} tick={AXIS_TICK} axisLine={false} tickLine={false} width={110} />
            </>
          ) : (
            <>
              <XAxis dataKey={xKey} tick={AXIS_TICK} axisLine={{ stroke: CHART_COLORS.grid }} tickLine={false} />
              <YAxis domain={yDomain} tick={AXIS_TICK} axisLine={false} tickLine={false} width={36} />
            </>
          )}
          <Tooltip cursor={{ fill: 'rgba(79,70,229,0.06)' }} content={<ChartTooltip valueSuffix={valueSuffix} />} />
          {resolved.map((s) => (
            <Bar
              key={s.key}
              dataKey={s.key}
              name={s.label}
              fill={s.color}
              isAnimationActive={ANIMATE_CHARTS}
              radius={horizontal ? [0, 4, 4, 0] : [4, 4, 0, 0]}
              maxBarSize={resolved.length > 1 ? 28 : 44}
            >
              {colorBy && resolved.length === 1 ? data.map((row, i) => <Cell key={i} fill={colorBy(row)} />) : null}
            </Bar>
          ))}
        </BarChart>
      </ResponsiveContainer>
    </ChartCard>
  )
}
