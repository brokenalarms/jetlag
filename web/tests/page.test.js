// @vitest-environment jsdom
/**
 * Smoke test for the whole page.
 *
 * Renders every section the way main.js does and checks the anchors hold
 * together: section ids are unique, every in-page link (href="#x") has a
 * target, and every section in SECTIONS renders as <section id="…"> with its
 * own id. A renamed id or a link to a removed section would otherwise ship as
 * a dead nav link without any error.
 */
import { beforeAll, describe, expect, test } from 'vitest'
import { BUY_URL, FREE_FILE_LIMIT, PRICE } from '../src/content.js'
import { SECTIONS, initPage, renderPage } from '../src/page.js'
import { SCENARIOS } from '../src/sections/sync.js'

describe('rendered page', () => {
  beforeAll(() => {
    document.body.innerHTML = renderPage()
  })

  // Duplicate ids make anchors and getElementById ambiguous.
  test('every id is unique', () => {
    const ids = [...document.querySelectorAll('[id]')].map(el => el.id)
    const duplicates = ids.filter((id, i) => ids.indexOf(id) !== i)
    expect(duplicates).toEqual([])
  })

  // Each section module's exported id is the id of exactly the <section> it renders.
  test('each section renders as <section> with its exported id, in order', () => {
    const rendered = [...document.querySelectorAll('section')].map(el => el.id)
    expect(rendered).toEqual(SECTIONS.map(s => s.id))
  })

  // Every in-page link scrolls somewhere ("#" alone is the back-to-top logo link).
  test('every #anchor link has a matching id', () => {
    const targets = [...document.querySelectorAll('a[href^="#"]')]
      .map(a => a.getAttribute('href').slice(1))
      .filter(Boolean)
    expect(targets.length).toBeGreaterThan(0)
    const missing = targets.filter(id => !document.getElementById(id))
    expect(missing).toEqual([])
  })

  // Price, buy link and free limit come from content.js; a hardcoded copy left in a
  // section would show a stale value after the constant changes.
  test('every price, buy link and file limit matches content.js', () => {
    const text = document.body.textContent
    expect(new Set(text.match(/\$\d+/g))).toEqual(new Set([PRICE]))
    const limits = [...text.matchAll(/(\d+)(?:-file limit| files per)/g)].map(m => Number(m[1]))
    expect(limits.length).toBeGreaterThan(0)
    expect(new Set(limits)).toEqual(new Set([FREE_FILE_LIMIT]))
    const buyLinks = [...document.querySelectorAll('a')].filter(a => /buy/i.test(a.textContent))
    expect(buyLinks.length).toBeGreaterThan(0)
    for (const a of buyLinks) expect(['#pricing', BUY_URL]).toContain(a.getAttribute('href'))
  })
})

describe('timeline on the rendered page', () => {
  const card = () => document.querySelector('.timeline-interactive')
  const slide = value => {
    const range = card().querySelector('.timeline-range')
    range.value = String(value)
    range.dispatchEvent(new Event('input'))
  }

  beforeAll(() => {
    globalThis.IntersectionObserver = class {
      observe() {}
      unobserve() {}
    }
    document.body.innerHTML = renderPage()
    initPage()
  })

  // The page arrives pre-rendered, so the slider must work from data initPage
  // supplies rather than from anything collected while rendering.
  test('dragging the slider moves the clip and switches the caption', () => {
    const bar = card().querySelector('.tl-moving')
    const caption = card().querySelector('.tl-caption')
    const leftBefore = bar.style.left
    const captionBefore = caption.textContent

    slide(100)

    expect(bar.style.left).not.toBe(leftBefore)
    expect(caption.textContent).not.toBe(captionBefore)
    expect(caption.textContent).toBe(`✓ ${SCENARIOS[0].afterCaption}`)
  })

  // The ghost stays where the camera put the clip, so the move can be read.
  test('the ghost stays put while the clip moves', () => {
    slide(0)
    const ghost = card().querySelector('.tl-ghost')
    const left = ghost.style.left
    slide(60)
    expect(card().querySelector('.tl-ghost').style.left).toBe(left)
  })

  // Each tab shows its own example from the start, and only it is pressed.
  test('a tab switches the example and resets the slider', () => {
    slide(100)
    const tabs = [...card().querySelectorAll('.tl-tab')]
    expect(tabs.map(t => t.textContent.trim())).toEqual(SCENARIOS.map(s => s.label))
    tabs[2].click()
    expect(tabs.map(t => t.getAttribute('aria-pressed'))).toEqual(['false', 'false', 'true'])
    expect(card().querySelector('.timeline-range').value).toBe('0')
    expect(card().querySelector('.tl-caption').textContent).toBe(SCENARIOS[2].beforeCaption)
    expect(card().querySelector('.tl-moving .tl-file').textContent).toBe(SCENARIOS[2].moving.file)
  })

  // Tabs are buttons, not links, so choosing one never scrolls the page.
  test('tabs are buttons', () => {
    for (const tab of card().querySelectorAll('.tl-tab')) expect(tab.tagName).toBe('BUTTON')
  })
})
