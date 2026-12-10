import { renderLogo } from '../components/logo.js'
import { REPO_URL, SUPPORT_URL } from '../content.js'

export function renderFooter() {
  return /* html */`
    <footer class="border-t border-rule">
      <div class="page-wrap flex flex-col items-center justify-between gap-6 py-12 sm:flex-row">
        <div class="flex items-center gap-2 font-serif text-lg font-semibold">${renderLogo(24)}Jetlag</div>
        <div class="flex items-center gap-8 text-sm text-ink-muted">
          <a href="#sync" class="transition-colors hover:text-ink">Features</a>
          <a href="#pricing" class="transition-colors hover:text-ink">Pricing</a>
          <a href="${REPO_URL}" target="_blank" rel="noopener noreferrer" class="transition-colors hover:text-ink">GitHub</a>
          <a href="${SUPPORT_URL}" target="_blank" rel="noopener noreferrer" class="transition-colors hover:text-ink">Support</a>
        </div>
        <p class="text-xs text-ink-muted">&copy; ${new Date().getFullYear()} Jetlag. Made for filmmakers.</p>
      </div>
    </footer>
  `
}
