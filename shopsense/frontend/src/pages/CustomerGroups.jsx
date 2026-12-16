import { useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from 'recharts'
import { Search, UserCheck } from 'lucide-react'
import api from '../api.js'
import useApi from '../hooks/useApi.js'
import Card from '../components/Card.jsx'
import PageHeader from '../components/PageHeader.jsx'
import { EmptyState, ErrorState, PageSkeleton } from '../components/States.jsx'
import {
  GROUP_COLORS,
  compactNumber,
  formatMoney,
  formatNumber,
  formatPercent,
} from '../utils/format.js'

const colorFor = (group) => GROUP_COLORS[group] || '#94a3b8'

export default function CustomerGroups() {
  const { data, loading, error, reload } = useApi(() => api.customerGroups(), [])
  const [query, setQuery] = useState('')
  const [found, setFound] = useState(null)
  const [lookupError, setLookupError] = useState('')
  const [searching, setSearching] = useState(false)

  if (loading) return <PageSkeleton />
  if (error) return <ErrorState message={error} onRetry={reload} />
  if (!data) return null

  const { groups, scatter, headline } = data

  async function handleSearch(event) {
    event.preventDefault()
    const id = query.trim()
    if (!id) return
    setSearching(true)
    setLookupError('')
    setFound(null)
    try {
      setFound(await api.customer(id))
    } catch (err) {
      setLookupError(err.message)
    } finally {
      setSearching(false)
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Customer Groups"
        headline={headline}
        description="Customers are grouped by how recently they bought, how often they buy and how much they spend."
      />

      {/* Find a customer */}
      <Card title="Find a customer" subtitle="Enter a customer number to see their group.">
        <form onSubmit={handleSearch} className="flex flex-wrap gap-2">
          <div className="relative min-w-[200px] flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Customer number, e.g. 17967"
              className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm outline-none transition focus:border-accent-500 focus:ring-2 focus:ring-accent-100"
            />
          </div>
          <button
            type="submit"
            disabled={searching}
            className="rounded-lg bg-accent-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-accent-700 disabled:opacity-60"
          >
            {searching ? 'Looking…' : 'Find'}
          </button>
        </form>

        {lookupError && <p className="mt-3 text-sm text-rose-600">{lookupError}</p>}

        {found && <CustomerResult customer={found} />}
      </Card>

      {/* Donut + revenue share */}
      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="How many customers are in each group" subtitle="Share of all customers">
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={groups}
                  dataKey="customers"
                  nameKey="group"
                  innerRadius={60}
                  outerRadius={95}
                  paddingAngle={2}
                >
                  {groups.map((row) => (
                    <Cell key={row.group} fill={colorFor(row.group)} />
                  ))}
                </Pie>
                <Tooltip
                  formatter={(value, name) => [formatNumber(value), name]}
                  contentStyle={{ borderRadius: 12, borderColor: '#e2e8f0', fontSize: 13 }}
                />
                <Legend wrapperStyle={{ fontSize: 13 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card title="Where the revenue comes from" subtitle="Share of total revenue">
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={groups} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis
                  dataKey="group"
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
                  formatter={(value) => [formatPercent(value), 'Share of revenue']}
                  contentStyle={{ borderRadius: 12, borderColor: '#e2e8f0', fontSize: 13 }}
                />
                <Bar dataKey="revenue_share" radius={[6, 6, 0, 0]}>
                  {groups.map((row) => (
                    <Cell key={row.group} fill={colorFor(row.group)} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      {/* Scatter */}
      <Card
        title="How often they buy against how much they spend"
        subtitle="Each dot is one customer. Dots towards the top right are your most valuable customers."
      >
        {scatter.length === 0 ? (
          <EmptyState title="No customers to show" />
        ) : (
          <div className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <ScatterChart margin={{ top: 10, right: 16, left: 0, bottom: 10 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis
                  type="number"
                  dataKey="frequency"
                  name="Orders"
                  tick={{ fontSize: 12, fill: '#64748b' }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  type="number"
                  dataKey="monetary"
                  name="Total spend"
                  tickFormatter={compactNumber}
                  tick={{ fontSize: 12, fill: '#64748b' }}
                  axisLine={false}
                  tickLine={false}
                  width={52}
                />
                <ZAxis range={[40, 40]} />
                <Tooltip
                  cursor={{ strokeDasharray: '3 3' }}
                  formatter={(value, name) =>
                    name === 'Total spend' ? [formatMoney(value), name] : [value, name]
                  }
                  contentStyle={{ borderRadius: 12, borderColor: '#e2e8f0', fontSize: 13 }}
                />
                {groups.map((row) => (
                  <Scatter
                    key={row.group}
                    name={row.group}
                    data={scatter.filter((point) => point.group === row.group)}
                    fill={colorFor(row.group)}
                    fillOpacity={0.75}
                  />
                ))}
                <Legend wrapperStyle={{ fontSize: 13 }} />
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        )}
      </Card>

      {/* Table */}
      <Card title="What to do for each group" subtitle="Plain advice for every segment">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[720px] text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-xs uppercase tracking-wide text-slate-500">
                <th className="py-3 pr-4 font-semibold">Group</th>
                <th className="px-4 py-3 font-semibold">Customers</th>
                <th className="px-4 py-3 font-semibold">Average spend</th>
                <th className="px-4 py-3 font-semibold">Days since last order</th>
                <th className="py-3 pl-4 font-semibold">Advice</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {groups.map((row) => (
                <tr key={row.group} className="hover:bg-slate-50/70">
                  <td className="py-3 pr-4 font-medium text-slate-800">
                    <span className="inline-flex items-center gap-2">
                      <span
                        className="h-2.5 w-2.5 rounded-full"
                        style={{ backgroundColor: colorFor(row.group) }}
                      />
                      {row.group}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-slate-600">{formatNumber(row.customers)}</td>
                  <td className="px-4 py-3 text-slate-600">{formatMoney(row.avg_spend)}</td>
                  <td className="px-4 py-3 text-slate-600">{formatNumber(row.avg_recency)}</td>
                  <td className="py-3 pl-4 text-slate-600">{row.advice}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  )
}

/** The result panel shown after a customer lookup. */
function CustomerResult({ customer }) {
  return (
    <div className="mt-4 flex flex-wrap items-center gap-4 rounded-xl bg-slate-50 p-4">
      <span className="rounded-lg bg-accent-50 p-2 text-accent-600">
        <UserCheck className="h-5 w-5" />
      </span>
      <div>
        <p className="text-sm font-semibold text-slate-800">
          Customer {customer.customer_id}
        </p>
        <p className="text-sm text-slate-500">
          Group: <span className="font-medium text-slate-700">{customer.group}</span>
        </p>
      </div>
      <dl className="ml-auto grid grid-cols-3 gap-6 text-sm">
        <div>
          <dt className="text-slate-500">Days since last order</dt>
          <dd className="font-semibold text-slate-800">{formatNumber(customer.recency)}</dd>
        </div>
        <div>
          <dt className="text-slate-500">Orders</dt>
          <dd className="font-semibold text-slate-800">{formatNumber(customer.frequency)}</dd>
        </div>
        <div>
          <dt className="text-slate-500">Total spend</dt>
          <dd className="font-semibold text-slate-800">{formatMoney(customer.monetary)}</dd>
        </div>
      </dl>
    </div>
  )
}
