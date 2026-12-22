// Fonts are self-hosted, as on the home page.
import '@fontsource-variable/fraunces/standard.css'
import '@fontsource-variable/inter/wght.css'
import '@fontsource/ibm-plex-mono/400.css'
import '../style.css'

import { PADDLE } from '../content.js'
import { renderStep } from './render.js'
import { askForKey } from './key.js'
import { TRANSACTION_ID } from '../../licensing/transaction.mjs'

const app = document.getElementById('app')
const show = (step, data) => { app.innerHTML = renderStep(step, data) }

async function deliver(txn) {
  show('waiting')
  history.replaceState(null, '', `/buy?txn=${encodeURIComponent(txn)}`)
  const result = await askForKey(txn, { fetchImpl: fetch })
  show(result.key ? 'key' : 'failed', { key: result.key, txn })
}

function openCheckout() {
  window.Paddle.Checkout.open({ items: [{ priceId: PADDLE.priceId, quantity: 1 }] })
}

function start() {
  const asked = new URLSearchParams(location.search).get('txn') ?? ''
  const txn = TRANSACTION_ID.test(asked) ? asked : null
  const onSale = Boolean(PADDLE.clientToken && PADDLE.priceId && window.Paddle)
  if (txn) return deliver(txn)
  if (!onSale) return show('notOnSale')

  if (PADDLE.environment === 'sandbox') window.Paddle.Environment.set('sandbox')
  window.Paddle.Initialize({
    token: PADDLE.clientToken,
    eventCallback: (event) => {
      if (event.name === 'checkout.completed') deliver(event.data.transaction_id)
    },
  })
  show('ready')
  openCheckout()
}

app.addEventListener('click', (event) => {
  const action = event.target.closest('[data-action]')?.dataset.action
  if (action === 'checkout') openCheckout()
  if (action === 'copy') navigator.clipboard.writeText(app.querySelector('[data-key]').value)
})

document.addEventListener('DOMContentLoaded', start)
