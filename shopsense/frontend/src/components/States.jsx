import { AlertCircle, Inbox } from 'lucide-react'

/** Grey blocks shown while the data is loading. */
export function Skeleton({ className = 'h-6 w-full' }) {
  return <div className={`skeleton ${className}`} />
}

export function PageSkeleton() {
  return (
    <div className="space-y-6">
      <div className="space-y-2">
        <Skeleton className="h-3 w-28" />
        <Skeleton className="h-8 w-2/3" />
        <Skeleton className="h-4 w-1/2" />
      </div>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Skeleton className="h-24" />
        <Skeleton className="h-24" />
        <Skeleton className="h-24" />
        <Skeleton className="h-24" />
      </div>
      <Skeleton className="h-72" />
      <Skeleton className="h-56" />
    </div>
  )
}

/** Friendly message when the API is down or an artefact has not been built. */
export function ErrorState({ message, onRetry }) {
  return (
    <div className="mx-auto max-w-lg rounded-2xl border border-rose-200 bg-rose-50/70 p-8 text-center">
      <AlertCircle className="mx-auto h-9 w-9 text-rose-500" />
      <h2 className="mt-3 text-base font-semibold text-slate-800">
        We could not load this page
      </h2>
      <p className="mt-1 text-sm text-slate-600">{message}</p>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="mt-4 rounded-lg bg-accent-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-accent-700"
        >
          Try again
        </button>
      )}
    </div>
  )
}

/** Shown when a section has nothing to display. */
export function EmptyState({ title, description }) {
  return (
    <div className="rounded-xl border border-dashed border-slate-300 p-8 text-center">
      <Inbox className="mx-auto h-8 w-8 text-slate-400" />
      <p className="mt-2 text-sm font-medium text-slate-700">{title}</p>
      {description && <p className="mt-1 text-sm text-slate-500">{description}</p>}
    </div>
  )
}
