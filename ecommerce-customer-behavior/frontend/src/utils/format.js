/** Formatting helpers shared by every page. */

const money = new Intl.NumberFormat('en-GB', {
  style: 'currency',
  currency: 'GBP',
  maximumFractionDigits: 0,
})

const moneyPence = new Intl.NumberFormat('en-GB', {
  style: 'currency',
  currency: 'GBP',
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})

const number = new Intl.NumberFormat('en-GB')

export function formatMoney(value, withPence = false) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '—'
  return withPence ? moneyPence.format(Number(value)) : money.format(Number(value))
}

export function formatNumber(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '—'
  return number.format(Number(value))
}

export function formatPercent(value, digits = 1) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '—'
  return `${Number(value).toFixed(digits)}%`
}

/** Compact axis label: 2,500,872 -> 2.5M */
export function compactNumber(value) {
  const n = Number(value)
  if (!Number.isFinite(n)) return '—'
  if (Math.abs(n) >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`
  if (Math.abs(n) >= 1_000) return `${(n / 1_000).toFixed(0)}k`
  return String(Math.round(n))
}

/** "2011-11" -> "Nov 2011" */
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

export function formatMonth(period) {
  if (typeof period !== 'string' || !period.includes('-')) return String(period)
  const [year, month] = period.split('-')
  const index = Number(month) - 1
  if (Number.isNaN(index) || index < 0 || index > 11) return period
  return `${MONTHS[index]} ${year}`
}

/** Colour used for the three gauge levels, shared by every page. */
export function levelColor(level) {
  if (level === 'High') return { text: 'text-rose-600', bg: 'bg-rose-500', ring: '#e11d48' }
  if (level === 'Medium') return { text: 'text-amber-600', bg: 'bg-amber-500', ring: '#f59e0b' }
  return { text: 'text-emerald-600', bg: 'bg-emerald-500', ring: '#10b981' }
}

/** One calm palette for every chart, in a fixed order so colours stay stable. */
export const CHART_COLORS = [
  '#4f46e5',
  '#0ea5e9',
  '#14b8a6',
  '#f59e0b',
  '#f43f5e',
  '#8b5cf6',
]

export const GROUP_COLORS = {
  Champions: '#4f46e5',
  Loyal: '#0ea5e9',
  'Big Spenders': '#14b8a6',
  New: '#f59e0b',
  'At Risk': '#f97316',
  Lost: '#94a3b8',
}
