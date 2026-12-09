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
      { title: 'One shared library, not a copy per project', description: 'All source footage lives in one library, by camera, then year, trip and day: Source Video / GoPro / 2025 / Japan / 2025-10-05, apart from any project. Projects reference it, so footage stays easy to reuse in the next edit instead of being duplicated into each one over time.' },
      { title: 'One workflow, every time', description: 'Jetlag gives you an opinionated workflow: every import runs the same steps in the same order, copying off the card, tagging with the camera, aligning the time and filing into the library. It looks the same after every trip.' },
      { title: 'Set up each camera once', description: 'Point Jetlag at a card and it reads which camera shot it. The profile keeps where the card mounts, which files to take, and the tags to add. After that, pick the profile for that camera, say where you shot, and go.' },
      { title: 'Gyroflow projects, made for you', description: 'For cameras that record gyro data, like GoPro and Insta360, Jetlag writes a Gyroflow stabilization project beside each clip with your zoom settings. Turn it on per camera; it needs Gyroflow installed.' },
    ],
  },
  {
    job: 'Verify',
    title: 'Make sure your card is backed up before you wipe it',
    features: [
      { title: 'Backed up everywhere you require', description: 'Choose where every file must make it to for your own peace of mind: a drive, a NAS, cloud storage, or all of them. Verify checks every file on the card against each one and lists anything missing. When every file is on every location, the card is safe to wipe.' },
      { title: 'Finds your files even after the import changed them', description: 'Verify compares the footage itself, so it still finds a clip that Jetlag renamed or rewrote, and can hash each copy against the card if you want certainty.' },
    ],
  },
]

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
            ${CAMERAS.map(({ name, token }) => /* html */`
              <span class="text-sm font-semibold" style="color: rgb(var(--${token}))" data-camera-token="${token}">${name}</span>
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
