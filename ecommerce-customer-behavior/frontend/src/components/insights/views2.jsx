import { useState } from 'react'
import { Histogram, ScatterWithLine } from './charts.jsx'
import { Stat, StatGrid } from './TopicCard.jsx'
import { Caption } from './views1.jsx'
import { formatMoney, formatNumber, formatPercent } from '../../utils/format.js'

const number = (value, digits = 2) =>
  value === null || value === undefined
    ? '—'
    : Number(value).toLocaleString('en-GB', {
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
      })

/* 9. Poisson ------------------------------------------------------------ */
export function PoissonView({ topic }) {
  const c = topic.calculation
  return (
    <>
      <StatGrid>
        <Stat label="Average orders per hour" value={number(c.lambda, 3)} />
        <Stat label="Hours observed" value={formatNumber(c.hours)} />
        <Stat label="Spread (variance)" value={number(c.variance, 3)} />
      </StatGrid>
      <PoissonBars data={topic.chart.data} />
      <p className="text-sm text-slate-500">
        Bars are the hours that actually happened; the amber line is the fitted curve.
      </p>
      <Caption text={topic.chart.note} />
    </>
  )
}

function PoissonBars({ data }) {
  const max = Math.max(...data.map((row) => Math.max(row.observed, row.expected)), 1)
  return (
    <div className="flex h-56 items-end gap-1 overflow-x-auto">
      {data.map((row) => (
        <div key={row.k} className="flex min-w-[28px] flex-1 flex-col items-center">
          <div className="relative flex h-44 w-full items-end justify-center">
            <div
              className="w-full rounded-t bg-accent-500"
              style={{ height: `${(row.observed / max) * 100}%` }}
              title={`${row.observed} hours with ${row.k} orders`}
            />
            <div
              className="absolute left-0 right-0 border-t-2 border-amber-500"
              style={{ bottom: `${(row.expected / max) * 100}%` }}
              title={`Expected: ${row.expected}`}
            />
          </div>
          <span className="mt-1 text-[11px] text-slate-500">{row.k}</span>
        </div>
      ))}
    </div>
  )
}

/* 10. Uniform ----------------------------------------------------------- */
export function UniformView({ topic }) {
  const c = topic.calculation
  return (
    <>
      <StatGrid>
        <Stat label="Hours compared" value={formatNumber(c.hours)} />
        <Stat label="Orders counted" value={formatNumber(c.orders)} />
        <Stat label="Expected per hour if even" value={number(c.expected_per_hour, 1)} />
        <Stat label="Result" value={c.is_uniform ? 'Even spread' : 'Not even'} />
      </StatGrid>
      <UniformBars data={topic.chart.data} />
      <Caption text={topic.chart.note} />
    </>
  )
}

function UniformBars({ data }) {
  const max = Math.max(...data.map((row) => row.observed), 1)
  return (
    <div className="flex h-56 items-end gap-1">
      {data.map((row) => (
        <div key={row.hour} className="flex flex-1 flex-col items-center">
          <div className="flex h-44 w-full items-end">
            <div
              className="w-full rounded-t bg-accent-500"
              style={{ height: `${(row.observed / max) * 100}%` }}
              title={`${String(row.hour).padStart(2, '0')}:00 — ${row.observed} orders`}
            />
          </div>
          <span className="mt-1 text-[10px] text-slate-500">{row.hour}</span>
        </div>
      ))}
    </div>
  )
}

/* 11. Bayes ------------------------------------------------------------- */
export function BayesView({ topic }) {
  const c = topic.calculation
  const rows = [
    { label: 'Returning visitor', ...c.returning_visitor },
    { label: 'High-value pages', ...c.high_value_pages },
  ]
  return (
    <>
      <StatGrid>
        <Stat label="Starting chance of buying" value={formatPercent(c.p_buy * 100)} />
        <Stat label="Share of returning visitors" value={formatPercent(c.p_returning * 100)} />
        <Stat label="High-value page cut-off" value={number(c.page_value_threshold, 2)} />
      </StatGrid>

      <div className="space-y-3">
        {rows.map((row) => (
          <div key={row.label} className="rounded-xl bg-slate-50 p-4">
            <p className="text-sm font-semibold text-slate-800">{row.label}</p>
            <p className="mt-1 text-sm text-slate-600">
              Before: {formatPercent(row.prior * 100)} → After:{' '}
              {formatPercent(row.posterior * 100)}
            </p>
            <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-200">
              <div
                className="h-full rounded-full bg-accent-500"
                style={{ width: `${Math.min(row.posterior * 100, 100)}%` }}
              />
            </div>
          </div>
        ))}
      </div>
    </>
  )
}

