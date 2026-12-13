import { Area, AreaChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import ChartCard from './ChartCard'
import ChartTooltip from './ChartTooltip'
import { ANIMATE_CHARTS, AXIS_TICK, CHART_COLORS, GRID_PROPS } from './chartTheme'

/**
 * Line chart, optionally with a flat translucent area fill (semester trends in the designs).
 * series: [{ key, label, color?, dashed? }]. Dashed grey series are for baseline/historical comparison.
 */
export default function LineChartCard({ title, subtitle, action, data, xKey = 'name', series, area = false, valueSuffix = '', yDomain, height }) {
  const resolved = series.map((s, i) => ({ ...s, color: s.color ?? (i === 0 ? CHART_COLORS.primary : CHART_COLORS.baseline) }))
  const legend = resolved.length > 1 ? resolved.map((s) => ({ label: s.label, color: s.color })) : undefined
  const Chart = area ? AreaChart : LineChart

  return (
    <ChartCard title={title} subtitle={subtitle} action={action} legend={legend} height={height}>
      <ResponsiveContainer width="100%" height="100%">
        <Chart data={data} margin={{ top: 8, right: 12, bottom: 0, left: 0 }}>
          <CartesianGrid {...GRID_PROPS} />
          <XAxis dataKey={xKey} tick={AXIS_TICK} axisLine={{ stroke: CHART_COLORS.grid }} tickLine={false} />
          <YAxis domain={yDomain} tick={AXIS_TICK} axisLine={false} tickLine={false} width={36} />
          <Tooltip content={<ChartTooltip valueSuffix={valueSuffix} />} />
          {resolved.map((s) =>
            area ? (
              <Area
                key={s.key}
                type="monotone"
                dataKey={s.key}
                name={s.label}
                stroke={s.color}
                strokeWidth={2}
                strokeDasharray={s.dashed ? '5 4' : undefined}
                fill={s.color}
                fillOpacity={s.dashed ? 0 : 0.08}
                isAnimationActive={ANIMATE_CHARTS}
                dot={{ r: 3, stroke: s.color, strokeWidth: 2, fill: '#FFFFFF' }}
                activeDot={{ r: 5 }}
              />
            ) : (
              <Line
                key={s.key}
                type="monotone"
                dataKey={s.key}
                name={s.label}
                stroke={s.color}
                strokeWidth={2}
                strokeDasharray={s.dashed ? '5 4' : undefined}
                isAnimationActive={ANIMATE_CHARTS}
                dot={{ r: 3, stroke: s.color, strokeWidth: 2, fill: '#FFFFFF' }}
                activeDot={{ r: 5 }}
              />
            ),
          )}
        </Chart>
      </ResponsiveContainer>
    </ChartCard>
  )
}
