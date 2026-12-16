import { SimpleBarChart } from './charts.jsx'
import { Stat, StatGrid } from './TopicCard.jsx'
import { formatMoney, formatNumber, formatPercent } from '../../utils/format.js'

const number = (value, digits = 2) =>
  value === null || value === undefined
    ? '—'
    : Number(value).toLocaleString('en-GB', {
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
      })

/** Short caption under a chart. */
export function Caption({ text }) {
  if (!text) return null
  return <p className="text-sm text-slate-500">{text}</p>
}

/* 1. Median ------------------------------------------------------------- */
export function MedianView({ topic }) {
  const c = topic.calculation
  return (
    <>
      <StatGrid>
        <Stat label="Median order value" value={formatMoney(c.median_order_value)} />
        <Stat label="Average order value" value={formatMoney(c.mean_order_value)} />
        <Stat label="Orders" value={formatNumber(c.orders)} />
      </StatGrid>
      <SimpleBarChart data={topic.chart.data} xKey="label" yKey="value" />
      <Caption text={topic.chart.note} />
    </>
  )
}

/* 2. Mode --------------------------------------------------------------- */
export function ModeView({ topic }) {
  const c = topic.calculation
  return (
    <>
      <StatGrid>
        <Stat label="Most common order value" value={formatMoney(c.mode_order_value)} />
        <Stat
          label="Most common items per order"
          value={formatNumber(c.mode_items_per_order)}
        />
        <Stat label="Busiest month" value={c.most_common_month} />
        <Stat label="Orders" value={formatNumber(c.orders)} />
      </StatGrid>
      <SimpleBarChart data={topic.chart.data} xKey="label" yKey="value" />
      <Caption text={topic.chart.note} />
    </>
  )
}

/* 3 and 4. Variance and standard deviation ------------------------------ */
export function SpreadView({ topic, field }) {
  const c = topic.calculation
  return (
    <>
      <StatGrid>
        <Stat label="Variance" value={number(c.variance, 0)} />
        <Stat label="Standard deviation" value={formatMoney(c.std_dev)} />
        <Stat label="Customers" value={formatNumber(c.customers)} />
      </StatGrid>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[480px] text-left text-sm">
          <thead>
            <tr className="border-b border-slate-200 text-xs uppercase tracking-wide text-slate-500">
              <th className="py-2 pr-4 font-semibold">Group</th>
              <th className="px-4 py-2 font-semibold">Customers</th>
              <th className="px-4 py-2 font-semibold">Average spend</th>
              <th className="px-4 py-2 font-semibold">Variance</th>
              <th className="py-2 pl-4 font-semibold">Standard deviation</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {topic.chart.data.map((row) => (
              <tr key={row.group}>
                <td className="py-2 pr-4 font-medium text-slate-700">{row.group}</td>
                <td className="px-4 py-2 text-slate-600">{formatNumber(row.customers)}</td>
                <td className="px-4 py-2 text-slate-600">{formatMoney(row.average)}</td>
                <td className="px-4 py-2 text-slate-600">{number(row.variance, 0)}</td>
                <td className="py-2 pl-4 text-slate-600">{formatMoney(row.std_dev)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <SimpleBarChart
        data={topic.chart.data}
        xKey="group"
        yKey={field}
        yFormat={field === 'std_dev' ? formatMoney : (value) => number(value, 0)}
        color={field === 'std_dev' ? '#0ea5e9' : '#4f46e5'}
      />
    </>
  )
}

/* 5. Quartiles ---------------------------------------------------------- */
export function QuartilesView({ topic }) {
  const c = topic.calculation
  const box = topic.chart.data
  const span = box.max - box.min || 1
  const position = (value) => ((value - box.min) / span) * 100

  return (
    <>
      <StatGrid>
        <Stat label="Q1 (bottom quarter)" value={formatMoney(c.q1)} />
        <Stat label="Q2 (median)" value={formatMoney(c.q2)} />
        <Stat label="Q3 (top quarter)" value={formatMoney(c.q3)} />
        <Stat label="IQR" value={formatMoney(c.iqr)} />
      </StatGrid>

      {/* Box plot drawn with plain elements */}
      <div className="pt-6">
        <div className="relative h-10">
          <div className="absolute top-4 h-0.5 w-full bg-slate-300" />
          <div
            className="absolute top-2 h-6 rounded bg-accent-500/80"
            style={{
              left: `${position(box.q1)}%`,
              width: `${Math.max(position(box.q3) - position(box.q1), 2)}%`,
            }}
          />
          <div
            className="absolute top-1.5 h-7 w-0.5 bg-accent-900"
            style={{ left: `${position(box.median)}%` }}
          />
        </div>
        <div className="mt-2 flex justify-between text-xs text-slate-500">
          <span>{formatMoney(box.min)}</span>
          <span>{formatMoney(box.max)}</span>
        </div>
      </div>

      <StatGrid>
        <Stat label="Lowest usual spend" value={formatMoney(box.min)} />
        <Stat label="Highest usual spend" value={formatMoney(box.max)} />
        <Stat label="Unusually big spenders" value={formatNumber(c.outliers)} />
        <Stat label="Customers" value={formatNumber(c.customers)} />
      </StatGrid>
    </>
  )
}

/* 6. Stem and leaf ------------------------------------------------------ */
export function StemLeafView({ topic }) {
  return (
    <>
      <div className="overflow-x-auto rounded-xl bg-slate-50 p-4">
        <pre className="font-mono text-sm leading-relaxed text-slate-700">
          {topic.chart.data
            .map((row) => `${String(row.stem).padStart(4, ' ')} | ${row.leaves}`)
            .join('\n')}
        </pre>
      </div>
      <StatGrid>
        <Stat label="Values shown" value={formatNumber(topic.calculation.count)} />
        <Stat label="Smallest" value={formatMoney(topic.calculation.smallest)} />
        <Stat label="Largest" value={formatMoney(topic.calculation.largest)} />
      </StatGrid>
      <Caption text="Stem = tens, leaf = units. Read each row as the full order values." />
    </>
  )
}

/* 7. Probability distribution ------------------------------------------- */
export function ProbabilityDistributionView({ topic }) {
  const c = topic.calculation
  return (
    <>
      <StatGrid>
        <Stat label="Customers" value={formatNumber(c.customers)} />
        <Stat label="Most common orders" value={formatNumber(c.most_common_invoices)} />
        <Stat label="Average orders" value={number(c.average_invoices, 1)} />
        <Stat label="Most orders by one customer" value={formatNumber(c.max_invoices)} />
      </StatGrid>
      <SimpleBarChart
        data={topic.chart.data}
        xKey="invoices"
        yKey="probability"
        yFormat={(value) => formatPercent(Number(value) * 100, 1)}
      />
      <Caption text={topic.chart.note} />
    </>
  )
}


