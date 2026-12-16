import { useEffect, useState } from 'react'
import api from '../api.js'
import useApi from '../hooks/useApi.js'
import Card from '../components/Card.jsx'
import PageHeader from '../components/PageHeader.jsx'
import { EmptyState, ErrorState, PageSkeleton } from '../components/States.jsx'
import Heatmap from '../components/Heatmap.jsx'
import { formatPercent } from '../utils/format.js'

const STRENGTH_STYLE = {
  Strong: 'bg-emerald-50 text-emerald-700',
  Good: 'bg-amber-50 text-amber-700',
  Weak: 'bg-slate-100 text-slate-600',
}

export default function BoughtTogether() {
  const { data, loading, error, reload } = useApi(() => api.boughtTogether(), [])
  const [selected, setSelected] = useState('')
  const [partners, setPartners] = useState(null)
  const [partnerError, setPartnerError] = useState('')
  const [busy, setBusy] = useState(false)

  // Default to the first product that has partners
  useEffect(() => {
    if (data && !selected && data.products.length > 0) {
      setSelected(data.products[0])
    }
  }, [data, selected])

  useEffect(() => {
    if (!selected) return
    let cancelled = false
    setBusy(true)
    setPartnerError('')
    api
      .partners(selected)
      .then((result) => {
        if (!cancelled) setPartners(result.partners)
      })
      .catch((err) => {
        if (!cancelled) {
          setPartners(null)
          setPartnerError(err.message)
        }
      })
      .finally(() => {
        if (!cancelled) setBusy(false)
      })
    return () => {
      cancelled = true
    }
  }, [selected])

  if (loading) return <PageSkeleton />
  if (error) return <ErrorState message={error} onRetry={reload} />
  if (!data) return null

  return (
    <div className="space-y-6">
      <PageHeader
        title="Bought Together"
        headline={data.headline}
        description="Products that tend to land in the same basket. Bundling these can lift the average order."
      />

      <Card title="Pick a product" subtitle="See the five products most often bought with it.">
        <select
          value={selected}
          onChange={(event) => setSelected(event.target.value)}
          className="input max-w-md"
        >
          {data.products.map((product) => (
            <option key={product} value={product}>
              {product}
            </option>
          ))}
        </select>

        {partnerError && <p className="mt-3 text-sm text-rose-600">{partnerError}</p>}

        <div className="mt-4">
          {busy ? (
            <p className="text-sm text-slate-500">Looking up partners…</p>
          ) : partners && partners.length > 0 ? (
            <PartnerList partners={partners} />
          ) : (
            <EmptyState
              title="No partners for this product"
              description="Pick another product from the list."
            />
          )}
        </div>
      </Card>

      {/* Rules table */}
      <Card
        title="Products that sell together"
        subtitle="Read a row as: shoppers who buy the first product often buy the second one too."
      >
        {data.rules.length === 0 ? (
          <EmptyState title="No product pairs found" />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[640px] text-left text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-xs uppercase tracking-wide text-slate-500">
                  <th className="py-3 pr-4 font-semibold">If they buy</th>
                  <th className="px-4 py-3 font-semibold">They also buy</th>
                  <th className="px-4 py-3 font-semibold">Often together</th>
                  <th className="py-3 pl-4 font-semibold">Strength</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.rules.slice(0, 40).map((rule, index) => (
                  <tr
                    key={`${rule.if_buy}-${rule.also_buy}-${index}`}
                    className="hover:bg-slate-50/70"
                  >
                    <td className="py-3 pr-4 font-medium text-slate-800">{rule.if_buy}</td>
                    <td className="px-4 py-3 text-slate-600">{rule.also_buy}</td>
                    <td className="px-4 py-3 text-slate-600">
                      {formatPercent(rule.confidence)}
                    </td>
                    <td className="py-3 pl-4">
                      <span
                        className={`rounded-full px-2.5 py-1 text-xs font-semibold ${
                          STRENGTH_STYLE[rule.strength] || STRENGTH_STYLE.Weak
                        }`}
                      >
                        {rule.strength}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {/* Heatmap */}
      <Card
        title="Which products share a basket"
        subtitle="Darker squares mean the two products were bought in the same order more often."
      >
        <Heatmap products={data.heatmap.products} matrix={data.heatmap.matrix} />
      </Card>
    </div>
  )
}

function PartnerList({ partners }) {
  return (
    <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
      {partners.map((partner) => (
        <li key={partner.product} className="rounded-xl border border-slate-200 p-4">
          <p className="text-sm font-medium text-slate-800">{partner.product}</p>
          <p className="mt-2 text-sm text-slate-500">
            Bought together{' '}
            <span className="font-semibold text-slate-700">
              {formatPercent(partner.confidence)}
            </span>{' '}
            of the time
          </p>
          <span
            className={`mt-2 inline-block rounded-full px-2.5 py-1 text-xs font-semibold ${
              STRENGTH_STYLE[partner.strength] || STRENGTH_STYLE.Weak
            }`}
          >
            {partner.strength}
          </span>
        </li>
      ))}
    </ul>
  )
}