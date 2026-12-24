// GET /api/license?txn=txn_… → { key } for a paid Jetlag Pro transaction.
//
// The checkout page calls this when Paddle reports the checkout completed. The
// transaction is read from Paddle's API, never taken from the browser's word,
// and the key is signed here with the signing key from Netlify's environment.
//
// Environment (Netlify → Site configuration → Environment variables):
//   PADDLE_API_KEY              a Paddle API key with transaction.read
//   JETLAG_LICENSE_SIGNING_KEY  the key `npm run license -- keygen` wrote
// The environment, price and public key come from design/product.json.

import product from '../../../design/product.json' with { type: 'json' }
import { publicKeyForSeed } from '../../licensing/license.mjs'
import { PADDLE_API, licenseForTransaction } from '../../licensing/sale.mjs'
import { TRANSACTION_ID } from '../../licensing/transaction.mjs'

export const config = { path: '/api/license' }

const json = (status, body) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { 'content-type': 'application/json', 'cache-control': 'no-store' },
  })

// What the page is told for each way a request can end.
const RESPONSES = {
  'bad-request': [400, { error: 'bad-request' }],
  'not-set-up': [503, { error: 'not-set-up' }],
  'not-found': [404, { error: 'not-found' }],
  unpaid: [202, { error: 'unpaid' }],
  'not-pro': [404, { error: 'not-found' }],
  'paddle-error': [502, { error: 'paddle-error' }],
}
const respond = (outcome) => json(...RESPONSES[outcome])

/** Whether this deployment can issue keys the app will accept. */
export function setUp(env, facts) {
  const seed = env.JETLAG_LICENSE_SIGNING_KEY?.trim()
  const ready = [
    Boolean(env.PADDLE_API_KEY),
    Boolean(facts.paddle?.priceId),
    Boolean(PADDLE_API[facts.paddle?.environment]),
    Boolean(seed) && Boolean(facts.licensePublicKey) && safePublicKey(seed) === facts.licensePublicKey,
  ]
  return ready.every(Boolean) ? { seed, apiKey: env.PADDLE_API_KEY, paddle: facts.paddle } : null
}

function safePublicKey(seed) {
  try {
    return publicKeyForSeed(seed)
  } catch {
    return null
  }
}

/** The request handler, with its surroundings passed in so tests can stand in for Paddle. */
export async function handle(request, { env, fetchImpl, facts }) {
  const txn = new URL(request.url).searchParams.get('txn') ?? ''
  if (!TRANSACTION_ID.test(txn)) return respond('bad-request')

  const settings = setUp(env, facts)
  if (!settings) return respond('not-set-up')

  const url = `${PADDLE_API[settings.paddle.environment]}/transactions/${txn}?include=customer`
  const reply = await fetchImpl(url, { headers: { authorization: `Bearer ${settings.apiKey}` } })
  if (reply.status === 404) return respond('not-found')
  if (!reply.ok) return respond('paddle-error')

  const { data } = await reply.json()
  const result = licenseForTransaction(data, { priceId: settings.paddle.priceId, seed: settings.seed })
  return result.key ? json(200, { key: result.key }) : respond(result.refused)
}

export default (request) => handle(request, { env: process.env, fetchImpl: fetch, facts: product })
