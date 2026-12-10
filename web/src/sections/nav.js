import { renderLogo } from '../components/logo.js'
import { renderMobileNavMenu, renderMobileNavToggle } from '../components/mobile-nav.js'

/** In-page links shown in both the desktop bar and the mobile menu. */
export const NAV_LINKS = [
  { href: '#sync', label: 'Sync' },
  { href: '#organize', label: 'Organize' },
  { href: '#verify', label: 'Verify' },
  { href: '#how-it-works', label: 'How it works' },
  { href: '#pricing', label: 'Pricing' },
]

export function renderNav() {
  return /* html */`
    <nav class="sticky top-0 z-50 border-b border-rule bg-paper/90 backdrop-blur">
      <div class="page-wrap flex items-center justify-between gap-4 py-4">
        <a href="#" class="flex items-center gap-3 font-serif text-2xl font-semibold text-ink no-underline">
          ${renderLogo(34)}Jetlag
        </a>
        <div class="hidden items-center gap-8 text-[15px] text-ink-muted lg:flex">
          ${NAV_LINKS.map(({ href, label }) => `<a href="${href}" class="transition-colors hover:text-ink">${label}</a>`).join('')}
        </div>
        <div class="flex items-center gap-3">
          <a href="#download" class="btn-ink hidden sm:inline-flex">Download for Mac</a>
          ${renderMobileNavToggle()}
        </div>
      </div>
      ${renderMobileNavMenu(NAV_LINKS)}
    </nav>
  `
}
