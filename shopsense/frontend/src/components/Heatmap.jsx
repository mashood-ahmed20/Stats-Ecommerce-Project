import { EmptyState } from './States.jsx'

/**
 * Co-occurrence heatmap drawn as a plain grid, so it stays readable at tablet
 * width and needs no extra charting library.
 */
export default function Heatmap({ products = [], matrix = [] }) {
  if (!products.length || !matrix.length) {
    return <EmptyState title="Not enough data for a heatmap" />
  }

  // Ignore the diagonal (a product always appears with itself)
  let max = 1
  matrix.forEach((row, i) => {
    row.forEach((value, j) => {
      if (i !== j && value > max) max = value
    })
  })

  const short = (name) => (name.length > 18 ? `${name.slice(0, 17)}…` : name)

  return (
    <div className="overflow-x-auto">
      <table className="border-collapse text-xs">
        <thead>
          <tr>
            <th className="p-1" />
            {products.map((product) => (
              <th
                key={product}
                title={product}
                className="h-28 w-8 align-bottom p-1 font-normal text-slate-500"
              >
                <span className="block -rotate-90 whitespace-nowrap">{short(product)}</span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {matrix.map((row, i) => (
            <tr key={products[i]}>
              <th
                title={products[i]}
                className="whitespace-nowrap pr-3 text-right align-middle font-normal text-slate-500"
              >
                {short(products[i])}
              </th>
              {row.map((value, j) => {
                const intensity = i === j ? 0 : value / max
                return (
                  <td
                    key={`${i}-${j}`}
                    title={`${products[i]} + ${products[j]}: ${value} orders`}
                    className="h-8 w-8 border border-white text-center"
                    style={{
                      backgroundColor:
                        i === j ? '#f1f5f9' : `rgba(79, 70, 229, ${0.08 + intensity * 0.82})`,
                      color: intensity > 0.55 ? '#ffffff' : '#475569',
                    }}
                  >
                    {i === j ? '' : value}
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
