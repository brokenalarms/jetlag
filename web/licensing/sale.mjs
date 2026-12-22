// A Jetlag Pro key for a Paddle sale.
//
// The key is signed from the transaction itself (its id, buyer and billing day),
// so asking again for the same paid transaction gives the same key: nothing is
// stored, and a buyer who comes back to /buy?txn=… sees their key again.

import { issueLicense } from './license.mjs'

// Paddle's statuses for a transaction that has been paid for.
export const PAID_STATUSES = ['paid', 'completed']



export const PADDLE_API = {
  sandbox: 'https://sandbox-api.paddle.com',
  production: 'https://api.paddle.com',
}

const isPaid = (transaction) => PAID_STATUSES.includes(transaction?.status)
const sellsPro = (priceId) => (transaction) =>
  (transaction?.items ?? []).some((item) => item?.price?.id === priceId)
const licensee = (customer) => customer?.name || customer?.email || undefined
const billingDay = (transaction) => (transaction.billed_at ?? transaction.created_at ?? '').slice(0, 10) || undefined

/**
 * The key for one Paddle transaction (fetched with include=customer), or why
 * there is none yet: `unpaid` while Paddle is still taking the payment, and
 * `not-pro` for a transaction that didn't buy Jetlag Pro.
 */
export function licenseForTransaction(transaction, { priceId, seed }) {
  const refusals = [
    [isPaid, 'unpaid'],
    [sellsPro(priceId), 'not-pro'],
  ]
  const refused = refusals.find(([passes]) => !passes(transaction))
  if (refused) return { refused: refused[1] }

  return {
    key: issueLicense({
      seed,
      id: transaction.id,
      to: licensee(transaction.customer),
      issued: billingDay(transaction),
    }),
  }
}
