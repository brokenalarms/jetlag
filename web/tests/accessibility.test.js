/**
 * Accessibility floors held for the whole site.
 *
 * Contrast: WCAG AA asks 4.5:1 for normal text. The site is ink on warm paper,
 * with the accent for labels, links and the primary button, and muted ink for
 * secondary text. Each pairing the site uses is checked here from the tokens
 * themselves, so a token change that breaks one fails the build.
 */
import { readFileSync } from 'fs'
import { join } from 'path'
import { describe, expect, test } from 'vitest'
import { siteColors, tokens } from '../tokens.js'

const SRC = new URL('../src/', import.meta.url).pathname

function luminance(hex) {
  const [r, g, b] = [0, 2, 4].map(i => parseInt(hex.slice(1 + i, 3 + i), 16) / 255)
    .map(v => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4))
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

function contrast(a, b) {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x)
  return (hi + 0.05) / (lo + 0.05)
}

const WHITE = '#ffffff'
const backgrounds = { paper: siteColors.paper, 'paper-raised': siteColors['paper-raised'] }

describe('text contrast', () => {
  // Body, muted, accent and success text are all read on both paper tones.
  test.each(Object.entries(backgrounds))('text colours are readable on %s', (_, bg) => {
    for (const name of ['ink', 'ink-muted', 'accent', 'ok']) {
      expect(contrast(siteColors[name], bg), name).toBeGreaterThanOrEqual(4.5)
    }
  })

  // The primary button and the camera-coloured clip bars carry white text.
  test('white text is readable on the accent and on every camera colour', () => {
    expect(contrast(WHITE, siteColors.accent)).toBeGreaterThanOrEqual(4.5)
    const cameras = Object.entries(siteColors).filter(([name]) => name.startsWith('camera-'))
    expect(cameras.length).toBeGreaterThan(0)
    for (const [name, hex] of cameras) expect(contrast(WHITE, hex), name).toBeGreaterThanOrEqual(4.5)
  })

  // The primary button really is white on the accent, the pairing checked above.
  test('primary buttons use white text on the accent', () => {
    const css = readFileSync(join(SRC, 'style.css'), 'utf8')
    const rule = css.match(/\.btn-primary\s*\{([^}]*)\}/)[1]
    expect(rule).toMatch(/\bbg-accent\b/)
    expect(rule).toMatch(/\btext-white\b/)
  })

  // The download band is paper text on ink, with the app's brighter accent.
  test('the ink band is readable', () => {
    expect(contrast(siteColors.paper, siteColors.ink)).toBeGreaterThanOrEqual(4.5)
    expect(contrast(tokens.colors.accent, siteColors.ink)).toBeGreaterThanOrEqual(4.5)
  })
})
