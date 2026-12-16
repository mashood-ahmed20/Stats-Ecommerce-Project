import { useCallback, useEffect, useState } from 'react'

/**
 * Load data from the API once when a page opens.
 *
 * Returns { data, loading, error, reload } so every page can show a skeleton,
 * a friendly error or the real content without repeating the same code.
 */
export default function useApi(loader, deps = []) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const run = useCallback(() => {
    let cancelled = false
    setLoading(true)
    setError(null)

    Promise.resolve()
      .then(() => loader())
      .then((result) => {
        if (!cancelled) setData(result)
      })
      .catch((err) => {
        if (!cancelled) setError(err.message || 'Something went wrong.')
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })

    return () => {
      cancelled = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)

  useEffect(() => run(), [run])

  return { data, loading, error, reload: run }
}