/* 12. Linear regression -------------------------------------------------- */
export function LinearRegressionView({ topic }) {
  const c = topic.calculation
  return (
    <>
      <StatGrid>
        <Stat label="Extra spend per extra order" value={formatMoney(c.slope)} />
        <Stat label="Starting point" value={formatMoney(c.intercept)} />
        <Stat label="Share of spend explained" value={formatPercent(c.r_squared * 100, 0)} />
        <Stat label="Customers" value={formatNumber(c.customers)} />
      </StatGrid>
      <ScatterWithLine
        data={topic.chart.data}
        line={topic.chart.line}
        xKey="orders"
        yKey="spend"
        xLabel="Orders"
        yLabel="Spend"
      />
      <Caption text={topic.chart.note} />
    </>
  )
}

/* 13. Hypothesis testing ------------------------------------------------- */
export function HypothesisView({ topic }) {
  const [open, setOpen] = useState(null)
  const tests = topic.calculation.tests

  return (
    <div className="space-y-3">
      {tests.map((test) => {
        const real = test.verdict === 'Real Difference'
        return (
          <div key={test.id} className="rounded-xl border border-slate-200 p-4">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <p className="text-sm font-semibold text-slate-800">{test.title}</p>
                <p className="mt-1 text-sm text-slate-600">{test.summary}</p>
              </div>
              <span
                className={`rounded-full px-3 py-1 text-xs font-semibold ${
                  real ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-600'
                }`}
              >
                {test.verdict}
              </span>
            </div>

            <button
              type="button"
              onClick={() => setOpen(open === test.id ? null : test.id)}
              className="mt-3 text-sm font-medium text-accent-600 hover:text-accent-700"
            >
              {open === test.id ? 'Hide details' : 'Show details'}
            </button>

            {open === test.id && (
              <dl className="mt-3 grid gap-3 rounded-lg bg-slate-50 p-3 text-sm sm:grid-cols-2">
                <div>
                  <dt className="text-slate-500">Claim with no difference (H0)</dt>
                  <dd className="text-slate-700">{test.h0}</dd>
                </div>
                <div>
                  <dt className="text-slate-500">Alternative claim (H1)</dt>
                  <dd className="text-slate-700">{test.h1}</dd>
                </div>
                <div>
                  <dt className="text-slate-500">Test statistic ({test.statistic_name})</dt>
                  <dd className="text-slate-700">{number(test.statistic, 4)}</dd>
                </div>
                <div>
                  <dt className="text-slate-500">p-value (alpha = {test.alpha})</dt>
                  <dd className="text-slate-700">{number(test.p_value, 6)}</dd>
                </div>
              </dl>
            )}
          </div>
        )
      })}
    </div>
  )
}

/* 14. Central limit theorem ---------------------------------------------- */
export function CentralLimitView({ topic }) {
  const clt = topic.chart.data
  const [size, setSize] = useState(clt.sizes[clt.sizes.length - 1].n)
  const chosen = clt.sizes.find((item) => item.n === size) || clt.sizes[0]

  return (
    <>
      <StatGrid>
        <Stat label="Average order value" value={formatMoney(clt.raw_mean)} />
        <Stat label="Spread of single orders" value={formatMoney(clt.raw_std)} />
        <Stat label="Samples drawn" value={formatNumber(clt.draws)} />
      </StatGrid>

      <div>
        <p className="mb-2 text-sm font-medium text-slate-600">
          Single order values (skewed, with a few very large orders)
        </p>
        <Histogram histogram={clt.raw} color="#94a3b8" />
      </div>

      <div>
        <p className="mb-2 text-sm font-medium text-slate-600">
          Averages of groups of orders (bell-shaped)
        </p>
        <div className="flex gap-2">
          {clt.sizes.map((item) => (
            <button
              key={item.n}
              type="button"
              onClick={() => setSize(item.n)}
              className={`rounded-lg px-3 py-1.5 text-sm font-medium transition ${
                item.n === size
                  ? 'bg-accent-600 text-white'
                  : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
              }`}
            >
              {item.n} orders
            </button>
          ))}
        </div>
        <div className="mt-3">
          <Histogram histogram={chosen.histogram} />
        </div>
        <p className="mt-2 text-sm text-slate-600">
          Average of the averages: {formatMoney(chosen.mean)} · Spread:{' '}
          {formatMoney(chosen.std)} (expected {formatMoney(chosen.expected_std)})
        </p>
      </div>
    </>
  )
}

