import { Link } from 'react-router-dom'
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  ArrowRight,
  BarChart3,
  PackageSearch,
  ShoppingCart,
  Sparkles,
  TrendingUp,
  UserX,
  Users,
  Wallet,
} from 'lucide-react'
import api from '../api.js'
import useApi from '../hooks/useApi.js'
import Card from '../components/Card.jsx'
import KpiCard from '../components/KpiCard.jsx'
import PageHeader from '../components/PageHeader.jsx'
import { ErrorState, PageSkeleton } from '../components/States.jsx'
import { compactNumber, formatMoney, formatMonth } from '../utils/format.js'

/** The four short cards that link to the modules. */
const MODULES = [
  {
    to: '/customer-groups',
    icon: Users,
    title: 'Customer Groups',
    blurb: 'See who your best customers are and who is slipping away.',
  },
  {
    to: '/buy-chance',
    icon: Sparkles,
    title: 'Buy Chance',
    blurb: 'Estimate how likely a visitor is to complete a purchase.',
  },
  {
    to: '/lost-carts',
    icon: ShoppingCart,
    title: 'Lost Carts',
    blurb: 'Find the step where most shoppers drop off.',
  },
  {
    to: '/return-risk',
    icon: PackageSearch,
    title: 'Return Risk',
    blurb: 'Spot order lines that are likely to be cancelled.',
  },
  {
    to: '/bought-together',
    icon: BarChart3,
    title: 'Bought Together',
    blurb: 'Discover which products are worth bundling.',
  },
]

export default function Dashboard() {
  const { data, loading, error, reload } = useApi(() => api.dashboard(), [])

  if (loading) return <PageSkeleton />
  if (error) return <ErrorState message={error} onRetry={reload} />
  if (!data) return null

  const { kpis, trend } = data
  const bestMonth = trend.reduce(
    (best, row) => (row.revenue > best.revenue ? row : best),
    trend[0] || { month: '', revenue: 0 }
  )

  return (
    <div className="space-y-6">
      <PageHeader
        title="Dashboard"
        headline="Your shop at a glance"
        description="Four numbers that matter, one revenue trend, and a shortcut to every analysis."
      />

      {/* KPI cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard
          icon={Users}
          label="Customers"
          value={kpis.customers}
          hint="People who placed at least one order"
        />
        <KpiCard
          icon={Wallet}
          label="Total revenue"
          value={kpis.revenue}
          prefix="£"
          hint="From orders that were not cancelled"
        />
        <KpiCard
          icon={TrendingUp}
          label="Buy rate"
          value={kpis.buy_rate}
          decimals={1}
          suffix="%"
          hint="Website visits that ended in a purchase"
        />
        <KpiCard
          icon={UserX}
          label="Cancel rate"
          value={kpis.cancel_rate}
          decimals={1}
          suffix="%"
          hint="Order lines that were cancelled"
        />
      </div>

      {/* Monthly revenue trend */}
      <Card
        title="Revenue by month"
        subtitle={`The busiest month was ${formatMonth(bestMonth.month)} with ${formatMoney(
          bestMonth.revenue
        )}.`}
      >
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={trend} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
              <defs>
                <linearGradient id="revenueFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#4f46e5" stopOpacity={0.28} />
                  <stop offset="100%" stopColor="#4f46e5" stopOpacity={0.02} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
              <XAxis
                dataKey="month"
                tickFormatter={formatMonth}
                tick={{ fontSize: 12, fill: '#64748b' }}
                axisLine={false}
                tickLine={false}
              />
              <YAxis
                tickFormatter={compactNumber}
                tick={{ fontSize: 12, fill: '#64748b' }}
                axisLine={false}
                tickLine={false}
                width={52}
              />
              <Tooltip
                formatter={(value) => [formatMoney(value), 'Revenue']}
                labelFormatter={formatMonth}
                contentStyle={{ borderRadius: 12, borderColor: '#e2e8f0', fontSize: 13 }}
              />
              <Area
                type="monotone"
                dataKey="revenue"
                stroke="#4f46e5"
                strokeWidth={2.5}
                fill="url(#revenueFill)"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </Card>

      {/* Module shortcuts */}
      <div>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-500">
          Explore the details
        </h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {MODULES.map(({ to, icon: Icon, title, blurb }, index) => (
            <Card key={to} delay={index * 0.05}>
              <Link to={to} className="group block">
                <div className="flex items-start justify-between gap-3">
                  <span className="rounded-lg bg-accent-50 p-2 text-accent-600">
                    <Icon className="h-4 w-4" />
                  </span>
                  <ArrowRight className="h-4 w-4 text-slate-300 transition group-hover:translate-x-1 group-hover:text-accent-600" />
                </div>
                <h3 className="mt-4 text-base font-semibold text-slate-800 group-hover:text-accent-700">
                  {title}
                </h3>
                <p className="mt-1 text-sm leading-relaxed text-slate-500">{blurb}</p>
              </Link>
            </Card>
          ))}
        </div>
      </div>
    </div>
  )
}
