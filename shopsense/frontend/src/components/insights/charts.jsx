import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from 'recharts'
import { compactNumber, formatMoney, formatNumber } from '../../utils/format.js'

const AXIS = { fontSize: 12, fill: '#64748b' }
const TOOLTIP = { borderRadius: 12, borderColor: '#e2e8f0', fontSize: 13 }

/** Simple bar chart used by most topics. */
export function SimpleBarChart({ data, xKey, yKey, yFormat = formatNumber, color = '#4f46e5' }) {
  return (
    <div className="h-64">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
          <XAxis dataKey={xKey} tick={AXIS} axisLine={false} tickLine={false} interval={0} />
          <YAxis tickFormatter={compactNumber} tick={AXIS} axisLine={false} tickLine={false} width={52} />
          <Tooltip formatter={(value) => [yFormat(value), '']} contentStyle={TOOLTIP} />
          <Bar dataKey={yKey} fill={color} radius={[6, 6, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

/** Observed bars with a fitted line on top (Poisson, uniform). */
export function ObservedVsExpectedChart({ data, xKey, barKey, lineKey, yFormat = formatNumber }) {
  return (
    <div className="h-72">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
          <XAxis dataKey={xKey} tick={AXIS} axisLine={false} tickLine={false} />
          <YAxis tickFormatter={compactNumber} tick={AXIS} axisLine={false} tickLine={false} width={52} />
          <Tooltip formatter={(value, name) => [yFormat(value), name]} contentStyle={TOOLTIP} />
          <Bar dataKey={barKey} name="Observed" fill="#4f46e5" radius={[6, 6, 0, 0]} />
          <Line type="monotone" dataKey={lineKey} name="Expected" stroke="#f59e0b" strokeWidth={2} dot={false} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

/** Scatter plot with an optional fitted straight line (linear regression). */
export function ScatterWithLine({ data, line, xKey, yKey, xLabel, yLabel, yFormat = formatMoney }) {
  return (
    <div className="h-72">
      <ResponsiveContainer width="100%" height="100%">
        <ScatterChart margin={{ top: 10, right: 16, left: 0, bottom: 10 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis type="number" dataKey={xKey} name={xLabel} tick={AXIS} axisLine={false} tickLine={false} />
          <YAxis
            type="number"
            dataKey={yKey}
            name={yLabel}
            tickFormatter={compactNumber}
            tick={AXIS}
            axisLine={false}
            tickLine={false}
            width={52}
          />
          <ZAxis range={[36, 36]} />
          <Tooltip
            cursor={{ strokeDasharray: '3 3' }}
            formatter={(value, name) => [yFormat(value), name]}
            contentStyle={TOOLTIP}
          />
          <Scatter name="Customers" data={data} fill="#4f46e5" fillOpacity={0.6} />
          {line && (
            <Line
              type="linear"
              data={line}
              dataKey={yKey}
              stroke="#f59e0b"
              strokeWidth={2}
              dot={false}
              isAnimationActive={false}
            />
          )}
        </ScatterChart>
      </ResponsiveContainer>
    </div>
  )
}

/** Histogram drawn from bins and counts (central limit theorem). */
export function Histogram({ histogram, color = '#4f46e5' }) {
  const data = histogram.counts.map((count, index) => ({
    bin: `${Math.round(histogram.bins[index])}`,
    count,
  }))

  return (
    <div className="h-56">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
          <XAxis dataKey="bin" tick={AXIS} axisLine={false} tickLine={false} minTickGap={18} />
          <YAxis tickFormatter={compactNumber} tick={AXIS} axisLine={false} tickLine={false} width={46} />
          <Tooltip
            formatter={(value) => [formatNumber(value), 'Count']}
            labelFormatter={(label) => `Around ${label}`}
            contentStyle={TOOLTIP}
          />
          <Bar dataKey="count" fill={color} radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

/** A smooth curve over a set of points (binomial distribution). */
export function ProbabilityCurve({ data, xKey = 'k', yKey = 'probability' }) {
  return (
    <div className="h-64">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
          <XAxis dataKey={xKey} tick={AXIS} axisLine={false} tickLine={false} />
          <YAxis tick={AXIS} axisLine={false} tickLine={false} width={52} />
          <Tooltip
            formatter={(value) => [`${(Number(value) * 100).toFixed(2)}%`, 'Chance']}
            contentStyle={TOOLTIP}
          />
          <Line type="monotone" dataKey={yKey} stroke="#4f46e5" strokeWidth={2} dot={false} />
          <ReferenceLine y={0} stroke="#cbd5e1" />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
