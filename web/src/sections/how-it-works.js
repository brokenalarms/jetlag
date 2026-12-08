import { renderSectionHeader } from '../components/section-header.js'

const steps = [
  {
    number: '01',
    title: 'Plug in the card',
    description: 'Or point Jetlag at any folder of footage or photos. The camera profile says which files to take and which sidecars go with them.',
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
    <section id="${id}" class="py-24 px-6">
      <div class="mx-auto max-w-5xl">
        ${renderSectionHeader({
          label: 'How it works',
          title: 'From card to cut in five steps',
        })}

        <div class="relative">
          <!-- Connecting line -->
          <div class="absolute left-[26px] top-12 bottom-12 w-px bg-gradient-to-b from-accent/50 via-neon-green-500/30 to-transparent hidden sm:block"></div>

          <div class="space-y-8">
            ${steps.map((step, i) => /* html */`
              <div class="flex gap-6 group">
                <div class="relative flex-shrink-0 z-10">
                  <div class="flex h-[52px] w-[52px] items-center justify-center rounded-xl border font-mono text-sm font-bold bg-neutral-950
                    ${i % 2 === 0
                      ? 'border-accent/50 text-accent'
                      : 'border-neon-green-500/50 text-neon-green-400'}">
                    ${step.number}
                  </div>
                </div>
                <div class="pt-3 pb-2">
                  <h3 class="text-base font-semibold text-white mb-1.5">${step.title}</h3>
                  <p class="text-sm leading-relaxed text-white/50 max-w-lg">${step.description}</p>
                </div>
              </div>
            `).join('')}
          </div>
        </div>

        <!-- Workflow diagram note -->
        <div class="mt-14 rounded-2xl border border-white/8 bg-white/4 p-6">
          <p class="text-xs uppercase tracking-widest text-white/55 font-medium mb-4">Pipeline overview</p>
          <div class="flex flex-wrap items-center gap-2 text-sm">
            ${['Copy from card', 'Tag', 'Set timestamps', 'File by date', 'Gyroflow', 'Archive source'].map((step, i, arr) => /* html */`
              <span class="rounded-lg border px-3 py-1.5 text-xs font-medium
                ${i % 2 === 0
                  ? 'border-accent/20 bg-accent/8 text-accent/80'
                  : 'border-neon-green-500/20 bg-neon-green-500/8 text-neon-green-300/80'}">${step}</span>
              ${i < arr.length - 1 ? '<span class="text-white/55 text-xs">→</span>' : ''}
            `).join('')}
          </div>
          <p class="mt-4 text-xs text-white/55">
            Copying, timestamps and filing run every time; tagging, Gyroflow and archiving the source
            are yours to switch off. The source is only read: every change is made to the copies.
          </p>
        </div>
      </div>
    </section>
  `
}
