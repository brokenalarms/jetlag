/**
 * Checks the built site, web/dist (run `npm run build` first).
 *
 * The page is rendered to HTML at build time so it reads without JavaScript
 * and link previews and search engines see the content. These tests read the
 * built index.html and stylesheet rather than the sources, so a build that
 * ships an empty #app or content hidden until a script runs fails here.
 */
import { readFileSync, readdirSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { JSDOM } from 'jsdom'
import { describe, expect, test } from 'vitest'
import { SECTIONS } from '../src/page.js'

const dist = fileURLToPath(new URL('../dist/', import.meta.url))
const document = new JSDOM(readFileSync(`${dist}index.html`, 'utf8')).window.document
const app = document.getElementById('app')

describe('built index.html', () => {
  // Every content section ships in the HTML itself, inside #app.
  test('#app holds a <section> for every entry in SECTIONS', () => {
    const ids = [...app.querySelectorAll('section')].map(s => s.id)
    expect(ids).toEqual(SECTIONS.map(s => s.id))
  })

  // The page chrome is prerendered too, not just the sections.
  test('#app holds the nav and footer', () => {
    expect(app.querySelector('nav')).not.toBeNull()
    expect(app.querySelector('footer')).not.toBeNull()
  })

  // The headline is what a link preview or a reader without JavaScript sees first.
  test('#app holds the hero headline', () => {
    expect(app.querySelector('h1').textContent.replace(/\s+/g, ' ').trim()).toBe('Every camera. One timeline.')
  })
})

describe('built stylesheet', () => {
  const css = readdirSync(`${dist}assets`)
    .filter(f => f.endsWith('.css'))
    .map(f => readFileSync(`${dist}assets/${f}`, 'utf8'))
    .join('')
  const fadeTargets = /\.card|section h2|\.fade-on-scroll/
  const hidingRules = [...css.matchAll(/([^{}]+)\{([^{}]*)\}/g)]
    .filter(([, selector, body]) => fadeTargets.test(selector) && /opacity:\s*0(?![.\d])/.test(body))
    .map(([, selector]) => selector.trim())

  // Without JavaScript nothing adds .in-view, so the fade-in's hidden starting
  // state applies only once main.js marks <html> with .js.
  test('fade-in content is hidden only when JavaScript has run', () => {
    expect(hidingRules.length).toBeGreaterThan(0)
    for (const selector of hidingRules) {
      for (const part of selector.split(',')) expect(part.trim()).toMatch(/^html\.js\s/)
    }
  })
})

describe('motion in the built stylesheet', () => {
  const css = readdirSync(`${dist}assets`)
    .filter(f => f.endsWith('.css'))
    .map(f => readFileSync(`${dist}assets/${f}`, 'utf8'))
    .join('')
  const reduced = css.match(/@media\s*\(prefers-reduced-motion:\s*reduce\)\s*\{([\s\S]*?\}\s*)\}/)

  // WCAG 2.2.2 and 2.3.3: the hero animation loops by design, so people who
  // ask their system for less motion must get none. One rule
  // shortens every animation and transition to nothing on every element.
  test('reduced motion turns off every animation and transition', () => {
    expect(reduced).not.toBeNull()
    const body = reduced[1]
    expect(body).toMatch(/\*[^{]*\{[^}]*animation-duration:\s*\.?0?\.01ms\s*!important/)
    expect(body).toMatch(/transition-duration:\s*\.?0?\.01ms\s*!important/)
  })
})

// The checkout is its own page, served by Netlify at /buy. It draws its own
// steps, so the home page's prerender must leave it alone, and it must load
// Paddle.js from Paddle's own CDN.
describe('built buy.html', () => {
  const buy = new JSDOM(readFileSync(`${dist}buy.html`, 'utf8')).window.document

  test('ships with an empty #app and its own script', () => {
    expect(buy.getElementById('app').innerHTML).toBe('')
    expect(buy.querySelector('script[type="module"]')).not.toBeNull()
  })

  test('loads Paddle.js from cdn.paddle.com', () => {
    expect([...buy.querySelectorAll('script[src]')].map(s => s.src)).toContain('https://cdn.paddle.com/paddle/v2/paddle.js')
  })
})

