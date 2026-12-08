import { renderSectionHeader } from '../components/section-header.js'
import { buildScenario, renderInteractiveTimeline } from '../components/timeline.js'

export const id = 'problem'

// Clip fields: time (HH:MM), day (0-based, 0=same day as first clip),
// tz (display string), correct (bool), file (label), color (blue|green|purple).
// Bar positions are derived automatically by the timeline component.
export const SCENARIOS = [
  {
    num: '01',
    title: 'Filmed in Amsterdam, flew to Seoul, shot the next morning',
    body: `You film in Amsterdam at 2pm (+02:00), fly overnight to Seoul (+09:00), and shoot the next morning at 9am — but the GoPro was never updated. Seoul's 9am stores as 02:07 Amsterdam time: it lands on the right day but 7 hours too early, as if you filmed in the middle of the night.`,
    before: {
      // GoPro still on +02:00: Seoul 09:07 local = 02:07 Amsterdam time, day 1 (next day)
      clips: [
        { day: 0, time: '14:12', tz: '[+02:00]',    correct: true,  file: 'amsterdam_day1.MP4', color: 'blue'  },
        { day: 1, time: '02:07', tz: '[+02:00  ✗]', correct: false, file: 'seoul_day2.MP4',     color: 'green' },
      ],
      caption: 'Seoul appears 7 hours too early — camera clock never left +02:00',
    },
    after: {
      // Corrected: Seoul day 1 (next day), 09:07 +09:00
      clips: [
        { day: 0, time: '14:12', tz: '[+02:00]', correct: true, file: 'amsterdam_day1.MP4', color: 'blue'  },
        { day: 1, time: '09:07', tz: '[+09:00]', correct: true, file: 'seoul_day2.MP4',     color: 'green' },
      ],
      caption: 'Seoul correctly placed: 9am the next morning, after Amsterdam',
    },
  },
  {
    num: '02',
    title: 'GoPro shot ten minutes after iPhone — appearing seven hours later',
    body: `You shoot a market stall on your iPhone at 08:00, then pull out the GoPro ten minutes later. GoPro doesn't embed a timezone in DateTimeOriginal. Editors that date clips by when the file was created, or fall back to it when they can't read the capture time, use the moment you copied the SD card — hours after the fact. The right time is in the file; it just needs pairing with your timezone.`,
    before: {
      clips: [
        { day: 0, time: '08:00', tz: '[+08:00]',   correct: true,  file: 'IMG_0812.MOV', color: 'green' },
        { day: 0, time: '15:43', tz: '[no tz  ✗]', correct: false, file: 'GH012345.MP4', color: 'blue'  },
      ],
      caption: '7h 43m gap — GoPro birth time set at copy, not at capture',
    },
    after: {
      clips: [
        { day: 0, time: '08:00', tz: '[+08:00]', correct: true, file: 'IMG_0812.MOV', color: 'green' },
        { day: 0, time: '08:10', tz: '[+08:00]', correct: true, file: 'GH012345.MP4', color: 'blue'  },
      ],
      caption: 'GoPro lands 10 minutes after iPhone, exactly as shot',
    },
  },
  {
    num: '03',
    title: 'A time zone your editor can\'t read',
    body: `Your iPhone stores its time zone with every clip. Many cameras leave it out, or write it in a custom format your editor doesn't recognize. Either way the editor guesses, picks the zone you are editing in, and back home in London a Tokyo sunset clip (18:09, +09:00) lands at 03:09 the next morning, nine hours after the phone clip filmed beside it.`,
    before: {
      clips: [
        { day: 0, time: '18:07', tz: '[+09:00]',        correct: true,  file: 'IMG_1204.MOV', color: 'green'  },
        { day: 1, time: '03:09', tz: '[read as London  ✗]', correct: false, file: 'C0042.MP4',    color: 'purple' },
      ],
      caption: 'Camera clip lands 9 hours late — its time zone unread, guessed as London',
    },
    after: {
      clips: [
        { day: 0, time: '18:07', tz: '[+09:00]', correct: true, file: 'IMG_1204.MOV', color: 'green'  },
        { day: 0, time: '18:09', tz: '[+09:00]', correct: true, file: 'C0042.MP4',    color: 'purple' },
      ],
      caption: 'Both clips land at the same Tokyo sunset',
    },
  },
]

export function render() {
  return /* html */`
    <section id="${id}" class="py-24 px-6">
      <div class="mx-auto max-w-5xl">

        ${renderSectionHeader({
          label: 'The Problem',
          title: 'Cameras lie about time',
          intro: "Every camera stores timestamps differently — different fields, different timezone handling, different filesystem quirks. The result is always the same: footage from the same shoot scattered hours apart in your editor's timeline.",
          className: 'mb-16',
        })}

        <!-- Scenarios -->
        <div class="space-y-14 max-w-3xl mx-auto">
          ${SCENARIOS.map((s, idx) => /* html */`
            <div>
              <div class="mb-5 flex gap-3 items-start">
                <span class="mt-0.5 flex-shrink-0 font-mono text-xs font-bold text-neon-green-400/80 border border-neon-green-500/25 rounded px-1.5 py-0.5 leading-tight">${s.num}</span>
                <div>
                  <h3 class="text-base font-semibold text-white mb-1.5">${s.title}</h3>
                  <p class="text-sm leading-relaxed text-white/50 max-w-2xl">${s.body}</p>
                </div>
              </div>
              ${renderInteractiveTimeline(buildScenario(s.before, s.after), idx)}
            </div>
          `).join('')}
        </div>

        <!-- What Jetlag actually fixes -->
        <div class="mt-14 max-w-3xl mx-auto rounded-2xl border border-white/8 bg-white/3 px-6 py-5 space-y-2">
          <p class="text-sm leading-relaxed text-white/55">
            <span class="font-semibold text-white/70">What actually gets corrected.</span>
            Jetlag fixes timezone labelling relative to UTC — a clip shot at 10am in Seoul is stamped
            10:00+09:00 (01:00 UTC). It will display as 10am in Seoul, 2am in Berlin, 6pm the day before
            in New York — wherever your editor's timezone is set. Clips slot into the timeline at the
            moment they were captured, correctly relative to each other.
          </p>
          <p class="text-sm leading-relaxed text-white/55">
            What metadata can't tell you: if a camera clock was set to the wrong hour — not just the wrong
            timezone — nothing in the file says by how much. If you know the drift, one time offset shifts the whole batch.
          </p>
        </div>

      </div>
    </section>
  `
}
