// The checkout: /buy opens Paddle, and /api/license turns a paid Paddle
// transaction into a Jetlag Pro key. The key is signed from the transaction, so
// nothing is stored and asking twice gives the same key. These tests stand in for
// Paddle and check what a buyer is given at each step: a key only for a paid
// transaction that bought Pro, read from Paddle and never from the browser's word.
import { describe, expect, test, vi } from 'vitest'
import { publicKeyForSeed, verifyLicense } from '../licensing/license.mjs'
import { FIXTURE_SEED } from '../licensing/cli.mjs'
import { licenseForTransaction } from '../licensing/sale.mjs'
import { handle, setUp } from '../netlify/functions/license.mjs'
import { askForKey } from '../src/buy/key.js'
import { renderStep } from '../src/buy/render.js'

const PRICE_ID = 'pri_01jetlagpro'
const TXN = 'txn_01abcdefghij'
const publicKey = publicKeyForSeed(FIXTURE_SEED)
const facts = { licensePublicKey: publicKey, paddle: { environment: 'sandbox', priceId: PRICE_ID } }
const env = { PADDLE_API_KEY: 'pdl_test', JETLAG_LICENSE_SIGNING_KEY: FIXTURE_SEED }

const transaction = (overrides = {}) => ({
  id: TXN,
  status: 'completed',
  billed_at: '2026-12-22T04:40:00Z',
  created_at: '2026-12-22T04:39:00Z',
  items: [{ price: { id: PRICE_ID }, quantity: 1 }],
  customer: { name: 'Ana Buyer', email: 'ana@example.com' },
  ...overrides,
})

describe('a key for a Paddle transaction', () => {
  const sign = (t) => licenseForTransaction(t, { priceId: PRICE_ID, seed: FIXTURE_SEED })

  test('a paid Pro transaction gets a key the app accepts, naming the buyer', () => {
    const { key } = sign(transaction())
    expect(verifyLicense(key, publicKey)).toMatchObject({ id: TXN, to: 'Ana Buyer', issued: '2026-12-22' })
  })

  // A buyer who comes back to /buy?txn=… must see the key they were given.
  test('asking twice for the same transaction gives the same key', () => {
    expect(sign(transaction()).key).toBe(sign(transaction()).key)
  })

  test('a buyer with no name is shown by their email', () => {
    const { key } = sign(transaction({ customer: { name: null, email: 'ana@example.com' } }))
    expect(verifyLicense(key, publicKey).to).toBe('ana@example.com')
  })

  test.each(['paid', 'completed'])('a %s transaction counts as paid', (status) => {
    expect(sign(transaction({ status })).key).toBeTruthy()
  })

  test.each(['draft', 'ready', 'billed', 'past_due', 'canceled'])('a %s transaction gets no key yet', (status) => {
    expect(sign(transaction({ status }))).toEqual({ refused: 'unpaid' })
  })

  test('a transaction for something else gets no key', () => {
    expect(sign(transaction({ items: [{ price: { id: 'pri_other' } }] }))).toEqual({ refused: 'not-pro' })
  })
})

describe('whether a deployment can issue keys', () => {
  test('ready when Paddle and the signing key are set and match the app', () => {
    expect(setUp(env, facts)).toMatchObject({ seed: FIXTURE_SEED, apiKey: 'pdl_test' })
  })

  test.each([
    ['no Paddle API key', { ...env, PADDLE_API_KEY: '' }, facts],
    ['no signing key', { ...env, JETLAG_LICENSE_SIGNING_KEY: '' }, facts],
    ['a signing key the app would refuse', env, { ...facts, licensePublicKey: publicKeyForSeed(Buffer.alloc(32, 7).toString('base64')) }],
    ['no price', env, { ...facts, paddle: { ...facts.paddle, priceId: '' } }],
    ['an unknown environment', env, { ...facts, paddle: { ...facts.paddle, environment: 'staging' } }],
  ])('not ready with %s', (_, e, f) => {
    expect(setUp(e, f)).toBeNull()
  })
})

