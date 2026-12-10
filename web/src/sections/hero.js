import { renderHeroTimeline } from '../components/hero-timeline.js'
import { PRICE } from '../content.js'

export const id = 'hero'

// Meridians and parallels of a globe, faint behind the headline.
function renderGlobe() {
  const meridians = [80, 190, 300, 420, 560, 720].map((rx, i) =>
    `<ellipse cx="720" cy="430" rx="${rx}" ry="560" fill="none" stroke="currentColor" stroke-opacity="0.16" stroke-width="1.2"${i % 2 ? ' stroke-dasharray="6 7"' : ''}/>`).join('')
  const parallels = Array.from({ length: 9 }, (_, i) => 70 + i * 90).map(y =>
    `<line x1="0" y1="${y}" x2="1440" y2="${y}" stroke="currentColor" stroke-opacity="0.10"/>`).join('')
  return `<svg width="1440" height="880" class="pointer-events-none absolute left-1/2 top-0 -translate-x-1/2 text-globe" aria-hidden="true">${parallels}${meridians}</svg>`
}

export function render() {
  return /* html */`
    <section id="${id}" class="relative overflow-hidden">
      ${renderGlobe()}
      <div class="page-wrap relative flex flex-wrap items-start gap-16 pb-24 pt-16 sm:pt-[88px]">
        <div class="min-w-0 flex-[1_1_520px]">
          <p class="kicker">FOR FOOTAGE THAT CROSSES TIME ZONES</p>
          <h1 class="mt-5 font-serif text-[44px] font-semibold leading-none tracking-[-0.02em] min-[400px]:text-[52px] sm:text-[80px] xl:text-[92px]">
            Every camera. <br><em class="font-normal text-accent">One timeline.</em>
          </h1>
          <p class="mt-7 max-w-[560px] text-xl leading-relaxed text-ink-muted">
            Left a camera in the wrong time zone? Tell Jetlag where you were, and clips from every camera line up correctly again in your editor.
          </p>
          <div class="mt-9 flex flex-wrap gap-3.5">
            <a href="#download" class="btn-primary">Download free for macOS</a>
            <a href="#pricing" class="btn-outline">Pro, one-time ${PRICE}</a>
          </div>
          <p class="mt-5 text-[13px] text-ink-muted">Native on Apple Silicon · No subscription</p>
        </div>
        <div class="min-w-0 flex-[1_1_460px]">${renderHeroTimeline()}</div>
      </div>
    </section>
  `
}
