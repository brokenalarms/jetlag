/**
 * Asks /api/license for the key to a transaction. Paddle can report a checkout
 * completed a moment before the payment shows as paid, so an `unpaid` answer is
 * asked again, a few times, before the page gives up and shows how to get help.
 */
export const RETRY = { attempts: 8, delayMs: 2000 }

const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

export async function askForKey(txn, { fetchImpl, retry = RETRY, sleep = wait }) {
  for (let attempt = 1; attempt <= retry.attempts; attempt += 1) {
    const reply = await fetchImpl(`/api/license?txn=${encodeURIComponent(txn)}`).catch(() => null)
    const body = await reply?.json().catch(() => ({})) ?? {}
    if (reply?.ok && body.key) return { key: body.key }
    if (body.error !== 'unpaid') return { error: body.error ?? 'network' }
    await sleep(retry.delayMs)
  }
  return { error: 'unpaid' }
}
