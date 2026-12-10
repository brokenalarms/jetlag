/**
 * The principles strip under the hero: one card for each of the three jobs in
 * docs/product-brief.md (sync, organize, verify), in that order, each linking
 * to its own section, plus the cameras Jetlag works with.
 */
import { JSDOM } from 'jsdom'
import { expect, test } from 'vitest'
import { CAMERAS, render } from '../src/sections/principles.js'
import { siteColors } from '../tokens.js'

const doc = new JSDOM(render()).window.document
const cards = [...doc.querySelectorAll('.principle')]

test('three cards: sync, organize, verify, each linking to its section', () => {
  expect(cards.map(c => c.querySelector('p').textContent.split('·').pop().trim())).toEqual(['SYNC', 'ORGANIZE', 'VERIFY'])
  expect(cards.map(c => c.querySelector('a').getAttribute('href'))).toEqual(['#sync', '#organize', '#verify'])
  for (const c of cards) expect(c.querySelector('h3').textContent.trim()).not.toBe('')
})

// Camera names take their colour from the same design token the app uses for
// that camera, so a token change recolours both.
test('every camera in the strip is coloured by its shared camera token', () => {
  const strip = [...doc.querySelectorAll('[data-camera-token]')]
  expect(strip.map(el => el.textContent.trim())).toEqual(CAMERAS.map(c => c.name))
  for (const el of strip) {
    const token = el.dataset.cameraToken
    expect(siteColors).toHaveProperty(token)
    expect(el.getAttribute('style')).toContain(`var(--${token})`)
  }
})
