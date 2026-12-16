import { Route, Routes } from 'react-router-dom'
import Layout from './components/Layout.jsx'
import Dashboard from './pages/Dashboard.jsx'
import CustomerGroups from './pages/CustomerGroups.jsx'
import BuyChance from './pages/BuyChance.jsx'
import LostCarts from './pages/LostCarts.jsx'
import ReturnRisk from './pages/ReturnRisk.jsx'
import BoughtTogether from './pages/BoughtTogether.jsx'
import Insights from './pages/Insights.jsx'
import NotFound from './pages/NotFound.jsx'

const CITATIONS = [
  {
    authors: 'Chen, D. (2015)',
    title: 'Online Retail [Dataset]. UCI Machine Learning Repository.',
    doi: 'https://doi.org/10.24432/C5BW33',
  },
  {
    authors: 'Sakar, C. & Kastro, Y. (2018)',
    title: 'Online Shoppers Purchasing Intention Dataset [Dataset]. UCI Machine Learning Repository.',
    doi: 'https://doi.org/10.24432/C5F88Q',
  },
]

export default function App() {
  return (
    <Routes>
      <Route element={<Layout citations={CITATIONS} />}>
        <Route index element={<Dashboard />} />
        <Route path="customer-groups" element={<CustomerGroups />} />
        <Route path="buy-chance" element={<BuyChance />} />
        <Route path="lost-carts" element={<LostCarts />} />
        <Route path="return-risk" element={<ReturnRisk />} />
        <Route path="bought-together" element={<BoughtTogether />} />
        <Route path="insights" element={<Insights />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  )
}
