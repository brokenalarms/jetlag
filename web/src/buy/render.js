/**
 * The checkout page, /buy, one screen per step of buying Jetlag Pro. main.js
 * decides the step; each renders the whole card, so the page never shows two
 * steps at once.
 *
 * A buyer who comes back to /buy?txn=… lands on the key again: it is signed from
 * the transaction, so asking twice gives the same key.
 */
import { renderLogo } from '../components/logo.js'
import { FREE_FILE_LIMIT, PRICE, SUPPORT_URL } from '../content.js'

// Text that came from the address bar or the network, made safe to put in HTML.
const escape = (text) => String(text).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`)

const card = (body) => /* html */`
  <main class="page-wrap flex min-h-screen items-center justify-center py-16">
    <div class="w-full max-w-[520px] rounded-[10px] border border-rule bg-paper p-[30px]">
      <a href="/" class="flex items-center gap-2 font-serif text-lg font-semibold text-ink no-underline">${renderLogo(24)}Jetlag</a>
      ${body}
    </div>
  </main>
`

const heading = (text) => `<h1 class="mt-6 font-serif text-3xl font-semibold leading-tight">${text}</h1>`
const note = (text) => `<p class="mt-3 text-ink-muted">${text}</p>`
const support = (txn) =>
  `<a href="${SUPPORT_URL}" target="_blank" rel="noopener noreferrer" class="text-accent">ask for help</a>${txn ? ` and include <code class="font-mono text-sm">${escape(txn)}</code>` : ''}`

export const STEPS = {
  notOnSale: () => card(`
    ${heading('Jetlag Pro isn’t on sale yet')}
    ${note(`The free version runs every step on up to ${FREE_FILE_LIMIT} files at a time. Check back soon.`)}
    <a href="/#download" class="btn-outline mt-7 w-full">Download free</a>
  `),

  ready: () => card(`
    ${heading('Jetlag Pro')}
    ${note(`${PRICE} once, for every file in every run. Paddle takes the payment and any sales tax.`)}
    <button type="button" data-action="checkout" class="btn-primary mt-7 w-full">Buy Jetlag Pro</button>
  `),

  waiting: () => card(`
    ${heading('Getting your license key…')}
    ${note('Paddle is finishing your payment. This usually takes a few seconds.')}
  `),

  key: ({ key }) => card(`
    ${heading('Thank you. Here’s your key')}
    ${note('In Jetlag, open <strong class="font-semibold text-ink">Settings → License</strong>, paste it and press Activate. It works offline, on every Mac you use.')}
    <textarea readonly rows="4" data-key class="mt-6 w-full resize-none rounded-md border border-rule bg-paper-raised p-3 font-mono text-sm text-ink">${escape(key)}</textarea>
    <button type="button" data-action="copy" class="btn-primary mt-4 w-full">Copy key</button>
    <p class="mt-4 text-sm text-ink-muted">Keep this page’s address, or Paddle’s receipt email, to find it again.</p>
  `),

  failed: ({ txn }) => card(`
    ${heading('We couldn’t get your key')}
    ${note(`Your payment is safe with Paddle. Please ${support(txn)}, and you’ll have your key the same day.`)}
  `),
}

export const renderStep = (step, data = {}) => STEPS[step](data)
