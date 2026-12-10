/**
 * The Sync section's interactive timeline.
 *
 * Each scenario puts two clips on a clock: one already right, one where its
 * camera put it. The slider moves the wrong one from where the camera put it
 * (`before`) to where it was shot (`after`); a dashed ghost stays at the
 * camera's position so the move reads. Times are minutes from midnight of the
 * first day.
 *
 * renderTimeline() returns the markup for the first scenario, so the page works
 * pre-rendered; initTimeline() wires the tabs and the slider.
 */

/** Left offset, as a percentage of the track, for a time in this scenario. */
export function position(minutes, scenario) {
  return 5 + ((minutes - scenario.start) / scenario.span) * 75
}

const DAYS = ['Mon', 'Tue', 'Wed']

/** "Tue 09:07" for minutes counted from Monday 00:00. */
export function formatTime(minutes) {
  const m = Math.round(minutes)
  const day = Math.floor(m / 1440)
  const rest = ((m % 1440) + 1440) % 1440
  const hh = String(Math.floor(rest / 60)).padStart(2, '0')
  const mm = String(rest % 60).padStart(2, '0')
  return `${DAYS[day]} ${hh}:${mm}`
}

/** Where the moving clip sits with the slider at `progress` (0–100). */
export function movingTime(scenario, progress) {
  const { before, after } = scenario.moving
  return before + (after - before) * (progress / 100)
}

/** Hour labels across the track, every `tick` minutes. */
export function ticks(scenario) {
  const out = []
  for (let m = scenario.start, i = 0; m <= scenario.start + scenario.span; m += scenario.tick, i++) {
    const [day, clock] = formatTime(m).split(' ')
    out.push({ left: position(m, scenario), label: formatTime(m), day, clock, odd: i % 2 === 1 })
  }
  return out
}

export function caption(scenario, progress) {
  return progress >= 100 ? `✓ ${scenario.afterCaption}` : scenario.beforeCaption
}

const pct = n => `${n.toFixed(2)}%`
const swatch = token => `<span class="h-2.5 w-2.5 rounded-[3px]" style="background: rgb(var(--${token}))"></span>`

function bar(clip, minutes, extraClass = '') {
  return /* html */`
    <div class="tl-bar ${extraClass} absolute top-3 flex h-10 flex-col justify-center overflow-hidden whitespace-nowrap rounded-md px-2.5 font-mono text-[11px] leading-snug text-white"
      style="left: ${pct(position(minutes, clip.scenario))}; background: rgb(var(--${clip.token}))">
      <span class="tl-file">${clip.file}</span>
      <span><span class="tl-time">${formatTime(minutes)}</span><span class="tl-cam"> · ${clip.cam}</span></span>
    </div>
  `
}

/** The part of the card that changes with the scenario. */
export function renderStage(scenario, progress = 0) {
  const fixed = { ...scenario.fixed, scenario }
  const moving = { ...scenario.moving, scenario }
  const cameras = [...new Map([fixed, moving].map(c => [c.cam, c.token]))]
  const done = progress >= 100
  return /* html */`
    <p class="mt-5 max-w-[820px] text-base leading-relaxed text-ink-muted">${scenario.body}</p>
    <div class="mt-4 flex flex-wrap items-center gap-4 font-mono text-xs text-ink-muted">
      ${cameras.map(([cam, token]) => `<span class="inline-flex items-center gap-1.5">${swatch(token)}${cam}</span>`).join('')}
      <span class="inline-flex items-center gap-1.5 text-accent"><span class="mx-1 h-2.5 w-2.5 rounded-[3px] outline-dashed outline-2 outline-offset-1 outline-accent"></span>where the camera put it</span>
    </div>
    <div class="tl relative mt-9 h-[168px]">
      ${ticks(scenario).map(t => /* html */`
        <div class="absolute bottom-0 top-0 border-l border-dashed border-rule" style="left: ${pct(t.left)}"></div>
        <div class="${t.odd ? 'tl-tick-odd ' : ''}absolute -top-[22px] -translate-x-1/2 whitespace-nowrap font-mono text-[11px] text-ink-muted" style="left: ${pct(t.left)}"><span class="tl-day">${t.day} </span>${t.clock}</div>
      `).join('')}
      <div class="absolute inset-x-0 top-0 h-16 border-b border-rule">${bar(fixed, fixed.min)}</div>
      <div class="absolute inset-x-0 top-[84px] h-16 border-b border-rule">
        <div class="tl-bar tl-ghost absolute top-3 h-10 rounded-md bg-accent/5 outline-dashed outline-2 outline-offset-4 outline-accent" style="left: ${pct(position(moving.before, scenario))}"></div>
        ${bar(moving, movingTime(scenario, progress), 'tl-moving')}
      </div>
    </div>
    <p class="tl-caption mt-3.5 min-h-[1.5em] text-[15px] font-semibold ${done ? 'text-ok' : 'text-accent'}">${caption(scenario, progress)}</p>
  `
}

export function renderTimeline(scenarios) {
  return /* html */`
    <div class="timeline-interactive rounded-[10px] border border-rule bg-paper px-5 py-7 sm:px-8">
      <div class="flex flex-wrap gap-2" role="group" aria-label="Examples">
        ${scenarios.map((s, i) => /* html */`
          <button type="button" class="tl-tab rounded-full border-[1.5px] px-4 py-2 text-left text-sm font-semibold transition-colors ${i === 0 ? 'border-ink bg-ink text-paper' : 'border-rule text-ink hover:border-ink'}"
            data-scenario="${i}" aria-pressed="${i === 0}">${s.label}</button>
        `).join('')}
      </div>
      <div class="tl-stage">${renderStage(scenarios[0])}</div>
      <div class="mt-2 flex flex-wrap items-center gap-4">
        <span class="label">AS SHOT</span>
        <input type="range" min="0" max="100" step="1" value="0" class="timeline-range tl-range min-w-0 flex-[1_1_240px]" aria-label="Correct the clip's time">
        <span class="font-mono text-xs tracking-[0.1em] text-accent">JETLAG</span>
      </div>
    </div>
  `
}

export function initTimeline(root, scenarios) {
  if (!root) return
  const stage = root.querySelector('.tl-stage')
  const range = root.querySelector('.timeline-range')
  const tabs = [...root.querySelectorAll('.tl-tab')]
  let scenario = scenarios[0]

  range.addEventListener('input', () => {
    const progress = Number(range.value)
    const minutes = movingTime(scenario, progress)
    const moving = stage.querySelector('.tl-moving')
    moving.style.left = pct(position(minutes, scenario))
    moving.querySelector('.tl-time').textContent = formatTime(minutes)
    const cap = stage.querySelector('.tl-caption')
    cap.textContent = caption(scenario, progress)
    cap.classList.toggle('text-ok', progress >= 100)
    cap.classList.toggle('text-accent', progress < 100)
  })

  tabs.forEach(tab => tab.addEventListener('click', () => {
    scenario = scenarios[Number(tab.dataset.scenario)]
    for (const t of tabs) {
      const on = t === tab
      t.setAttribute('aria-pressed', String(on))
      for (const c of ['border-ink', 'bg-ink', 'text-paper']) t.classList.toggle(c, on)
      for (const c of ['border-rule', 'text-ink', 'hover:border-ink']) t.classList.toggle(c, !on)
    }
    range.value = '0'
    stage.innerHTML = renderStage(scenario)
  }))
}
