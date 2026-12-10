/**
 * The features section groups the features under the three jobs Jetlag does
 * (sync, organize, verify), so timestamp sync leads and checking a card against
 * its backups has a group of its own rather than sitting in a grid of equal
 * cards. Each group must render its job, a heading and every feature.
 */
import { JSDOM } from 'jsdom'
import { expect, test } from 'vitest'
import { CAMERAS, render } from '../src/sections/features.js'
import { tokens } from '../tokens.js'

const doc = new JSDOM(render()).window.document
const groups = [...doc.querySelectorAll('.grid > div')]

test('features render as three job groups: sync, organize, verify', () => {
  expect(groups.map(g => g.querySelector('p').textContent.split('·').pop().trim()))
    .toEqual(['Sync', 'Organize', 'Verify'])
  for (const g of groups) expect(g.querySelector('h3').textContent.trim()).not.toBe('')
})

test('every group lists its features as term and description', () => {
  for (const g of groups) expect(g.querySelectorAll('dt').length).toBeGreaterThanOrEqual(2)
  for (const dd of doc.querySelectorAll('dd')) expect(dd.textContent.trim().length).toBeGreaterThan(20)
})

// Camera names take their colour from the same design token the app uses for
// that camera, so a token change recolours both.
test('every camera in the strip is coloured by its shared camera token', () => {
  const strip = [...doc.querySelectorAll('[data-camera-token]')]
  expect(strip.map(el => el.textContent.trim())).toEqual(CAMERAS.map(c => c.name))
  for (const el of strip) {
    const token = el.dataset.cameraToken
    expect(tokens.colors).toHaveProperty(token)
    expect(el.getAttribute('style')).toContain(`var(--${token})`)
  }
})
