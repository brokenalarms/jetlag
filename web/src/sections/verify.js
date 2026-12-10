import { renderPoint, renderSectionHeader } from '../components/section-header.js'

export const id = 'verify'

const LOCATIONS = [
  { name: 'Working drive', kind: 'LOCAL', path: '/Volumes/Working/Source Video' },
  { name: 'NAS', kind: 'NETWORK', path: 'nas.local:/media/Source Video' },
  { name: 'Google Drive', kind: 'LOCAL', path: '~/Google Drive/Source Video' },
]

// One row per file on the card: is it on each location, and did its hash match.
const CARD = [
  ['GH012345.MP4', true, true, true, true],
  ['GH012346.MP4', true, true, true, true],
  ['IMG_0812.MOV', true, true, true, true],
  ['IMG_0813.MOV', true, true, true, true],
  ['DJI_0011.MP4', true, true, false, null],
]

function cell(found) {
  if (found) return '<td class="py-1.5 text-ok">✓</td>'
  return '<td class="py-1.5 font-semibold text-accent">Missing</td>'
}

function hashCell(match) {
  return match === null ? '<td class="py-1.5 text-ink-muted">—</td>' : '<td class="py-1.5 text-ok">hash ✓</td>'
}

export function render() {
  const missing = CARD.filter(([, ...found]) => found.slice(0, LOCATIONS.length).includes(false)).length
  return /* html */`
    <section id="${id}" class="border-y border-rule bg-paper-raised">
      <div class="page-wrap flex flex-wrap items-start gap-16 py-24">
        <div class="min-w-0 flex-[1_1_440px]">
          ${renderSectionHeader({
            kicker: '03 · VERIFY',
            title: 'Make sure your card is backed up before you wipe it',
            lede: 'Choose where every file must make it to for your own peace of mind: a drive, a NAS, cloud storage, or all of them. Verify checks every file on the card against each one and lists anything missing. When every file is on every location, the card is safe to wipe. Until then, it is not.',
          })}
          <div class="mt-8 rounded-[10px] border border-rule bg-paper px-5 pb-1 pt-2">
            <p class="label py-2">REQUIRED LOCATIONS</p>
            <ul>
              ${LOCATIONS.map(l => /* html */`
                <li class="flex items-center gap-3 border-t border-rule py-2.5">
                  <span class="flex h-[18px] w-[18px] items-center justify-center rounded bg-ink text-xs text-paper" aria-hidden="true">✓</span>
                  <span class="min-w-0 flex-1"><span class="block text-[15px] font-semibold">${l.name}</span><span class="block truncate font-mono text-xs text-ink-muted">${l.path}</span></span>
                  <span class="rounded-full border border-rule px-2 py-0.5 font-mono text-[11px] tracking-[0.08em] text-ink-muted">${l.kind}</span>
                </li>
              `).join('')}
            </ul>
          </div>
        </div>
        <div class="min-w-0 flex-[1_1_560px]">
          <div class="overflow-x-auto rounded-[10px] border border-rule bg-paper px-5 py-5 sm:px-6">
            <div class="mb-3 flex items-baseline justify-between gap-3">
              <p class="font-serif text-[22px] font-semibold">Card check</p>
              <p class="font-mono text-xs text-ink-muted">/Volumes/Untitled</p>
            </div>
            <table class="w-full min-w-[460px] table-fixed border-collapse text-left font-mono text-[13px] sm:text-sm">
              <colgroup><col class="w-[30%]">${LOCATIONS.map(() => '<col>').join('')}<col class="w-[16%]"></colgroup>
              <thead>
                <tr class="align-bottom text-[11.5px] leading-tight tracking-[0.06em] text-ink-muted">
                  <th class="pb-1.5 pr-2 font-medium">ON CARD</th>
                  ${LOCATIONS.map(l => `<th class="pb-1.5 pr-2 font-medium">${l.name.toUpperCase()}</th>`).join('')}
                  <th class="pb-1.5 font-medium">HASH</th>
                </tr>
              </thead>
              <tbody>
                ${CARD.map(([file, ...found]) => /* html */`
                  <tr class="border-t border-rule"><td class="py-1.5">${file}</td>${found.slice(0, LOCATIONS.length).map(cell).join('')}${hashCell(found[LOCATIONS.length])}</tr>
                `).join('')}
              </tbody>
            </table>
            <div class="mt-4 flex flex-wrap justify-between gap-3 border-t border-rule pt-3.5 font-mono text-[13px]">
              <span class="text-ink-muted">${CARD.length} files on card · ${CARD.length - missing} on every location</span>
              <span class="font-semibold text-accent">${missing} needs attention · not safe to wipe yet</span>
            </div>
          </div>
          <dl class="mt-5 grid gap-4 sm:grid-cols-2">
            ${renderPoint('Finds files the import changed', 'Verify compares the footage itself, so it still finds a clip Jetlag renamed or rewrote.')}
            ${renderPoint('Hashes when you want certainty', 'Optionally hash every copy against the card, to catch a copy that is the right size but damaged.')}
          </dl>
        </div>
      </div>
    </section>
  `
}
