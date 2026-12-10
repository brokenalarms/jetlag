import { renderPoint, renderSectionHeader } from '../components/section-header.js'
import { treeRow } from './principles.js'

export const id = 'organize'

const LIBRARY = [
  treeRow(0, '▾ Source Video/', { strong: true }),
  treeRow(1, '▾ GoPro/', { make: 'GoPro' }), treeRow(2, '▾ 2025/'), treeRow(3, '▾ Japan/'),
  treeRow(4, '2025-10-05/', { note: '12 clips', strong: true }), treeRow(4, '2025-10-06/', { note: '20 clips', strong: true }),
  treeRow(3, '▸ Portugal/', { note: '64 clips' }),
  treeRow(1, '▾ iPhone/', { make: 'Apple' }), treeRow(2, '▾ 2025/'), treeRow(3, '▾ Japan/'),
  treeRow(4, '2025-10-05/', { note: '31 clips', strong: true }), treeRow(3, '▸ Portugal/', { note: '118 clips' }),
  treeRow(1, '▸ DJI/', { make: 'DJI', note: '41 clips' }),
  treeRow(1, '▸ Insta360/', { make: 'Insta360', note: '27 clips' }),
  treeRow(1, '▸ Sony A7 IV/', { make: 'Sony', note: '212 clips' }),
].join('')

const PROJECTS = [['Japan vlog', '…/Japan/'], ['Best of 2025', '…/2025/'], ['Drone reel', 'DJI/']]

/** Every import, the same steps in the same order. */
export const IMPORT_STEPS = [
  { title: 'Copy off the card', text: 'Into a working folder. The card itself is left as it was.' },
  { title: 'Tag with the camera', text: 'Finder tags, plus make and model written into files that lack them.' },
  { title: 'Align the time', text: 'Where you were, applied to every file in that import.' },
  { title: 'File into the library', text: 'Camera / year / trip / day, the same path every time.' },
  { title: 'Gyroflow project', text: 'A stabilization project beside each clip with gyro data.', optional: true },
  { title: 'Archive the card folder', text: 'Renamed and moved aside, so the next card starts clean.', optional: true },
]

export function render() {
  return /* html */`
    <section id="${id}">
      <div class="page-wrap py-24">
        <div class="flex flex-wrap items-start gap-16">
          <div class="min-w-0 flex-[1_1_460px]">
            ${renderSectionHeader({
              kicker: '02 · ORGANIZE',
              title: 'One library for all your footage',
              lede: 'Jetlag gives you an opinionated workflow, not a toolbox. Every import runs the same steps and files footage the same way, so your files are always where you expect them.',
            })}
            <dl class="mt-8">
              ${renderPoint('One shared library, not a copy per project', 'All source footage lives in one library, by camera, then year, trip and day, apart from any project. Projects reference it, so footage stays easy to reuse in the next edit instead of being duplicated into each one over time.')}
            </dl>
          </div>
          <div class="grid min-w-0 flex-[1_1_520px] items-center gap-6 sm:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)]">
            <div class="panel px-6 py-5 font-mono text-[13px] leading-[1.7]">${LIBRARY}</div>
            <div class="flex flex-col gap-3">
              <p class="label">PROJECTS · BY REFERENCE</p>
              ${PROJECTS.map(([name, source]) => /* html */`
                <div class="panel px-4 py-3">
                  <p class="font-serif text-[19px] font-semibold">${name}</p>
                  <p class="mt-1 font-mono text-xs text-ink-muted">references ${source}</p>
                </div>
              `).join('')}
            </div>
          </div>
        </div>

        <div class="mt-24 flex flex-wrap items-center gap-16">
          <figure class="m-0 min-w-0 flex-[1.25_1_560px]">
            <div class="app-shot overflow-hidden rounded-xl px-1 py-2.5">
              <img src="/app-profiles.png" width="1520" height="565" loading="lazy" class="block h-auto w-full"
                alt="A camera profile in Jetlag: the camera read from the files, file types, tags, and Gyroflow settings">
            </div>
          </figure>
          <div class="min-w-0 flex-[1_1_380px]">
            <h3 class="font-serif text-[34px] font-semibold leading-[1.1] tracking-[-0.01em]">Set up each camera once</h3>
            <p class="lede max-w-[460px]">Point Jetlag at a card and it reads which camera shot it. The profile keeps the rest: where the card mounts, which files to take, the tags to add, and where that camera’s footage lives in the library.</p>
            <dl class="mt-7 flex flex-col gap-3.5">
              ${renderPoint('Then every import is quick', 'Pick the profile for that camera, say where you shot, and go.')}
              ${renderPoint('Gyroflow projects, made for you', 'For cameras that record gyro data, like GoPro and Insta360, Jetlag writes a Gyroflow stabilization project beside each clip with your zoom settings, ready to open. Turn it on per camera; it needs Gyroflow installed.')}
            </dl>
          </div>
        </div>

        <div class="mt-20">
          <p class="label mb-3.5 tracking-[0.12em]">EVERY IMPORT, THE SAME STEPS IN THE SAME ORDER</p>
          <ol class="import-steps panel gap-y-px overflow-hidden">
            ${IMPORT_STEPS.map((s, i) => /* html */`
              <li class="flex min-w-0 flex-col gap-2 px-5 py-[22px] shadow-[-1px_-1px_0_rgb(var(--rule))]">
                <p class="font-mono text-xs text-accent">${String(i + 1).padStart(2, '0')}${s.optional ? '<span class="tracking-[0.08em] text-ink-muted"> · OPTIONAL</span>' : ''}</p>
                <p class="text-[15.5px] font-semibold leading-snug">${s.title}</p>
                <p class="text-[13.5px] leading-normal text-ink-muted">${s.text}</p>
              </li>
            `).join('')}
          </ol>
        </div>
      </div>
    </section>
  `
}
