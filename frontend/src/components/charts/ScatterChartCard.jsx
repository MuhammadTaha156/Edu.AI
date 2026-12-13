import { CartesianGrid, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis } from 'recharts'
import ChartCard from './ChartCard'
import ChartTooltip from './ChartTooltip'
import { ANIMATE_CHARTS, AXIS_TICK, CHART_COLORS, GRID_PROPS } from './chartTheme'

/**
 * Scatter plot for "Attendance vs Performance". `groups` is [{ key, label, color, data: [{x, y, name?}] }]
 * so points can be coloured by risk level.
 */
export default function ScatterChartCard({ title, subtitle, action, groups, xLabel, yLabel, xDomain, yDomain, valueSuffix = '%', height }) {
  const legend = groups.map((g) => ({ label: g.label, color: g.color }))
  return (
    <ChartCard title={title} subtitle={subtitle} action={action} legend={legend} height={height}>
      <ResponsiveContainer width="100%" height="100%">
        <ScatterChart margin={{ top: 8, right: 12, bottom: 16, left: 0 }}>
          <CartesianGrid {...GRID_PROPS} vertical />
          <XAxis
            type="number"
            dataKey="x"
            name={xLabel}
            domain={xDomain}
            tick={AXIS_TICK}
            axisLine={{ stroke: CHART_COLORS.grid }}
            tickLine={false}
            label={{ value: xLabel, position: 'insideBottom', offset: -8, fill: CHART_COLORS.axis, fontSize: 12 }}
          />
          <YAxis type="number" dataKey="y" name={yLabel} domain={yDomain} tick={AXIS_TICK} axisLine={false} tickLine={false} width={36} />
          <Tooltip cursor={{ strokeDasharray: '3 3', stroke: CHART_COLORS.baseline }} content={<ChartTooltip valueSuffix={valueSuffix} />} />
          {groups.map((g) => (
            <Scatter key={g.key} name={g.label} data={g.data} fill={g.color} fillOpacity={0.85} isAnimationActive={ANIMATE_CHARTS} />
          ))}
        </ScatterChart>
      </ResponsiveContainer>
    </ChartCard>
  )
}
