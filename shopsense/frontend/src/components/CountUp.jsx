import { useEffect, useState } from 'react'

/**
 * Number that counts up from 0 when it first appears (KPI cards).
 * Respects prefers-reduced-motion by jumping straight to the value.
 */
export default function CountUp({ value = 0, decimals = 0, prefix = '', suffix = '', duration = 1100 }) {
  const target = Number(value) || 0
  const [shown, setShown] = useState(0)

  useEffect(() => {
    const reduced =
      typeof window !== 'undefined' &&
      window.matchMedia &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches

    if (reduced) {
      setShown(target)
      return undefined
    }

    let frame
    const start = performance.now()
    const step = (now) => {
      const progress = Math.min((now - start) / duration, 1)
      // Ease out so the number settles gently
      const eased = 1 - Math.pow(1 - progress, 3)
      setShown(target * eased)
      if (progress < 1) frame = requestAnimationFrame(step)
    }
    frame = requestAnimationFrame(step)
    return () => cancelAnimationFrame(frame)
  }, [target, duration])

  const text = shown.toLocaleString('en-GB', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  })

  return (
    <span>
      {prefix}
      {text}
      {suffix}
    </span>
  )
}
