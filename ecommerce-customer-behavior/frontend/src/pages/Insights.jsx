import api from '../api.js'
import useApi from '../hooks/useApi.js'
import PageHeader from '../components/PageHeader.jsx'
import TopicCard from '../components/insights/TopicCard.jsx'
import { ErrorState, PageSkeleton } from '../components/States.jsx'
import {
  BayesCalculator,
  BinomialCalculator,
  PoissonCalculator,
} from '../components/insights/calculators.jsx'
import {
  MedianView,
  ModeView,
  ProbabilityDistributionView,
  QuartilesView,
  SpreadView,
  StemLeafView,
} from '../components/insights/views1.jsx'
import {
  BayesView,
  CentralLimitView,
  HypothesisView,
  LinearRegressionView,
  PoissonView,
  UniformView,
} from '../components/insights/views2.jsx'

/**
 * The 14 course topics, in the order the BRD lists them. Each entry says which
 * component draws the calculation and the visual for that topic.
 */
const TOPICS = [
  { id: 'median', render: (topic) => <MedianView topic={topic} /> },
  { id: 'mode', render: (topic) => <ModeView topic={topic} /> },
  { id: 'variance', render: (topic) => <SpreadView topic={topic} field="variance" /> },
  { id: 'std_dev', render: (topic) => <SpreadView topic={topic} field="std_dev" /> },
  { id: 'quartiles', render: (topic) => <QuartilesView topic={topic} /> },
  { id: 'stem_leaf', render: (topic) => <StemLeafView topic={topic} /> },
  {
    id: 'probability_distribution',
    render: (topic) => <ProbabilityDistributionView topic={topic} />,
  },
  {
    id: 'binomial',
    render: (topic) => <BinomialCalculator calculation={topic.calculation} />,
  },
  {
    id: 'poisson',
    render: (topic) => (
      <>
        <PoissonView topic={topic} />
        <div className="rounded-xl border border-slate-200 p-4">
          <h3 className="mb-3 text-sm font-semibold text-slate-700">
            Try it: how likely is a busy hour?
          </h3>
          <PoissonCalculator calculation={topic.calculation} />
        </div>
      </>
    ),
  },
  { id: 'uniform', render: (topic) => <UniformView topic={topic} /> },
  {
    id: 'bayes',
    render: (topic) => (
      <>
        <BayesView topic={topic} />
        <div className="rounded-xl border border-slate-200 p-4">
          <h3 className="mb-3 text-sm font-semibold text-slate-700">
            Try it: update a starting chance with new evidence
          </h3>
          <BayesCalculator calculation={topic.calculation} />
        </div>
      </>
    ),
  },
  { id: 'linear_regression', render: (topic) => <LinearRegressionView topic={topic} /> },
  { id: 'hypothesis_testing', render: (topic) => <HypothesisView topic={topic} /> },
  { id: 'central_limit_theorem', render: (topic) => <CentralLimitView topic={topic} /> },
]

export default function Insights() {
  const { data, loading, error, reload } = useApi(() => api.insights(), [])

  if (loading) return <PageSkeleton />
  if (error) return <ErrorState message={error} onRetry={reload} />
  if (!data) return null

  const byId = Object.fromEntries(data.topics.map((topic) => [topic.id, topic]))

  return (
    <div className="space-y-6">
      <PageHeader
        title="Insights"
        headline="The statistics behind the numbers"
        description="Every topic below is calculated from the same data that powers the rest of the app. This is the one page where the technical details live."
      />

      <div className="rounded-xl border border-slate-200 bg-white p-4 text-sm text-slate-600">
        Built from {data.generated_from.orders.toLocaleString('en-GB')} orders,{' '}
        {data.generated_from.customers.toLocaleString('en-GB')} customers and{' '}
        {data.generated_from.sessions.toLocaleString('en-GB')} website visits over{' '}
        {data.generated_from.days_open} trading days.
      </div>

      <div className="space-y-5">
        {TOPICS.map((entry, index) => {
          const topic = byId[entry.id]
          if (!topic) return null
          return (
            <TopicCard key={entry.id} number={index + 1} topic={topic}>
              {entry.render(topic)}
            </TopicCard>
          )
        })}
      </div>
    </div>
  )
}
