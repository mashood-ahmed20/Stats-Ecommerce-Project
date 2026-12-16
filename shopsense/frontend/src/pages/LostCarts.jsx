import {
  Bar,
  BarChart,
  CartesianGrid,
  LabelList,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Info } from 'lucide-react'
import api from '../api.js'
import useApi from '../hooks/useApi.js'
import Card from '../components/Card.jsx'
import PageHeader from '../components/PageHeader.jsx'
import { ErrorState, PageSkeleton } from '../components/States.jsx'
import { formatNumber, formatPercent } from '../utils/format.js'

export default function LostCarts() {
  const { data, loading, error, reload } = useApi(() => api.lostCarts(), [])

  if (loading) return <PageSkeleton />
  if (error) return <ErrorState message={error} onRetry={reload} />
  if (!data) return null

  const { stages, by_month: byMonth, by_visitor: byVisitor, headline, note } = data

  return (
    <div className="space-y-6">
      <PageHeader
        title="Lost Carts"
        headline={headline}
        description="Follow a typical visit from landing to purchase and see where people stop."
      />

      {/* Funnel */}
      <Card title="From visit to purchase" subtitle="How many visits reach each step">
        <div className="space-y-3">
          {stages.map((stage, index) => {
            const width = Math.max(stage.share_of_all, 4)
            return (
              <div key={stage.stage}>
                <div className="mb-1 flex items-baseline justify-between text-sm">
                  <span className="font-medium text-slate-700">{stage.stage}</span>
                  <span className="text-slate-500">
                    {formatNumber(stage.count)} visits ({formatPercent(stage.share_of_all)})
                  </span>
                </div>
                <div className="h-10 w-full overflow-hidden rounded-lg bg-slate-100">
                  <div
                    className="flex h-full items-center rounded-lg bg-accent-500 px-3 text-xs font-medium text-white transition-all duration-700"
                    style={{ width: `${width}%` }}
                  >
                    {index > 0 && stage.lost_share > 0 && (
                      <span className="truncate">
                        {formatPercent(stage.lost_share)} lost at this step
                      </span>
                    )}
                  </div>
                </div>
              </div>
            )
          })}
        </div>
      </Card>

      {/* Breakdowns */}
      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="Where shoppers leave, by month" subtitle="Share of visits that did not end in a purchase">
          <LostBarChart data={byMonth} />
        </Card>

        <Card title="Where shoppers leave, by visitor" subtitle="Share of visits that did not end in a purchase">
          <LostBarChart data={byVisitor} />
        </Card>
      </div>

      {/* Honest note */}
      <div className="flex items-start gap-3 rounded-xl border border-slate-200 bg-white p-4">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-accent-600" />
        <p className="text-sm text-slate-600">{note}</p>
      </div>
    </div>
  )
}

function LostBarChart({ data }) {
  return (
    <div className="h-72">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 20, right: 12, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
          <XAxis
            dataKey="label"
            tick={{ fontSize: 12, fill: '#64748b' }}
            axisLine={false}
            tickLine={false}
          />
          <YAxis
            tickFormatter={(value) => `${value}%`}
            domain={[0, 100]}
            tick={{ fontSize: 12, fill: '#64748b' }}
            axisLine={false}
            tickLine={false}
            width={44}
          />
          <Tooltip
            formatter={(value, _name, item) => [
              formatPercent(value),
              `Lost share (${formatNumber(item.payload.bought)} of ${formatNumber(
                item.payload.sessions
              )} bought)`,
            ]}
            contentStyle={{ borderRadius: 12, borderColor: '#e2e8f0', fontSize: 13 }}
          />
          <Bar dataKey="lost_share" fill="#4f46e5" radius={[6, 6, 0, 0]}>
            <LabelList
              dataKey="lost_share"
              position="top"
              formatter={(value) => `${value}%`}
              style={{ fontSize: 11, fill: '#64748b' }}
            />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
