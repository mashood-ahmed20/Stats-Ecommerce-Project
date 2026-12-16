/**
 * Small API helper.
 *
 * The app is served by FastAPI on the same port, so relative URLs are enough.
 * In dev mode Vite proxies /api to the backend on port 8000 (vite.config.js).
 */

const BASE = '/api'

/** Turn any failed response into a friendly, plain-language message. */
async function readError(response) {
  try {
    const body = await response.json()
    if (body && body.detail) {
      return typeof body.detail === 'string' ? body.detail : 'Something went wrong.'
    }
  } catch {
    /* fall through to the generic message */
  }
  return `The server answered with an error (${response.status}).`
}

async function request(path, options) {
  let response
  try {
    response = await fetch(BASE + path, options)
  } catch {
    throw new Error('We could not reach the ShopSense server. Make sure it is running.')
  }
  if (!response.ok) {
    throw new Error(await readError(response))
  }
  return response.json()
}

function get(path) {
  return request(path)
}

function post(path, body) {
  return request(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export const api = {
  health: () => get('/health'),
  dashboard: () => get('/dashboard'),

  customerGroups: () => get('/customer-groups'),
  customer: (id) => get(`/customer-groups/${encodeURIComponent(id)}`),

  buyChanceInfo: () => get('/buy-chance/info'),
  buyChancePredict: (payload) => post('/buy-chance/predict', payload),

  lostCarts: () => get('/lost-carts'),

  returnRiskInfo: () => get('/return-risk/info'),
  returnRiskPredict: (payload) => post('/return-risk/predict', payload),

  boughtTogether: () => get('/bought-together'),
  partners: (product) => get(`/bought-together/${encodeURIComponent(product)}`),

  insights: () => get('/insights'),
  binomial: (payload) => post('/insights/binomial', payload),
  poisson: (payload) => post('/insights/poisson', payload),
  bayes: (payload) => post('/insights/bayes', payload),
}

export default api
