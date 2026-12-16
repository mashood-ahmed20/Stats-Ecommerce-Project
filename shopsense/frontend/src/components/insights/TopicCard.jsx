import { useState } from 'react'
import { motion } from 'framer-motion'
import { ChevronDown } from 'lucide-react'

/**
 * One statistics topic: title, calculation, visual, plain caption and a
 * "Learn more" expander that holds the formula.
 */
export default function TopicCard({ number, topic, children }) {
  const [open, setOpen] = useState(false)

  return (
    <motion.section
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35 }}
      className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm"
    >
      <div className="flex items-start gap-3">
        <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-accent-50 text-xs font-semibold text-accent-700">
          {number}
        </span>
        <div>
          <h2 className="text-base font-semibold text-slate-800">{topic.title}</h2>
          <p className="mt-1 text-sm leading-relaxed text-slate-600">{topic.meaning}</p>
        </div>
      </div>

      {/* Calculation + visual */}
      <div className="mt-5 space-y-4">{children}</div>

      {/* Learn more */}
      <button
        type="button"
        onClick={() => setOpen(!open)}
        aria-expanded={open}
        className="mt-4 inline-flex items-center gap-1.5 text-sm font-medium text-accent-600 transition hover:text-accent-700"
      >
        Learn more
        <ChevronDown className={`h-4 w-4 transition ${open ? 'rotate-180' : ''}`} />
      </button>

      {open && (
        <div className="mt-2 rounded-xl bg-slate-50 p-4 text-sm leading-relaxed text-slate-600">
          {topic.formula}
        </div>
      )}
    </motion.section>
  )
}

/** A small labelled number, used to show the calculation of a topic. */
export function Stat({ label, value }) {
  return (
    <div className="rounded-xl bg-slate-50 px-3 py-2.5">
      <p className="text-xs text-slate-500">{label}</p>
      <p className="mt-0.5 text-sm font-semibold text-slate-800">{value}</p>
    </div>
  )
}

/** A row of calculation numbers. */
export function StatGrid({ children }) {
  return <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">{children}</div>
}
