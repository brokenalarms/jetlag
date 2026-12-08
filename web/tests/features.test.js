/**
 * The features section groups the six features under the three jobs Jetlag
 * does (sync, organize, check and stabilize), so timestamp sync leads rather
 * than sitting in a grid of six equal cards. Each group must render its job,
 * a heading and every feature, with the sync group first.
 */
import { JSDOM } from 'jsdom'
import { expect, test } from 'vitest'
import { render } from '../src/sections/features.js'

const doc = new JSDOM(render()).window.document
const groups = [...doc.querySelectorAll('.grid > div')]

test('features render as three job groups, sync first', () => {
  expect(groups).toHaveLength(3)
  expect(groups[0].querySelector('p').textContent).toMatch(/Sync$/)
  for (const g of groups) expect(g.querySelector('h3').textContent.trim()).not.toBe('')
})

test('every group lists its features as term and description', () => {
  const counts = groups.map(g => g.querySelectorAll('dt').length)
  expect(counts).toEqual([2, 2, 2])
  for (const dd of doc.querySelectorAll('dd')) expect(dd.textContent.trim().length).toBeGreaterThan(20)
})
