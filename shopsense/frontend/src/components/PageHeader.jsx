import { motion } from 'framer-motion'

/**
 * The plain-language headline at the top of every page.
 * Numbers always come from the API, never hard-coded.
 */
export default function PageHeader({ title, headline, description }) {
  return (
    <motion.header
      initial={{ opacity: 0, y: -8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35 }}
      className="mb-6"
    >
      <p className="text-xs font-semibold uppercase tracking-wider text-accent-600">
        {title}
      </p>
      <h1 className="mt-1 text-2xl font-semibold tracking-tight text-slate-900 sm:text-3xl">
        {headline}
      </h1>
      {description && (
        <p className="mt-2 max-w-2xl text-sm leading-relaxed text-slate-500">
          {description}
        </p>
      )}
    </motion.header>
  )
}
