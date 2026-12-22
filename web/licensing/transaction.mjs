// Paddle's own transaction ids, and nothing else, are looked up or shown back.
// Shared by the checkout page and /api/license, so neither trusts any other text.
export const TRANSACTION_ID = /^txn_[a-z0-9]{10,40}$/
