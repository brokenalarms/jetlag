import { cameraToken } from '../components/colors.js'

/**
 * The three principles in docs/product-brief.md (sync, organize, verify), one
 * card each with a small picture of what it does and a link to its section.
 */

/**
 * Cameras in the "works with footage from" strip, each in its camera colour.
 * The token is design/tokens.json's camera-<make>, the same colour the app gives
 * that camera; the make is what cameras write into files, so the iPhone is Apple.
 */
export const CAMERAS = [
  { name: 'GoPro', token: 'camera-gopro' },
  { name: 'iPhone', token: 'camera-apple' },
  { name: 'DJI', token: 'camera-dji' },
  { name: 'Insta360', token: 'camera-insta360' },
  { name: 'Fujifilm', token: 'camera-fujifilm' },
  { name: 'Sony', token: 'camera-sony' },
  { name: 'Canon', token: 'camera-canon' },
]

const fill = make => `rgb(var(--${cameraToken(make)}))`

function miniSync() {
  const blocks = (y, list) => list.map(([x, w, make, wrong]) =>
    `<rect x="${x}" y="${y}" width="${w}" height="14" rx="3" style="fill: ${fill(make)}"${wrong ? ' class="stroke-accent" stroke-width="2" stroke-dasharray="3 2"' : ''}/>`).join('')
  const legend = [['GoPro', 'GoPro'], ['iPhone', 'Apple'], ['DJI', 'DJI']].map(([name, make]) =>
    `<span class="inline-flex items-center gap-1.5"><span class="h-2.5 w-2.5 rounded-[3px]" style="background: ${fill(make)}"></span>${name}</span>`).join('')
  return /* html */`
    <svg width="100%" viewBox="0 0 300 104" class="block font-sans text-[10px]" aria-hidden="true">
      <text x="0" y="11" class="fill-ink-muted" letter-spacing=".08em">BEFORE</text><line x1="0" y1="32" x2="300" y2="32" class="stroke-rule"/>
      ${blocks(25, [[8, 34, 'GoPro'], [52, 26, 'Apple'], [96, 40, 'GoPro'], [236, 30, 'DJI', true], [272, 24, 'DJI', true]])}
      <text x="300" y="54" text-anchor="end" class="fill-accent">one camera in the wrong time zone</text>
      <text x="0" y="74" class="fill-ink-muted" letter-spacing=".08em">AFTER</text><line x1="0" y1="95" x2="300" y2="95" class="stroke-rule"/>
      ${blocks(88, [[8, 34, 'GoPro'], [46, 30, 'DJI'], [80, 26, 'Apple'], [110, 40, 'GoPro'], [154, 24, 'DJI']])}
    </svg>
    <div class="mt-2 flex gap-3.5 font-mono text-[11px] text-ink-muted">${legend}</div>
  `
}

export function treeRow(indent, text, { note = '', strong = false, make = null } = {}) {
  const style = make ? ` style="color: ${fill(make)}"` : ''
  const weight = make ? 'font-semibold' : ''
  const tone = make ? '' : strong ? 'text-ink' : 'text-ink-muted'
  return `<div class="flex justify-between gap-3" style="padding-left: ${indent}rem"><span class="${tone} ${weight}"${style}>${text}</span><span class="text-ink-muted">${note}</span></div>`
}

function miniOrganize() {
  const chip = t => `<span class="whitespace-nowrap rounded-full border-[1.5px] border-rule px-2.5 py-0.5 text-ink">${t}</span>`
  return /* html */`
    <div class="font-mono text-[12.5px] leading-normal">
      ${treeRow(0, '▾ Source Video/', { strong: true })}
      ${treeRow(1, '▾ GoPro/2025/Japan/')}${treeRow(3, '2025-10-05/', { note: '12 clips', strong: true })}
      ${treeRow(1, '▾ iPhone/2025/Japan/')}${treeRow(3, '2025-10-05/', { note: '31 clips', strong: true })}
      ${treeRow(1, '▾ DJI/2025/Japan/')}${treeRow(3, '2025-10-05/', { note: '6 clips', strong: true })}
      <div class="mt-2.5 flex flex-wrap items-center gap-2 border-t border-dashed border-rule pt-2.5">
        ${chip('Japan vlog')}${chip('Best of 2025')}<span class="text-ink-muted">↑ import by reference</span>
      </div>
    </div>
  `
}

function miniVerify() {
  const ok = '<td class="py-1.5 text-ok">✓</td>'
  const rows = [['GH012345.MP4', ok, ok], ['IMG_0812.MOV', ok, ok], ['DJI_0011.MP4', ok, '<td class="py-1.5 font-semibold text-accent">Missing</td>']]
  return /* html */`
    <table class="w-full table-fixed border-collapse text-left font-mono text-[12.5px]">
      <colgroup><col class="w-[40%]"><col><col></colgroup>
      <tr class="align-bottom text-[11px] tracking-[0.06em] text-ink-muted"><th class="pb-1.5 font-medium">ON CARD</th><th class="pb-1.5 font-medium">WORKING DRIVE</th><th class="pb-1.5 font-medium">NAS</th></tr>
      ${rows.map(([f, ...cells]) => `<tr class="border-t border-rule"><td class="py-1.5">${f}</td>${cells.join('')}</tr>`).join('')}
    </table>
    <p class="mt-2.5 font-mono text-[12.5px] font-semibold text-accent">1 needs attention · not safe to wipe yet</p>
  `
}

const CARDS = [
  { anchor: 'sync', label: '01 · SYNC', picture: miniSync, title: 'Every camera, interleaved',
    text: 'Left a camera in the wrong time zone? Say where you were, and every clip lines up in your editor in the order it was shot.' },
  { anchor: 'organize', label: '02 · ORGANIZE', picture: miniOrganize, title: 'One library for all your footage',
    text: 'Every import lands in one source library, by camera, then year, trip and day. Every project imports from it by reference.' },
  { anchor: 'verify', label: '03 · VERIFY', picture: miniVerify, title: 'Backed up before you wipe',
    text: 'Choose the backups every file must be on. Verify checks each file against each one. When all pass, wipe the card.' },
]

export const id = 'principles'

export function render() {
  return /* html */`
    <section id="${id}" class="border-t border-rule" aria-label="What Jetlag does">
      <div class="page-wrap py-20">
        <div class="grid gap-12 md:grid-cols-3 md:gap-10">
          ${CARDS.map(c => /* html */`
            <div class="principle fade-on-scroll flex flex-col border-t-2 border-ink pt-[18px]">
              <p class="font-mono text-xs tracking-[0.1em] text-accent">${c.label}</p>
              <div class="mb-[18px] mt-4 md:min-h-[150px]">${c.picture()}</div>
              <h3 class="mb-2 font-serif text-[28px] font-semibold leading-tight">${c.title}</h3>
              <p class="flex-grow text-[15px] leading-relaxed text-ink-muted">${c.text}</p>
              <a href="#${c.anchor}" class="mt-4 text-[15px] font-semibold text-accent">See how ↓</a>
            </div>
          `).join('')}
        </div>
        <div class="mt-16 flex flex-wrap items-center justify-center gap-x-8 gap-y-3">
          <p class="label w-full text-center sm:w-auto">WORKS WITH FOOTAGE FROM</p>
          ${CAMERAS.map(({ name, token }) => `<span class="text-[15px] font-semibold" style="color: rgb(var(--${token}))" data-camera-token="${token}">${name}</span>`).join('')}
        </div>
      </div>
    </section>
  `
}
