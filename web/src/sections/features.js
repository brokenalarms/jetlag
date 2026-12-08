import { renderSectionHeader } from '../components/section-header.js'

/**
 * Features grouped under the three principles in docs/product-brief.md (sync,
 * organize, verify), each led by the outcome it gives.
 */
const groups = [
  {
    job: 'Sync',
    title: 'Every camera, interleaved',
    features: [
      { title: 'Left a camera in the wrong time zone?', description: 'It happens on every trip. Tell Jetlag the zone you were shooting in and it aligns every file from every camera, so phone, GoPro and drone clips appear interleaved in your editor in the order they were shot. No offsets to work out, no clips to drag by hand.' },
      { title: 'Right in Final Cut, straight away', description: 'Jetlag writes the dates Final Cut Pro reads for "Content Created", so clips sort correctly the moment you import them.' },
    ],
  },
  {
    job: 'Organize',
    title: 'One library for all your footage',
    features: [
      { title: 'One source of truth, never locked in a project', description: 'Every import lands in one source library, by camera, then year, trip and day: Source Video / GoPro / 2025 / Japan / 2025-10-05. Every project imports from it by reference, so a clip shot for one edit is just as easy to find for the next.' },
      { title: 'One workflow, every time', description: 'Jetlag is opinionated: every import runs the same steps in the same order, copying off the card, tagging with the camera, aligning the time and filing into the library. It looks the same after every trip.' },
      { title: 'Set up each camera once', description: 'A profile remembers where the card mounts, which files to take and the camera to tag them with. After that, an import is pick the profile, pick where you were, go.' },
    ],
  },
  {
    job: 'Verify',
    title: 'No guesswork before you wipe',
    features: [
      { title: 'Backed up everywhere you require', description: 'Choose the locations every file must be on: a drive, a NAS, both, or more. Verify checks every file on the card against each one and lists anything missing. When every file is on every location, the card is safe to wipe.' },
      { title: 'Finds your files even after the import changed them', description: 'Verify compares the footage itself, so it still finds a clip that Jetlag renamed or rewrote, and can hash each copy against the card if you want certainty.' },
    ],
  },
]

export const id = 'features'

export function render() {
  return /* html */`
    <section id="${id}" class="py-24 px-6 bg-white/[0.02]">
      <div class="mx-auto max-w-6xl">
        ${renderSectionHeader({
          label: 'Features',
          title: 'From card to cut, and a card safe to wipe',
          intro: 'Sync, organize, verify: the three jobs every multi-camera trip needs, done the same way every time.',
          introClass: 'max-w-xl text-base text-white/50',
        })}

        <div class="grid gap-10 md:grid-cols-3">
          ${groups.map((g, i) => /* html */`
            <div class="fade-on-scroll border-t border-accent/40 pt-6">
              <p class="text-xs font-semibold uppercase tracking-widest text-accent">${String(i + 1).padStart(2, '0')} · ${g.job}</p>
              <h3 class="mt-2 text-xl font-semibold text-white">${g.title}</h3>
              <dl class="mt-6 space-y-6">
                ${g.features.map(f => /* html */`
                  <div>
                    <dt class="text-base font-semibold text-white">${f.title}</dt>
                    <dd class="mt-1.5 text-sm leading-relaxed text-white/60">${f.description}</dd>
                  </div>
                `).join('')}
              </dl>
            </div>
          `).join('')}
        </div>

        <!-- Camera logos strip -->
        <div class="mt-14 text-center">
          <p class="text-xs uppercase tracking-widest text-white/55 font-medium mb-6">Works with footage from</p>
          <div class="flex flex-wrap items-center justify-center gap-8">
            ${['GoPro', 'iPhone', 'DJI', 'Insta360', 'Fujifilm', 'Sony', 'Canon'].map(cam => /* html */`
              <span class="text-sm font-semibold text-white/55">${cam}</span>
            `).join('')}
          </div>
        </div>

        <!-- Import by reference callout -->
        <div class="mt-10 rounded-2xl border border-accent/20 bg-accent/5 p-6">
          <div class="flex gap-4 items-start">
            <div class="feature-icon flex-shrink-0">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
                <path d="M10 6v4M10 14h.01" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
                <circle cx="10" cy="10" r="8" stroke="currentColor" stroke-width="1.5"/>
              </svg>
            </div>
            <div>
              <h3 class="text-base font-semibold text-white mb-1.5">Always import by reference in your video editor</h3>
              <p class="text-sm leading-relaxed text-white/50">
                Jetlag only writes metadata — it never re-encodes your video. Keep it that way
                in your editor too: some editors, including Final Cut Pro with Sony MP4s, re-encode footage
                during a standard library import, silently stripping embedded gyro stabilisation data and
                lens metadata that Gyroflow Toolbox and other plugins depend on. Import by reference instead
                (uncheck <span class="text-white/70 font-medium">"Copy to Library"</span> in FCP's import
                dialog) to keep your files exactly as shot, with all metadata intact.
              </p>
            </div>
          </div>
        </div>

      </div>
    </section>
  `
}
