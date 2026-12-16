import { motion } from 'framer-motion'
import { levelColor } from '../utils/format.js'

/**
 * Semi-circular gauge with a sweeping needle.
 * `value` is a percentage from 0 to 100 and `level` is Low / Medium / High.
 */
export default function Gauge({ value = 0, level = 'Low', caption }) {
  const safe = Math.max(0, Math.min(100, Number(value) || 0))
  const colors = levelColor(level)
  const radius = 88
  const circumference = Math.PI * radius
  const dash = (safe / 100) * circumference

  return (
    <div className="flex flex-col items-center">
      <svg viewBox="0 0 200 120" className="w-full max-w-[260px]" role="img"
        aria-label={`${safe.toFixed(0)} percent, ${level}`}>
        {/* Track */}
        <path
          d="M 12 108 A 88 88 0 0 1 188 108"
          fill="none"
          stroke="#e2e8f0"
          strokeWidth="16"
          strokeLinecap="round"
        />
        {/* Filled arc */}
        <motion.path
          d="M 12 108 A 88 88 0 0 1 188 108"
          fill="none"
          stroke={colors.ring}
          strokeWidth="16"
          strokeLinecap="round"
          strokeDasharray={`${dash} ${circumference}`}
          initial={{ strokeDasharray: `0 ${circumference}` }}
          animate={{ strokeDasharray: `${dash} ${circumference}` }}
          transition={{ duration: 0.9, ease: 'easeOut' }}
        />
        <text
          x="100"
          y="92"
          textAnchor="middle"
          className="fill-slate-900 text-4xl font-semibold"
        >
          {safe.toFixed(0)}%
        </text>
      </svg>

      <span
        className={`mt-1 rounded-full px-3 py-1 text-sm font-semibold ${colors.text} bg-slate-100`}
      >
        {level}
      </span>

      {caption && (
        <p className="mt-3 max-w-sm text-center text-sm leading-relaxed text-slate-600">
          {caption}
        </p>
      )}
    </div>
  )
}
