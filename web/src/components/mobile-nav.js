/**
 * Mobile navigation: a hamburger toggle in the nav bar and a drop-down menu
 * under it, shown below the `lg` breakpoint only.
 *
 * render*() return markup; initMobileNav() wires the toggle once it is in the DOM.
 */
const TOGGLE_ID = 'nav-toggle'
const MENU_ID = 'nav-mobile-menu'

export function renderMobileNavToggle() {
  return /* html */`
    <button class="flex h-10 w-10 items-center justify-center rounded-full border border-rule text-ink transition-colors hover:border-ink lg:hidden" id="${TOGGLE_ID}" aria-label="Menu" aria-controls="${MENU_ID}" aria-expanded="false">
      <svg width="18" height="18" viewBox="0 0 18 18" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" class="nav-icon-open">
        <path d="M3 5h12M3 9h12M3 13h12" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
      </svg>
      <svg width="18" height="18" viewBox="0 0 18 18" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" class="nav-icon-close hidden">
        <path d="M5 5l8 8M13 5l-8 8" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
      </svg>
    </button>
  `
}

/** links: [{ href, label }] */
export function renderMobileNavMenu(links) {
  return /* html */`
    <div id="${MENU_ID}" class="hidden border-t border-rule bg-paper lg:hidden">
      <div class="flex flex-col gap-1 px-6 py-4">
        ${links.map(({ href, label }) => /* html */`
          <a href="${href}" class="nav-mobile-link rounded-lg px-4 py-3 text-base text-ink-muted transition-colors hover:bg-ink/5 hover:text-ink">${label}</a>
        `).join('')}
        <div class="mt-2 border-t border-rule pt-3 sm:hidden">
          <a href="#download" class="btn-ink w-full">Download for Mac</a>
        </div>
      </div>
    </div>
  `
}

export function initMobileNav() {
  const toggle = document.getElementById(TOGGLE_ID)
  const menu = document.getElementById(MENU_ID)
  if (!toggle || !menu) return

  const iconOpen = toggle.querySelector('.nav-icon-open')
  const iconClose = toggle.querySelector('.nav-icon-close')

  toggle.addEventListener('click', () => {
    const isOpen = !menu.classList.contains('hidden')
    menu.classList.toggle('hidden', isOpen)
    toggle.setAttribute('aria-expanded', String(!isOpen))
    iconOpen.classList.toggle('hidden', !isOpen)
    iconClose.classList.toggle('hidden', isOpen)
  })

  // Close menu on link click
  menu.querySelectorAll('a[href^="#"]').forEach(link => {
    link.addEventListener('click', () => {
      menu.classList.add('hidden')
      toggle.setAttribute('aria-expanded', 'false')
      iconOpen.classList.remove('hidden')
      iconClose.classList.add('hidden')
    })
  })
}
