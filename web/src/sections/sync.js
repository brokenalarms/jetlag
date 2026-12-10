import { renderPoint, renderSectionHeader } from '../components/section-header.js'
import { renderTimeline } from '../components/timeline.js'

export const id = 'sync'

const h = (hours, minutes = 0) => hours * 60 + minutes
const DAY = 24 * 60

/**
 * Three ways a clip ends up at the wrong time. Times are minutes from Monday
 * 00:00; `fixed` is a clip that is already right, `moving` the one Jetlag
 * corrects, from where its camera put it (`before`) to when it was shot (`after`).
 * `token` is the camera's colour from design/tokens.json.
 */
export const SCENARIOS = [
  {
    label: '01 · Camera left in the old time zone',
    start: h(12), span: DAY, tick: h(3),
    body: 'You film in Amsterdam at 2pm, fly overnight to Seoul and shoot the next morning at 9am, but the GoPro still thinks it is in Amsterdam. Its Seoul clip lands 7 hours too early, as if you filmed in the middle of the night.',
    fixed: { file: 'amsterdam_day1.MP4', min: h(14, 12), cam: 'GoPro', token: 'camera-gopro' },
    moving: { file: 'seoul_day2.MP4', before: DAY + h(2, 7), after: DAY + h(9, 7), cam: 'GoPro', token: 'camera-gopro' },
    beforeCaption: 'The Seoul clip sits at 02:07, seven hours too early: the camera clock never left Amsterdam time.',
    afterCaption: 'The Seoul clip moves to 09:07 the next morning, after Amsterdam, as shot.',
  },
  {
    label: '02 · Clip dated when the card was copied',
    start: h(7), span: h(10), tick: h(1),
    body: 'You shoot a market stall on your phone at 8:00, then on the GoPro ten minutes later. In editors that date clips by when the file was created, the GoPro clip shows up nearly eight hours later, at the time you copied the card.',
    fixed: { file: 'IMG_0812.MOV', min: h(8), cam: 'iPhone', token: 'camera-apple' },
    moving: { file: 'GH012345.MP4', before: h(15, 43), after: h(8, 10), cam: 'GoPro', token: 'camera-gopro' },
    beforeCaption: 'The GoPro clip sits 7 h 43 m after the phone clip it was shot with.',
    afterCaption: 'The GoPro clip lands ten minutes after the phone clip, exactly as shot.',
  },
  {
    label: '03 · Time zone your editor can’t read',
    start: h(15), span: h(15), tick: h(3),
    body: 'Your iPhone records its time zone. Your Sony leaves it out, or writes it in a custom format your editor doesn’t recognize. Either way the editor guesses, picks the zone you edit in, and back home in London a Tokyo sunset clip lands nine hours after the phone clip filmed beside it.',
    fixed: { file: 'IMG_1204.MOV', min: h(18, 7), cam: 'iPhone', token: 'camera-apple' },
    moving: { file: 'C0042.MP4', before: DAY + h(3, 9), after: h(18, 9), cam: 'Sony', token: 'camera-sony' },
    beforeCaption: 'The Sony clip sits at 03:09 the next morning, read as London time.',
    afterCaption: 'Sony and iPhone land at the same Tokyo sunset.',
  },
]

export function render() {
  return /* html */`
    <section id="${id}" class="border-y border-rule bg-paper-raised">
      <div class="page-wrap py-24">
        <div class="flex flex-wrap items-end justify-between gap-14">
          <div class="min-w-0 flex-[1_1_520px]">
            ${renderSectionHeader({
              kicker: '01 · SYNC',
              title: 'Every camera, interleaved',
              lede: 'Cameras keep their own clocks, and on every trip one of them is left in the wrong time zone. You tell Jetlag the zone you were shooting in. It works out the rest from each file, so clips from every camera appear interleaved in your editor in the order they were shot.',
            })}
          </div>
          <dl class="flex flex-[0_1_380px] flex-col gap-3.5">
            ${renderPoint('No offsets to work out', 'You never correct a clip by hand. One answer, where you were, covers every clip you shot there.')}
            ${renderPoint('Fixed once, in the file', 'The corrected time is written into each file, so it holds in every project and every editor that opens it. Nothing to fix again next time.')}
          </dl>
        </div>
        <div class="mt-14">${renderTimeline(SCENARIOS)}</div>
      </div>
    </section>
  `
}
