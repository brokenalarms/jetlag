/**
 * Unit tests for the timeline maths in components/timeline.js.
 *
 * The Sync section's timeline places each clip, the hour labels and the live
 * time readout from these functions. If they drift, clips land in the wrong
 * place or the slider shows wrong times, and nothing else would catch it short
 * of eyeballing the page.
 */
import { describe, expect, test } from 'vitest'
import { caption, formatTime, movingTime, position, ticks } from '../src/components/timeline.js'
import { SCENARIOS } from '../src/sections/sync.js'

const scenario = { start: 600, span: 600, tick: 120, moving: { before: 900, after: 660 }, beforeCaption: 'wrong', afterCaption: 'right' }

describe('position', () => {
  // The track runs from 5% to 80%, leaving room for the clip's width on the right.
  test('maps the start and end of the scenario to 5% and 80%', () => {
    expect(position(600, scenario)).toBe(5)
    expect(position(1200, scenario)).toBe(80)
    expect(position(900, scenario)).toBe(42.5)
  })
})

describe('formatTime', () => {
  // Minutes count from Monday 00:00, so later days carry their weekday.
  test('names the day and pads the clock', () => {
    expect(formatTime(0)).toBe('Mon 00:00')
    expect(formatTime(14 * 60 + 12)).toBe('Mon 14:12')
    expect(formatTime(1440 + 2 * 60 + 7)).toBe('Tue 02:07')
  })

  // Mid-slide times are fractional; the readout shows whole minutes.
  test('rounds to the minute', () => {
    expect(formatTime(60.6)).toBe('Mon 01:01')
  })
})

describe('movingTime', () => {
  // The slider runs from where the camera put the clip to when it was shot.
  test('interpolates from before to after', () => {
    expect(movingTime(scenario, 0)).toBe(900)
    expect(movingTime(scenario, 100)).toBe(660)
    expect(movingTime(scenario, 50)).toBe(780)
  })
})

describe('ticks', () => {
  // One label every `tick` minutes, both ends included; every other one is
  // marked so narrow timelines can drop it.
  test('labels every tick across the span', () => {
    const t = ticks(scenario)
    expect(t.map(x => x.label)).toEqual(['Mon 10:00', 'Mon 12:00', 'Mon 14:00', 'Mon 16:00', 'Mon 18:00', 'Mon 20:00'])
    expect(t.map(x => x.odd)).toEqual([false, true, false, true, false, true])
  })
})

describe('caption', () => {
  test('describes the problem until the slider reaches the end', () => {
    expect(caption(scenario, 99)).toBe('wrong')
    expect(caption(scenario, 100)).toBe('✓ right')
  })
})

describe('SCENARIOS', () => {
  // Both clips sit on the track before and after the correction, so neither
  // slides off the edge of the card.
  test.each(SCENARIOS.map(s => [s.label, s]))('%s keeps every clip on the track', (_, s) => {
    for (const m of [s.fixed.min, s.moving.before, s.moving.after]) {
      expect(m).toBeGreaterThanOrEqual(s.start)
      expect(m).toBeLessThanOrEqual(s.start + s.span)
    }
  })
})
