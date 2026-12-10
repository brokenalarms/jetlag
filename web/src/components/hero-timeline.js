/**
 * The hero picture: show, don't tell. Three camera lanes of thumbnails on a
 * 24-hour ruler, night shaded. The GoPro's clips start where its wrong clock
 * put them (a sunset shot in the middle of the night), then slide under the
 * same scenes from the phone and the drone. CSS in style.css loops it, and
 * shows the corrected state to people who ask for reduced motion.
 */
import { cameraToken, color } from './colors.js'

const X0 = 78          // x of 06:00
const PER_HOUR = 19
const START = 6
const W = 56
const H = 40
export const GOPRO_HOURS_OUT = 8
const OFFSET = GOPRO_HOURS_OUT * PER_HOUR

const x = h => X0 + (h - START) * PER_HOUR

export const LANES = [
  { label: 'iPhone', make: 'Apple', y: 64, clips: [[8.0, 'am'], [13.0, 'noon'], [18.5, 'dusk']] },
  { label: 'GoPro', make: 'GoPro', y: 136, clips: [[8.17, 'am'], [18.58, 'dusk']], moves: true },
  { label: 'DJI', make: 'DJI', y: 208, clips: [[13.17, 'noon'], [18.75, 'dusk']] },
]

// Illustration colours for the thumbnails' skies, suns and skylines.
const SCENES = {
  am: { sky: ['#BFD9E8', '#F7E3BE'], sun: '<circle cx="5.5" cy="24" r="4.3" fill="#FFE9A8"/>', city: '#7D7266' },
  noon: { sky: ['#9ED0F0', '#E6F4FC'], sun: '<circle cx="30" cy="7" r="4.5" fill="#FFE27A"/>', city: '#5F7C8E' },
  dusk: { sky: ['#5B3A78', '#E0637A', '#F6B35E'], sun: '<circle cx="41" cy="24" r="4.3" fill="#FFD27A"/>', city: '#3A2540' },
}
const SKYLINE = 'M0 26 L7 26 L7 17 L12 17 L12 26 L18 26 L18 12 L21 9 L24 12 L24 26 L31 26 L31 19 L37 19 L37 26 L46 26 L46 34 L0 34Z'

function defs() {
  return Object.entries(SCENES).map(([k, s]) => {
    const stops = s.sky.map((c, i) => `<stop offset="${i / (s.sky.length - 1)}" stop-color="${c}"/>`).join('')
    return `<linearGradient id="hs-sky-${k}" x1="0" y1="0" x2="0" y2="1">${stops}</linearGradient>`
      + `<symbol id="hs-scene-${k}" viewBox="0 0 46 34"><rect width="46" height="34" fill="url(#hs-sky-${k})"/>${s.sun}<path d="${SKYLINE}" fill="${s.city}"/></symbol>`
  }).join('')
}

function clip(cx, y, kind, make) {
  return `<g><use href="#hs-scene-${kind}" x="${cx.toFixed(1)}" y="${y}" width="${W}" height="${H}"/>`
    + `<rect x="${cx.toFixed(1)}" y="${y}" width="${W}" height="${H}" rx="3" fill="none" stroke="${color(cameraToken(make))}" stroke-width="3"/></g>`
}

export function renderHeroTimeline() {
  const ink = color('ink')
  const muted = color('ink-muted')
  const rule = color('rule')
  const accent = color('accent')
  const ok = color('ok')
  const end = x(30)

  const night = `<rect x="${x(21)}" y="38" width="${end - x(21)}" height="228" fill="${ink}" opacity=".07"/>`
  const ruler = [6, 12, 18, 24, 30].map(h =>
    `<text x="${x(h)}" y="30" text-anchor="middle" font-family="IBM Plex Mono, monospace" font-size="11" fill="${muted}">${String(h % 24).padStart(2, '0')}:00</text>`
    + `<line x1="${x(h)}" y1="38" x2="${x(h)}" y2="266" stroke="${rule}" stroke-dasharray="2 4"/>`).join('')
  const sx = x(15)
  const sun = `<circle cx="${sx}" cy="26" r="5" fill="${color('sun')}"/>` + [[1, 0], [-1, 0], [0, 1], [0, -1], [0.7, 0.7], [-0.7, 0.7], [0.7, -0.7], [-0.7, -0.7]]
    .map(([c, d]) => `<line x1="${(sx + 7.5 * c).toFixed(1)}" y1="${(26 + 7.5 * d).toFixed(1)}" x2="${(sx + 10 * c).toFixed(1)}" y2="${(26 + 10 * d).toFixed(1)}" stroke="${color('sun')}" stroke-width="1.6" stroke-linecap="round"/>`).join('')
  const moon = `<path d="M${x(27) + 1} 19 a7 7 0 1 0 6 11 a5.5 5.5 0 1 1 -6 -11z" fill="${muted}" opacity=".8"/>`
  const match = [8.1, 18.6].map(h =>
    `<line class="hs-match" x1="${(x(h) + W / 2).toFixed(1)}" y1="56" x2="${(x(h) + W / 2).toFixed(1)}" y2="262" stroke="${accent}" stroke-width="1.5" stroke-dasharray="3 3"/>`).join('')

  const lanes = LANES.map(({ label, make, y, clips, moves }) => {
    const camera = color(cameraToken(make))
    let out = `<line x1="${X0 - 4}" y1="${y + H + 10}" x2="${end + 4}" y2="${y + H + 10}" stroke="${rule}"/>`
      + `<rect x="0" y="${y + 10}" width="60" height="20" rx="10" fill="${camera}"/>`
      + `<text x="30" y="${y + 24}" text-anchor="middle" font-family="Inter Variable, Inter, sans-serif" font-size="11.5" font-weight="600" fill="#fff">${label}</text>`
    const shots = clips.map(([h, kind]) => clip(x(h), y, kind, make)).join('')
    if (!moves) return out + shots
    const ghosts = clips.map(([h]) =>
      `<rect x="${(x(h) + OFFSET - 4).toFixed(1)}" y="${y - 4}" width="${W + 8}" height="${H + 8}" rx="6" fill="none" stroke="${accent}" stroke-width="2" stroke-dasharray="5 4"/>`).join('')
    return out + `<g class="hs-ghost">${ghosts}</g><g class="hs-move" style="--hs-offset:${OFFSET}px">${shots}</g>`
  }).join('')

  const state = `<text class="hs-before" x="${end}" y="290" text-anchor="end" font-family="IBM Plex Mono, monospace" font-size="12" letter-spacing="1" fill="${accent}">AS THE CAMERAS RECORDED</text>`
    + `<text class="hs-after" x="${end}" y="290" text-anchor="end" font-family="IBM Plex Mono, monospace" font-size="12" letter-spacing="1" fill="${ok}">✓ WITH JETLAG</text>`

  return /* html */`
    <div class="panel px-5 pb-3.5 pt-5 shadow-[0_24px_48px_-32px_rgba(27,26,23,0.35)]">
      <svg viewBox="0 0 ${end + 10} 298" width="100%" class="block overflow-visible" role="img"
        aria-label="Clips from an iPhone, a GoPro and a drone. The GoPro clips start hours late, a sunset shown at night, then slide under the matching phone and drone shots.">
        <defs>${defs()}</defs>${night}${ruler}${sun}${moon}${match}${lanes}${state}
      </svg>
    </div>
  `
}
