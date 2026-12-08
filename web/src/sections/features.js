import { renderSectionHeader } from '../components/section-header.js'

/**
 * Features grouped by the three jobs Jetlag does, so the main benefit (getting
 * every clip's time right) leads instead of sharing equal weight with the rest.
 */
const groups = [
  {
    job: 'Sync',
    title: 'Every clip at its real moment',
    features: [
      { title: 'Camera-aware timestamp fixing', description: 'Understands GoPro FAT quirks, iPhone UTC offsets, DJI timezone handling, and Insta360 INSV files. Reads EXIF DateTimeOriginal as the source of truth — never overwrites it.' },
      { title: '"Content Created" sync', description: 'Sets both the EXIF Keys:CreationDate field and the macOS file birth time — the two timestamps that populate "Content Created" on import and in the media browser.' },
    ],
  },
  {
    job: 'Organize',
    title: 'Footage filed the same way every time',
    features: [
      { title: 'Smart date-based organization', description: 'Moves files into YYYY/GROUP/YYYY-MM-DD folders automatically. Cleans up empty source directories. Processes files alphabetically so interrupted runs are safely resumable.' },
      { title: 'Camera profiles', description: 'Save per-camera settings: file extensions, import directory, EXIF make/model filters, Gyroflow presets. Switch between GoPro, iPhone, drone, and cinema with one click.' },
    ],
  },
  {
    job: 'Check and stabilize',
    title: 'Ready for the edit, nothing left to chance',
    features: [
      { title: 'Dry-run mode', description: 'Preview every change before it happens. See exactly which fields will be written, which files will move, and what the final timestamps will be — without touching a single file.' },
      { title: 'Gyroflow project generation', description: 'Automatically creates .gyroflow project files for the Gyroflow Toolbox plugin on footage with embedded gyro data. Non-fatal when gyro data is absent.' },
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
          title: 'Everything your pipeline needs',
          intro: 'Built for working filmmakers who shoot with multiple cameras and need footage to cut together without the manual timestamp headache.',
          introClass: 'max-w-xl text-base text-white/50',
        })}

        <div class="grid gap-10 md:grid-cols-3">
          ${groups.map((g, i) => /* html */`
            <div class="fade-on-scroll border-t border-accent/40 pt-6">
              <p class="text-xs font-semibold uppercase tracking-widest text-accent">${String(i + 1).padStart(2, '0')} · ${g.job}</p>
              <h3 class="font-display mt-2 text-xl font-semibold text-white">${g.title}</h3>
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
            ${['GoPro', 'iPhone', 'DJI', 'Insta360', 'Sony', 'Canon'].map(cam => /* html */`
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
                Jetlag only writes timestamp metadata — it never re-encodes your video. Keep it that way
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
