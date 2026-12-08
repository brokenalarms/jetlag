/**
 * Accessibility floors from the design audit, held for the whole site.
 *
 * Contrast: WCAG AA asks 4.5:1 for normal text. On the near-black page,
 * white below 50% opacity misses it (white/30 is about 2.6:1), and white text
 * on the pink accent is only about 3.6:1, so the primary buttons use dark text.
 */
import { readFileSync, readdirSync, statSync } from 'fs'
import { join } from 'path'
import { describe, expect, test } from 'vitest'
import { tokens } from '../tokens.js'

const SRC = new URL('../src/', import.meta.url).pathname

function sourceFiles(dir = SRC) {
  return readdirSync(dir).flatMap(name => {
    const path = join(dir, name)
    return statSync(path).isDirectory() ? sourceFiles(path) : /\.(js|css)$/.test(name) ? [path] : []
  })
}

function luminance(hex) {
  const [r, g, b] = [0, 2, 4].map(i => parseInt(hex.slice(1 + i, 3 + i), 16) / 255)
    .map(v => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4))
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

function contrast(a, b) {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x)
  return (hi + 0.05) / (lo + 0.05)
}

/** White at `alpha` over `bg`, as the browser composites it. */
function whiteOver(bg, alpha) {
  const ch = [0, 2, 4].map(i => parseInt(bg.slice(1 + i, 3 + i), 16))
  return '#' + ch.map(v => Math.round(255 * alpha + v * (1 - alpha)).toString(16).padStart(2, '0')).join('')
}

describe('text contrast', () => {
  // No text is set fainter than white/50, the faintest that passes AA on the
  // page background; the test computes that rather than trusting the number.
  test('no text is fainter than white/50', () => {
    expect(contrast(whiteOver(tokens.colors['bg-primary'], 0.5), tokens.colors['bg-primary'])).toBeGreaterThanOrEqual(4.5)
    const faint = sourceFiles().flatMap(path =>
      [...readFileSync(path, 'utf8').matchAll(/text-white\/(\d+)\b/g)]
        .filter(([, alpha]) => Number(alpha) < 50)
        .map(([cls]) => `${path.replace(SRC, '')}: ${cls}`))
    expect(faint).toEqual([])
  })

  // The primary button's text is the page's dark background colour on the
  // accent, which passes; white on the accent would not.
  test('primary buttons use dark text on the accent', () => {
    const css = readFileSync(join(SRC, 'style.css'), 'utf8')
    const rule = css.match(/\.btn-primary\s*\{([^}]*)\}/)[1]
    expect(rule).toMatch(/\btext-neutral-950\b/)
    expect(contrast(tokens.colors['bg-primary'], tokens.colors.accent)).toBeGreaterThanOrEqual(4.5)
    expect(contrast('#ffffff', tokens.colors.accent)).toBeLessThan(4.5)
  })

  // Accent-coloured text (labels, links) stays readable on the page background.
  test('accent text is readable on the page background', () => {
    expect(contrast(tokens.colors.accent, tokens.colors['bg-primary'])).toBeGreaterThanOrEqual(4.5)
  })
})
