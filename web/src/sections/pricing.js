import { renderSectionHeader } from '../components/section-header.js'
import { BUY_URL, FREE_FILE_LIMIT, PRICE } from '../content.js'

const FREE = [
  'Sync, organize and verify',
  'Profiles for every camera you own',
  'Preview every change before it applies',
  'Verify with no file limit',
  `Up to ${FREE_FILE_LIMIT} files per import`,
]

const PRO = [
  'Everything in Free',
  'Unlimited files per import',
  'All future updates',
  'Priority support',
]

const FAQ = [
  [`What is the ${FREE_FILE_LIMIT}-file limit?`, `The free version imports up to ${FREE_FILE_LIMIT} files per run. For most day trips with one or two cameras, that's plenty. Verify has no limit. Pro removes the import limit entirely.`],
  ['Is it really a one-time purchase?', 'Yes. Pay once, use Jetlag Pro forever. No monthly fee, no annual renewal.'],
  ['Does it run natively on Apple Silicon?', 'Yes, no Rosetta. Jetlag is a native SwiftUI app, not a web page in a window.'],
  ['Can I try it before buying?', `Yes. Download the free version and run it on your footage. Everything works; you're only limited to ${FREE_FILE_LIMIT} files per run.`],
]

const tick = (text, accent) => /* html */`
  <li class="flex gap-2.5 text-[15px] leading-normal"><span class="${accent ? 'text-accent' : 'text-ink'}" aria-hidden="true">✓</span><span>${text}</span></li>
`

export const id = 'pricing'

export function render() {
  return /* html */`
    <section id="${id}" class="border-t border-rule bg-paper-raised">
      <div class="page-wrap py-24">
        <div class="text-center">
          ${renderSectionHeader({ kicker: 'PRICING', title: 'Pay once. Use it forever.' })}
        </div>
        <div class="mx-auto mt-11 grid max-w-[820px] gap-6 md:grid-cols-2">
          <div class="flex flex-col rounded-[10px] border border-rule bg-paper p-[30px]">
            <h3 class="font-serif text-[22px] font-semibold">Jetlag</h3>
            <p class="mb-[18px] mt-1.5 font-serif text-5xl font-semibold">Free</p>
            <ul class="flex flex-1 flex-col gap-2">${FREE.map(t => tick(t, false)).join('')}</ul>
            <a href="#download" class="btn-outline mt-7 w-full">Download free</a>
          </div>
          <div class="flex flex-col rounded-[10px] border-2 border-accent bg-paper p-[29px]">
            <h3 class="font-serif text-[22px] font-semibold">Jetlag Pro</h3>
            <p class="mb-[18px] mt-1.5 font-serif text-5xl font-semibold">${PRICE} <span class="font-sans text-base font-normal text-ink-muted">one time</span></p>
            <ul class="flex flex-1 flex-col gap-2">${PRO.map(t => tick(t, true)).join('')}</ul>
            <a href="${BUY_URL}" class="btn-primary mt-7 w-full">Buy Jetlag Pro</a>
            <p class="mt-3 text-center text-xs text-ink-muted">Secure checkout via Paddle. Instant license delivery.</p>
          </div>
        </div>
        <p class="mx-auto mt-8 max-w-xl text-center text-sm text-ink-muted">Already purchased? Activate your license in the app under <strong class="font-semibold text-ink">Settings → License</strong>, or enter your key when prompted.</p>
        <dl class="mx-auto mt-16 grid max-w-[820px] gap-x-10 gap-y-6 sm:grid-cols-2">
          ${FAQ.map(([q, a]) => `<div class="point"><dt>${q}</dt><dd>${a}</dd></div>`).join('')}
        </dl>
      </div>
    </section>
  `
}
