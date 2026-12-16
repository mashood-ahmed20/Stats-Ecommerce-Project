import { useEffect, useState } from 'react'
import api from '../../api.js'
import { ProbabilityCurve } from './charts.jsx'
import { Stat, StatGrid } from './TopicCard.jsx'

const percent = (value) => `${(Number(value) * 100).toFixed(2)}%`

/** Sliders for n and k, plus the two probabilities and the curve. */
export function BinomialCalculator({ calculation }) {
  const [n, setN] = useState(calculation.default_n || 20)
  const [k, setK] = useState(calculation.default_k || 3)
  const [result, setResult] = useState(null)

  useEffect(() => {
    let cancelled = false
    api
      .binomial({ n, k })
      .then((data) => {
        if (!cancelled) setResult(data)
      })
      .catch(() => {
        if (!cancelled) setResult(null)
      })
    return () => {
      cancelled = true
    }
  }, [n, k])

  return (
    <div className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <Slider
          label="Visitors (n)"
          min={1}
          max={100}
          value={n}
          onChange={(value) => {
            setN(value)
            if (k > value) setK(value)
          }}
        />
        <Slider
          label="Buyers (k)"
          min={0}
          max={n}
          value={k}
          onChange={(value) => setK(value)}
        />
      </div>

      {result && (
        <>
          <StatGrid>
            <Stat label="Exactly k buyers" value={percent(result.exactly)} />
            <Stat label="At least k buyers" value={percent(result.at_least)} />
            <Stat label="Expected buyers" value={result.expected} />
            <Stat label="Typical spread" value={result.std_dev} />
          </StatGrid>
          <ProbabilityCurve data={result.curve} />
        </>
      )}
    </div>
  )
}

/** A single slider for k with the fitted average shown beside it. */
export function PoissonCalculator({ calculation }) {
  const [k, setK] = useState(calculation.default_k || 1)
  const [result, setResult] = useState(null)

  useEffect(() => {
    let cancelled = false
    api
      .poisson({ k })
      .then((data) => {
        if (!cancelled) setResult(data)
      })
      .catch(() => {
        if (!cancelled) setResult(null)
      })
    return () => {
      cancelled = true
    }
  }, [k])

  return (
    <div className="space-y-4">
      <Slider label="Orders in an hour (k)" min={0} max={10} value={k} onChange={setK} />
      {result && (
        <StatGrid>
          <Stat label="Average orders per hour" value={result.lambda} />
          <Stat label="Exactly k orders" value={percent(result.exactly)} />
          <Stat label="At least k orders" value={percent(result.at_least)} />
        </StatGrid>
      )}
    </div>
  )
}

/** Three sliders that rebuild the Bayes calculation step by step. */
export function BayesCalculator({ calculation }) {
  const start = calculation.returning_visitor || {}
  const [prior, setPrior] = useState(start.prior ?? 0.15)
  const [likelihood, setLikelihood] = useState(start.likelihood ?? 0.6)
  const [falseRate, setFalseRate] = useState(start.false_rate ?? 0.1)
  const [result, setResult] = useState(null)

  useEffect(() => {
    let cancelled = false
    api
      .bayes({ prior, likelihood, false_rate: falseRate })
      .then((data) => {
        if (!cancelled) setResult(data)
      })
      .catch(() => {
        if (!cancelled) setResult(null)
      })
    return () => {
      cancelled = true
    }
  }, [prior, likelihood, falseRate])

  return (
    <div className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-3">
        <Slider
          label="Starting chance of buying"
          min={0.01}
          max={0.99}
          step={0.01}
          value={prior}
          onChange={setPrior}
          format={(value) => percent(value)}
        />
        <Slider
          label="Sign seen among buyers"
          min={0}
          max={1}
          step={0.01}
          value={likelihood}
          onChange={setLikelihood}
          format={(value) => percent(value)}
        />
        <Slider
          label="Sign seen among non-buyers"
          min={0}
          max={1}
          step={0.01}
          value={falseRate}
          onChange={setFalseRate}
          format={(value) => percent(value)}
        />
      </div>

      {result && (
        <div className="rounded-xl bg-slate-50 p-4">
          <ol className="space-y-1.5 text-sm text-slate-600">
            {result.steps.map((step) => (
              <li key={step} className="flex gap-2">
                <span className="text-accent-600">•</span>
                <span>{step}</span>
              </li>
            ))}
          </ol>
          <p className="mt-3 text-sm font-semibold text-slate-800">
            Updated chance of buying: {percent(result.posterior)}
          </p>
        </div>
      )}
    </div>
  )
}

function Slider({ label, min, max, step = 1, value, onChange, format }) {
  return (
    <label className="block">
      <span className="mb-1 flex items-baseline justify-between text-sm">
        <span className="font-medium text-slate-600">{label}</span>
        <span className="font-semibold text-slate-800">
          {format ? format(value) : value}
        </span>
      </span>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(event) => onChange(Number(event.target.value))}
        className="w-full accent-accent-600"
      />
    </label>
  )
}
