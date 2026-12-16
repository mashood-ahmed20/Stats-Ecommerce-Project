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
import { Info } from 'lucide-react'
import api from '../api.js'
import useApi from '../hooks/useApi.js'
import Card from '../components/Card.jsx'
import Gauge from '../components/Gauge.jsx'
import PageHeader from '../components/PageHeader.jsx'
import { ErrorState, PageSkeleton } from '../components/States.jsx'
import { formatMoney, formatNumber, formatPercent } from '../utils/format.js'

export default function ReturnRisk() {
  const { data, loading, error, reload } = useApi(() => api.returnRiskInfo(), [])
  const [form, setForm] = useState(null)
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)
  const [predictError, setPredictError] = useState('')

  if (loading) return <PageSkeleton />
  if (error) return <ErrorState message={error} onRetry={reload} />
  if (!data) return null

  const defaults = data.defaults
  const values = form || {
    product: data.products[0] || '',
    quantity: defaults.quantity,
    unit_price: defaults.unit_price,
    country: 'United Kingdom',
  }

  function update(field, value) {
    setForm({ ...values, [field]: value })
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setBusy(true)
    setPredictError('')
    try {
      setResult(await api.returnRiskPredict(values))
    } catch (err) {
      setPredictError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Return Risk"
        headline="Which order lines are likely to be cancelled?"
        description="Check a single order line before it ships, and see which products cause the most cancellations."
      />

      <div className="grid gap-4 lg:grid-cols-5">
        <Card className="lg:col-span-3" title="Check an order line">
          <RiskForm
            values={values}
            products={data.products}
            defaults={defaults}
            onChange={update}
            onSubmit={handleSubmit}
            busy={busy}
            error={predictError}
          />
        </Card>

        <Card className="lg:col-span-2" title="The risk">
          {result ? (
            <Gauge value={result.probability} level={result.level} caption={result.sentence} />
          ) : (
            <div className="flex h-full min-h-[220px] items-center justify-center text-center">
              <p className="max-w-xs text-sm text-slate-500">
                Choose a product and press <span className="font-medium">Predict</span> to
                see the chance of a cancellation.
              </p>
            </div>
          )}
        </Card>
      </div>

      {/* Charts */}
      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="Cancellations by month" subtitle="Share of order lines that were cancelled">
          <RateBarChart data={data.by_month} />
        </Card>

        <Card title="Cancellations by country" subtitle="Share of order lines that were cancelled">
          <RateBarChart data={data.by_country} />
        </Card>
      </div>

      {/* Top 10 risky products */}
      <Card
        title="Top 10 risky products"
        subtitle="Products with at least 20 order lines, ranked by how often they are cancelled."
      >
        <div className="overflow-x-auto">
          <table className="w-full min-w-[520px] text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-xs uppercase tracking-wide text-slate-500">
                <th className="py-3 pr-4 font-semibold">Product</th>
                <th className="px-4 py-3 font-semibold">Order lines</th>
                <th className="px-4 py-3 font-semibold">Cancelled</th>
                <th className="py-3 pl-4 font-semibold">Cancel rate</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.risky_products.map((row) => (
                <tr key={row.product} className="hover:bg-slate-50/70">
                  <td className="py-3 pr-4 font-medium text-slate-800">{row.product}</td>
                  <td className="px-4 py-3 text-slate-600">{formatNumber(row.lines)}</td>
                  <td className="px-4 py-3 text-slate-600">{formatNumber(row.cancels)}</td>
                  <td className="py-3 pl-4">
                    <span className="rounded-full bg-rose-50 px-2.5 py-1 text-xs font-semibold text-rose-600">
                      {formatPercent(row.rate)}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <div className="flex items-start gap-3 rounded-xl border border-slate-200 bg-white p-4">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-accent-600" />
        <p className="text-sm text-slate-600">
          {data.note} Overall, {formatPercent(data.overall_rate)} of order lines are
          cancelled.
        </p>
      </div>
    </div>
  )
}

function RateBarChart({ data }) {
  return (
    <div className="h-72">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
          <XAxis
            dataKey="label"
            tick={{ fontSize: 11, fill: '#64748b' }}
            axisLine={false}
            tickLine={false}
            interval={0}
            angle={-20}
            textAnchor="end"
            height={60}
          />
          <YAxis
            tickFormatter={(value) => `${value}%`}
            tick={{ fontSize: 12, fill: '#64748b' }}
            axisLine={false}
            tickLine={false}
            width={44}
          />
          <Tooltip
            formatter={(value, _name, item) => [
              formatPercent(value),
              `Cancel rate (${formatNumber(item.payload.lines)} lines)`,
            ]}
            contentStyle={{ borderRadius: 12, borderColor: '#e2e8f0', fontSize: 13 }}
          />
          <Bar dataKey="rate" fill="#f43f5e" radius={[6, 6, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

/** The order-line form. Only friendly labels are shown. */
function RiskForm({ values, products, defaults, onChange, onSubmit, busy, error }) {
  return (
    <form onSubmit={onSubmit} className="space-y-4">
      <label className="block">
        <span className="mb-1 block text-sm font-medium text-slate-600">Product</span>
        <select
          value={values.product}
          onChange={(event) => onChange('product', event.target.value)}
          className="input"
        >
          {products.map((product) => (
            <option key={product} value={product}>
              {product}
            </option>
          ))}
        </select>
      </label>

      <div className="grid gap-4 sm:grid-cols-3">
        <label className="block">
          <span className="mb-1 block text-sm font-medium text-slate-600">Quantity</span>
          <input
            type="number"
            min="1"
            max={defaults.max_quantity}
            value={values.quantity}
            onChange={(event) => onChange('quantity', Number(event.target.value))}
            className="input"
          />
        </label>

        <label className="block">
          <span className="mb-1 block text-sm font-medium text-slate-600">Price each (£)</span>
          <input
            type="number"
            min="0"
            step="0.01"
            value={values.unit_price}
            onChange={(event) => onChange('unit_price', Number(event.target.value))}
            className="input"
          />
        </label>

        <label className="block">
          <span className="mb-1 block text-sm font-medium text-slate-600">Country</span>
          <select
            value={values.country}
            onChange={(event) => onChange('country', event.target.value)}
            className="input"
          >
            {defaults.countries.map((country) => (
              <option key={country} value={country}>
                {country}
              </option>
            ))}
          </select>
        </label>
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
