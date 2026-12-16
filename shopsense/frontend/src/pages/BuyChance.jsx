import { useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import api from '../api.js'
import useApi from '../hooks/useApi.js'
import Card from '../components/Card.jsx'
import Gauge from '../components/Gauge.jsx'
import PageHeader from '../components/PageHeader.jsx'
import { ErrorState, PageSkeleton } from '../components/States.jsx'
import { formatPercent } from '../utils/format.js'

const VISITOR_LABELS = {
  Returning_Visitor: 'Returning',
  New_Visitor: 'New',
  Other: 'Other',
}

export default function BuyChance() {
  const { data, loading, error, reload } = useApi(() => api.buyChanceInfo(), [])
  const [form, setForm] = useState(null)
  const [result, setResult] = useState(null)
  const [predicting, setPredicting] = useState(false)
  const [predictError, setPredictError] = useState('')

  if (loading) return <PageSkeleton />
  if (error) return <ErrorState message={error} onRetry={reload} />
  if (!data) return null

  const defaults = data.defaults
  const values = form || {
    products_viewed: defaults.products_viewed,
    minutes_browsing: defaults.minutes_browsing,
    visitor: 'Returning_Visitor',
    month: defaults.months.includes('Nov') ? 'Nov' : defaults.months[0],
    weekend: false,
    high_value_pages: false,
  }

  function update(field, value) {
    setForm({ ...values, [field]: value })
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setPredicting(true)
    setPredictError('')
    try {
      setResult(await api.buyChancePredict(values))
    } catch (err) {
      setPredictError(err.message)
    } finally {
      setPredicting(false)
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Buy Chance"
        headline="How likely is this visitor to buy?"
        description="Fill in what you know about a visit and get a simple estimate you can act on."
      />

      <div className="grid gap-4 lg:grid-cols-5">
        <Card className="lg:col-span-3" title="Tell us about the visit">
          <BuyForm
            values={values}
            defaults={defaults}
            onChange={update}
            onSubmit={handleSubmit}
            busy={predicting}
            error={predictError}
          />
        </Card>

        <Card className="lg:col-span-2" title="The estimate">
          {result ? (
            <Gauge value={result.probability} level={result.level} caption={result.sentence} />
          ) : (
            <div className="flex h-full min-h-[220px] items-center justify-center text-center">
              <p className="max-w-xs text-sm text-slate-500">
                Fill in the form and press <span className="font-medium">Predict</span> to
                see the chance of a purchase.
              </p>
            </div>
          )}
        </Card>
      </div>

      {/* Key factors */}
      <Card
        title="Key Factors"
        subtitle="What matters most when a visitor decides to buy. Longer bars mean a stronger influence."
      >
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={data.factors}
              layout="vertical"
              margin={{ top: 4, right: 24, left: 8, bottom: 4 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
              <XAxis
                type="number"
                tickFormatter={(value) => `${value}%`}
                tick={{ fontSize: 12, fill: '#64748b' }}
                axisLine={false}
                tickLine={false}
              />
              <YAxis
                type="category"
                dataKey="name"
                width={160}
                tick={{ fontSize: 12, fill: '#475569' }}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip
                formatter={(value) => [formatPercent(value), 'Influence']}
                contentStyle={{ borderRadius: 12, borderColor: '#e2e8f0', fontSize: 13 }}
              />
              <Bar dataKey="weight" fill="#4f46e5" radius={[0, 6, 6, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <p className="mt-3 text-sm text-slate-500">
          On average {formatPercent(data.base_rate * 100)} of visits end in a purchase.
        </p>
      </Card>
    </div>
  )
}

/** The friendly form. No technical column names are shown to the user. */
function BuyForm({ values, defaults, onChange, onSubmit, busy, error }) {
  return (
    <form onSubmit={onSubmit} className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Products viewed">
          <input
            type="number"
            min="0"
            max="500"
            value={values.products_viewed}
            onChange={(event) => onChange('products_viewed', Number(event.target.value))}
            className="input"
          />
        </Field>

        <Field label="Minutes browsing">
          <input
            type="number"
            min="0"
            step="0.5"
            value={values.minutes_browsing}
            onChange={(event) => onChange('minutes_browsing', Number(event.target.value))}
            className="input"
          />
        </Field>

        <Field label="Visitor">
          <select
            value={values.visitor}
            onChange={(event) => onChange('visitor', event.target.value)}
            className="input"
          >
            {defaults.visitor_types.map((type) => (
              <option key={type} value={type}>
                {VISITOR_LABELS[type] || type}
              </option>
            ))}
          </select>
        </Field>

        <Field label="Month">
          <select
            value={values.month}
            onChange={(event) => onChange('month', event.target.value)}
            className="input"
          >
            {defaults.months.map((month) => (
              <option key={month} value={month}>
                {month}
              </option>
            ))}
          </select>
        </Field>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <Toggle
          label="Weekend?"
          checked={values.weekend}
          onChange={(value) => onChange('weekend', value)}
        />
        <Toggle
          label="Viewed high-value pages?"
          checked={values.high_value_pages}
          onChange={(value) => onChange('high_value_pages', value)}
        />
      </div>

      <div className="flex items-center gap-3">
        <button
          type="submit"
          disabled={busy}
          className="rounded-lg bg-accent-600 px-5 py-2.5 text-sm font-medium text-white transition hover:bg-accent-700 disabled:opacity-60"
        >
          {busy ? 'Predicting…' : 'Predict'}
        </button>
        {error && <span className="text-sm text-rose-600">{error}</span>}
      </div>
    </form>
  )
}

function Field({ label, children }) {
  return (
    <label className="block">
      <span className="mb-1 block text-sm font-medium text-slate-600">{label}</span>
      {children}
    </label>
  )
}

function Toggle({ label, checked, onChange }) {
  return (
    <button
      type="button"
      onClick={() => onChange(!checked)}
      className="flex items-center justify-between rounded-lg border border-slate-300 px-3 py-2 text-left transition hover:border-accent-400"
    >
      <span className="text-sm font-medium text-slate-600">{label}</span>
      <span
        className={`relative h-6 w-11 rounded-full transition ${
          checked ? 'bg-accent-600' : 'bg-slate-300'
        }`}
      >
        <span
          className={`absolute top-0.5 h-5 w-5 rounded-full bg-white shadow transition ${
            checked ? 'left-5' : 'left-0.5'
          }`}
        />
      </span>
    </button>
  )
}