describe('GET /api/license', () => {
  const request = (txn) => new Request(`https://getjetlag.app/api/license?txn=${encodeURIComponent(txn)}`)
  const paddleReturning = (status, body) => vi.fn(async () => new Response(JSON.stringify(body), { status }))
  const call = (txn, fetchImpl, overrides = {}) => handle(request(txn), { env, fetchImpl, facts, ...overrides })

  test('reads the transaction from Paddle and answers with its key', async () => {
    const fetchImpl = paddleReturning(200, { data: transaction() })
    const reply = await call(TXN, fetchImpl)
    expect(reply.status).toBe(200)
    expect(verifyLicense((await reply.json()).key, publicKey).id).toBe(TXN)
    const [url, init] = fetchImpl.mock.calls[0]
    expect(url).toBe(`https://sandbox-api.paddle.com/transactions/${TXN}?include=customer`)
    expect(init.headers.authorization).toBe('Bearer pdl_test')
  })

  // Anything but a Paddle id never reaches Paddle or the page.
  test.each(['', 'txn_../../customers', '../etc', 'TXN_01ABCDEFGHIJ'])('refuses %j without asking Paddle', async (txn) => {
    const fetchImpl = vi.fn()
    expect((await call(txn, fetchImpl)).status).toBe(400)
    expect(fetchImpl).not.toHaveBeenCalled()
  })

  test.each([
    ['a payment still going through', 200, { data: transaction({ status: 'billed' }) }, 202, 'unpaid'],
    ['a transaction Paddle does not know', 404, {}, 404, 'not-found'],
    ['a transaction for something else', 200, { data: transaction({ items: [] }) }, 404, 'not-found'],
    ['Paddle failing', 500, {}, 502, 'paddle-error'],
  ])('answers %s', async (_, paddleStatus, body, status, error) => {
    const reply = await call(TXN, paddleReturning(paddleStatus, body))
    expect([reply.status, (await reply.json()).error]).toEqual([status, error])
  })

  test('says it is not set up, without asking Paddle, before keys can be issued', async () => {
    const fetchImpl = vi.fn()
    const reply = await call(TXN, fetchImpl, { env: {} })
    expect([reply.status, (await reply.json()).error]).toEqual([503, 'not-set-up'])
    expect(fetchImpl).not.toHaveBeenCalled()
  })
})

describe('the checkout page asking for its key', () => {
  const replies = (...bodies) => {
    const queue = bodies.map(([status, body]) => new Response(JSON.stringify(body), { status }))
    return vi.fn(async () => queue.shift())
  }
  const ask = (fetchImpl) => askForKey(TXN, { fetchImpl, retry: { attempts: 3, delayMs: 0 }, sleep: async () => {} })

  test('asks again while the payment is going through, then shows the key', async () => {
    const fetchImpl = replies([202, { error: 'unpaid' }], [200, { key: 'JL1.a.b' }])
    expect(await ask(fetchImpl)).toEqual({ key: 'JL1.a.b' })
    expect(fetchImpl).toHaveBeenCalledTimes(2)
  })

  test('stops at once on any other answer', async () => {
    const fetchImpl = replies([404, { error: 'not-found' }])
    expect(await ask(fetchImpl)).toEqual({ error: 'not-found' })
    expect(fetchImpl).toHaveBeenCalledTimes(1)
  })

  test('gives up after its tries', async () => {
    const fetchImpl = replies(...Array(3).fill([202, { error: 'unpaid' }]))
    expect(await ask(fetchImpl)).toEqual({ error: 'unpaid' })
  })

  test('a lost connection is reported, not thrown', async () => {
    expect(await ask(vi.fn(async () => { throw new Error('offline') }))).toEqual({ error: 'network' })
  })
})

describe('the checkout page', () => {
  // The key and the transaction id are put into the page as text, never as markup.
  test('shows a key and an id as text', () => {
    const html = renderStep('key', { key: '<img src=x onerror=alert(1)>' }) + renderStep('failed', { txn: '<b>x</b>' })
    expect(html).not.toContain('<img src=x')
    expect(html).not.toContain('<b>x</b>')
  })

  test('says Pro is not on sale until Paddle is set up', () => {
    expect(renderStep('notOnSale')).toContain('isn’t on sale yet')
  })
})
