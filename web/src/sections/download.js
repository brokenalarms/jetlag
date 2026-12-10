import { renderLogo } from '../components/logo.js'
import { DOWNLOAD_URL } from '../content.js'

export const id = 'download'

export function render() {
  return /* html */`
    <section id="${id}" class="bg-ink text-paper">
      <div class="page-wrap flex flex-wrap items-center justify-between gap-8 py-20">
        <div class="flex items-center gap-[18px]">
          ${renderLogo(64, 'shrink-0')}
          <div>
            <h2 class="font-serif text-3xl font-semibold sm:text-[40px]">Every camera. <em class="font-normal text-accent-bright">One timeline.</em></h2>
            <p class="mt-1.5 text-paper/75">Free for macOS · Native on Apple Silicon · No subscription</p>
          </div>
        </div>
        <a href="${DOWNLOAD_URL}" target="_blank" rel="noopener noreferrer" class="inline-flex items-center gap-2 rounded-full bg-paper px-6 py-3.5 font-semibold text-ink no-underline transition-opacity hover:opacity-90">
          <svg width="16" height="16" viewBox="0 0 18 18" fill="none" aria-hidden="true"><path d="M9 1.5v11M4.5 8.5l4.5 4.5 4.5-4.5M2 15.5h14" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>
          Download free for macOS
        </a>
      </div>
    </section>
  `
}
