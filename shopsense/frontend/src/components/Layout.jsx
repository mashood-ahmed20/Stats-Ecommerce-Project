import { NavLink, Outlet } from 'react-router-dom'
import {
  BarChart3,
  BookOpen,
  LayoutDashboard,
  PackageSearch,
  ShoppingCart,
  Sparkles,
  Users,
} from 'lucide-react'

/** Sidebar labels stay at two words or fewer (BRD section 7). */
const NAV = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard, end: true },
  { to: '/customer-groups', label: 'Customer Groups', icon: Users },
  { to: '/buy-chance', label: 'Buy Chance', icon: Sparkles },
  { to: '/lost-carts', label: 'Lost Carts', icon: ShoppingCart },
  { to: '/return-risk', label: 'Return Risk', icon: PackageSearch },
  { to: '/bought-together', label: 'Bought Together', icon: BarChart3 },
  { to: '/insights', label: 'Insights', icon: BookOpen },
]

export default function Layout({ citations = [] }) {
  return (
    <div className="min-h-screen bg-slate-50 lg:flex">
      {/* Sidebar */}
      <aside className="border-b border-slate-200 bg-white lg:w-64 lg:shrink-0 lg:border-b-0 lg:border-r">
        <div className="px-6 py-6">
          <p className="text-lg font-semibold tracking-tight text-slate-900">
            E-Commerce
          </p>
          <p className="text-xs text-slate-500">Customer behavior analytics</p>
        </div>
        <nav className="flex gap-1 overflow-x-auto px-3 pb-3 lg:flex-col lg:px-3 lg:pb-6">
          {NAV.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `flex shrink-0 items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition ${
                  isActive
                    ? 'bg-accent-50 text-accent-700'
                    : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                }`
              }
            >
              <Icon className="h-4 w-4" />
              {label}
            </NavLink>
          ))}
        </nav>
      </aside>

      {/* Page content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-8 sm:px-6 lg:px-8">
          <Outlet />
        </main>

        <footer className="border-t border-slate-200 bg-white px-4 py-6 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-6xl text-xs leading-relaxed text-slate-500">
            <p className="font-medium text-slate-600">Data sources</p>
            <ul className="mt-1 space-y-1">
              {citations.map((item) => (
                <li key={item.doi}>
                  {item.authors}. {item.title}{' '}
                  <a
                    href={item.doi}
                    target="_blank"
                    rel="noreferrer"
                    className="text-accent-600 underline decoration-accent-200 underline-offset-2 hover:text-accent-700"
                  >
                    {item.doi}
                  </a>
                </li>
              ))}
            </ul>
            <p className="mt-3">
              The numbers on these pages come from real datasets and are computed by
              the app, not typed in by hand.
            </p>
          </div>
        </footer>
      </div>
    </div>
  )
}
