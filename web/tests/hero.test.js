/**
 * The hero picture shows the problem rather than describing it: the GoPro's
 * clips start where its wrong clock put them and slide under the matching
 * phone and drone shots. These checks hold the picture to that story.
 */
import { JSDOM } from 'jsdom'
import { expect, test } from 'vitest'
import { LANES, renderHeroTimeline } from '../src/components/hero-timeline.js'

const doc = new JSDOM(renderHeroTimeline()).window.document

// Exactly one lane moves, and it has a dashed ghost for each clip it moves.
test('only the GoPro lane moves, with a ghost per clip', () => {
  const moving = doc.querySelectorAll('.hs-move')
  expect(moving.length).toBe(1)
  const lane = LANES.find(l => l.moves)
  expect(lane.label).toBe('GoPro')
  expect(moving[0].querySelectorAll('use').length).toBe(lane.clips.length)
  expect(doc.querySelectorAll('.hs-ghost rect').length).toBe(lane.clips.length)
})

// Every GoPro shot, once corrected, lines up with a matching scene from another camera.
test('each corrected GoPro clip matches a scene on another lane', () => {
  const others = LANES.filter(l => !l.moves).flatMap(l => l.clips)
  for (const [hour, scene] of LANES.find(l => l.moves).clips) {
    expect(others.some(([h, s]) => s === scene && Math.abs(h - hour) < 0.75)).toBe(true)
  }
})

// Screen readers get the story in words.
test('the picture has a text description', () => {
  expect(doc.querySelector('svg[role="img"]').getAttribute('aria-label')).toMatch(/GoPro/)
})
