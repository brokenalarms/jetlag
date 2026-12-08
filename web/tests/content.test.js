// Product facts come from design/product.json, shared with the macOS app, whose
// LicenseStoreTests hold the app's free-tier limit to the same number.
import { expect, test } from 'vitest'
import product from '../../design/product.json'
import { FREE_FILE_LIMIT } from '../src/content.js'
import { execFileSync } from 'node:child_process'
import { fileURLToPath, pathToFileURL } from 'node:url'

test('the free file limit comes from design/product.json', () => {
  expect(FREE_FILE_LIMIT).toBe(product.freeFileLimit)
})

// screenshot.js imports the page's sections in plain Node, not through Vite.
// Node refuses a JSON import without `with { type: 'json' }`, which once
// stopped the screenshot script before it took a single picture.
test('the page modules load in plain Node, as screenshot.js loads them', () => {
  const page = fileURLToPath(new URL('../src/page.js', import.meta.url))
  const out = execFileSync(process.execPath, [
    '--input-type=module', '-e',
    `const { SECTIONS } = await import(${JSON.stringify(pathToFileURL(page).href)}); console.log(SECTIONS.length)`,
  ]).toString().trim()
  expect(Number(out)).toBeGreaterThan(0)
})
