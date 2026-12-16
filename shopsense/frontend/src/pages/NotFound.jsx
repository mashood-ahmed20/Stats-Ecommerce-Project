import { Link } from 'react-router-dom'

export default function NotFound() {
  return (
    <div className="mx-auto max-w-md py-20 text-center">
      <p className="text-sm font-semibold uppercase tracking-wider text-accent-600">404</p>
      <h1 className="mt-2 text-2xl font-semibold text-slate-900">This page does not exist</h1>
      <p className="mt-2 text-sm text-slate-500">
        The link may be out of date. Everything is reachable from the dashboard.
      </p>
      <Link
        to="/"
        className="mt-6 inline-block rounded-lg bg-accent-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-accent-700"
      >
        Back to Dashboard
      </Link>
    </div>
  )
}
