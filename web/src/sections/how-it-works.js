import { renderSectionHeader } from '../components/section-header.js'

const steps = [
  {
    number: '01',
    title: 'Plug in the card',
    description: 'Or point Jetlag at any folder of footage or photos. The camera profile says which files to take.',
  },
  {
    number: '02',
    title: 'One time zone at a time',
    description: 'Pick the profile for that camera and the time zone or country you shot in, plus a trip name if you want one. If a card spans several time zones, move each zone’s clips into its own folder and import each folder in turn.',
  },
  {
    number: '03',
    title: 'Preview, then apply',
    description: 'See every change before anything happens. Apply copies each file off the card, aligns its time and files it in the same folders as every other trip.',
  },
  {
    number: '04',
    title: 'Verify, then wipe',
    description: 'Once your backups have run, Verify checks every file on the card is on every location you require. When it says so, format the card. No guesswork.',
  },
  {
    number: '05',
    title: 'Import to your editor',
    description: 'Import the dated folders by reference. Footage from every camera appears interleaved on the timeline, in the order it was shot.',
  },
]

export const id = 'how-it-works'

export function render() {
  return /* html */`
    <section id="${id}">
      <div class="page-wrap pb-[88px] pt-24">
        ${renderSectionHeader({ kicker: 'HOW IT WORKS', title: 'From card to cut in five steps' })}
        <ol class="mt-11 grid gap-7 sm:grid-cols-2 lg:grid-cols-5">
          ${steps.map(s => /* html */`
            <li class="border-t-2 border-ink pt-4">
              <p class="font-mono text-[13px] text-accent">${s.number}</p>
              <h3 class="mb-1.5 mt-2 font-serif text-[22px] font-semibold leading-tight">${s.title}</h3>
              <p class="text-[15px] leading-relaxed text-ink-muted">${s.description}</p>
            </li>
          `).join('')}
        </ol>
      </div>
    </section>
  `
}
