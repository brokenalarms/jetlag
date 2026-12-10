/**
 * The page, top to bottom.
 *
 * SECTIONS is the single list of content sections in page order. Each section
 * module exports its anchor `id` and a `render()` that returns
 * `<section id="${id}">…</section>`. screenshot.js reads the same list.
 */
import { renderNav } from './sections/nav.js'
import * as hero from './sections/hero.js'
import * as principles from './sections/principles.js'
import * as sync from './sections/sync.js'
import * as organize from './sections/organize.js'
import * as verify from './sections/verify.js'
import * as audience from './sections/audience.js'
import * as howItWorks from './sections/how-it-works.js'
import * as pricing from './sections/pricing.js'
import * as download from './sections/download.js'
import { renderFooter } from './sections/footer.js'
import { renderBackToTop, initBackToTop } from './components/back-to-top.js'
import { initMobileNav } from './components/mobile-nav.js'
import { initTimeline } from './components/timeline.js'

export const SECTIONS = [hero, principles, sync, organize, verify, audience, howItWorks, pricing, download]

export function renderPage() {
  return [
    renderNav(),
    '<main>',
    ...SECTIONS.map(section => section.render()),
    '</main>',
    renderFooter(),
    renderBackToTop(),
  ].join('')
}

export function initPage() {
  // Content marked .fade-on-scroll fades in as it scrolls into view.
  const observer = new IntersectionObserver(
    entries => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          entry.target.classList.add('in-view')
          observer.unobserve(entry.target)
        }
      })
    },
    { threshold: 0.1 }
  )
  document.querySelectorAll('.fade-on-scroll').forEach(el => observer.observe(el))

  initTimeline(document.querySelector('.timeline-interactive'), sync.SCENARIOS)
  initMobileNav()
  initBackToTop()
}
