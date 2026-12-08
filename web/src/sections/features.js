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
      { title: 'Each file judged on its own evidence', description: 'A timestamp that carries its zone beats one known to be UTC, which beats a date in the filename, which beats a camera clock nothing backs up. GoPro, iPhone, DJI, Insta360 and Fujifilm each store time differently; Jetlag reads what each file actually holds. A file that is already right is left alone.' },
      { title: 'The right zone on every side of the trip', description: 'Name the zone or just the country. Zones resolve per file, so a trip that crosses a daylight-saving change gets both sides right. Jetlag relabels the zone without moving the moment; if a camera clock drifted, one offset shifts the whole batch.' },
      { title: '"Content Created" your editor believes', description: 'Writes the metadata dates and the macOS file birth time together, the pair Final Cut Pro reads for "Content Created" on the import screen and in the browser.' },
    ],
  },
  {
    job: 'Organize',
    title: 'Footage filed the same way every time',
    features: [
      { title: 'Filed by the day it was shot', description: 'Moves each clip into YYYY/Trip/YYYY-MM-DD folders by its corrected date, tags it in Finder with the camera, and cleans up the folders it empties. One file at a time, so an interrupted run picks up where it stopped.' },
      { title: 'A profile per camera', description: 'Where the card mounts, which files count as media, the sidecars that travel with them, the camera name to write in. Jetlag checks that each file came from that camera before it writes anything.' },
      { title: 'Gyroflow projects, ready to open', description: 'Writes a .gyroflow stabilization project beside every clip with gyro data, for the Gyroflow Toolbox plugin. Clips without gyro data are passed over.' },
    ],
  },
  {
    job: 'Verify',
    title: 'Wipe the card with proof',
    features: [
      { title: 'Every file, on every backup', description: 'Point Verify at a card and tick your backup locations: drives and network shares, as many as you mirror to. It finds each file on each location even after Jetlag renamed it and rewrote its metadata, because it compares the footage itself rather than the name or every byte. Anything not provably on every location is listed. Nothing passes on a guess.' },
      { title: 'Hashes when you want them', description: 'Optionally hash every copy and compare it with the card, so a copy that is the right size but damaged is caught before the card is the only good one left.' },
      { title: 'Nothing you cannot undo', description: 'The card is never written to: Jetlag works on copies, previews every change before it applies, and records each file\'s original name and times inside the file. Archive Source moves the card\'s folder aside only after every file made it through.' },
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
          intro: 'Three jobs every multi-camera trip needs done the same way every time: get each clip\'s time right, file it, and know it is backed up.',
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
