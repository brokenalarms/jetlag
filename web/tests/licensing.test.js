// Jetlag Pro licence keys (web/licensing/). A key is signed, not stored: the app
// checks it on the Mac against the public key in design/product.json, so a key
// typed on a trip with no signal still unlocks Pro. These tests hold the signer
// and the command-line tool to that contract, and to design/license-fixtures.json,
// which the Swift reader (LicenseKeyTests) is checked against too — so a key this
// side issues is a key the app accepts, and a key it must refuse, it refuses.
import { describe, expect, test } from 'vitest'
import { mkdtempSync, mkdirSync, readFileSync, statSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { issueLicense, makeKeyPair, verifyLicense } from '../licensing/license.mjs'
import { buildFixtures, main, swiftSource } from '../licensing/cli.mjs'

const repo = new URL('../../', import.meta.url)
const readRepo = (path) => readFileSync(new URL(path, repo), 'utf8')

function reasonFor(fn) {
  try {
    fn()
  } catch (error) {
    return error.reason ?? error.message
  }
  return 'accepted'
}

describe('the shared fixtures', () => {
  const fixtures = JSON.parse(readRepo('design/license-fixtures.json'))

  // The Swift tests read the file, not this code, so a change to the format
  // must reach the file or the two readers would be checked against different keys.
  test('match what the generator writes now', () => {
    expect(fixtures).toEqual(buildFixtures())
  })

  test.each(buildFixtures().valid.map((c) => [c.name, c]))('accepts the %s key', (_, c) => {
    const payload = verifyLicense(c.key, fixtures.publicKey)
    expect({ id: payload.id, to: payload.to ?? null, issued: payload.issued })
      .toEqual({ id: c.id, to: c.to, issued: c.issued })
  })

  test.each(buildFixtures().invalid.map((c) => [c.name, c]))('refuses the %s key', (_, c) => {
    expect(reasonFor(() => verifyLicense(c.key, fixtures.publicKey))).toBe(c.reason)
  })
})

test('with no public key set, every key is refused as not set up', () => {
  const { valid } = buildFixtures()
  expect(reasonFor(() => verifyLicense(valid[0].key, ''))).toBe('not-configured')
})

test('a key from a new pair verifies with that pair and no other', () => {
  const pair = makeKeyPair()
  const other = makeKeyPair()
  const key = issueLicense({ seed: pair.seed, id: 'beta-002', to: 'Ana' })
  expect(verifyLicense(key, pair.publicKey)).toMatchObject({ id: 'beta-002', to: 'Ana', product: 'jetlag-pro' })
  expect(reasonFor(() => verifyLicense(key, other.publicKey))).toBe('bad-signature')
})

// The app's copy of the public key is a generated Swift file; it must say what
// design/product.json says, or keys issued against one would fail in the other.
test("the app's public key file matches design/product.json", () => {
  const product = JSON.parse(readRepo('design/product.json'))
  expect(readRepo('macos/Sources/Services/LicensePublicKey.swift')).toBe(swiftSource(product.licensePublicKey))
})

describe('the command-line tool', () => {
  function sandbox() {
    const root = mkdtempSync(join(tmpdir(), 'jetlag-license-'))
    mkdirSync(join(root, 'design'))
    mkdirSync(join(root, 'macos/Sources/Services'), { recursive: true })
    writeFileSync(join(root, 'design/product.json'), JSON.stringify({ freeFileLimit: 50, licensePublicKey: '' }))
    const keyFile = join(root, 'home/.jetlag/license-signing-key')
    const lines = []
    const run = (...args) => main([...args, '--root', root, '--key-file', keyFile], { env: {}, out: (l) => lines.push(l) })
    return { root, keyFile, lines, run }
  }

  test('keygen writes the public key to both copies and keeps the signing key private', () => {
    const { root, keyFile, run } = sandbox()
    run('keygen')
    const product = JSON.parse(readFileSync(join(root, 'design/product.json'), 'utf8'))
    expect(product.freeFileLimit).toBe(50)
    expect(Buffer.from(product.licensePublicKey, 'base64')).toHaveLength(32)
    expect(readFileSync(join(root, 'macos/Sources/Services/LicensePublicKey.swift'), 'utf8'))
      .toBe(swiftSource(product.licensePublicKey))
    expect(statSync(keyFile).mode & 0o777).toBe(0o600)
  })

  // A second key pair would silently void every key already sold.
  test('keygen refuses to replace a key pair that is already set', () => {
    const { root, run } = sandbox()
    run('keygen')
    const before = readFileSync(join(root, 'design/product.json'), 'utf8')
    expect(reasonFor(() => run('keygen'))).toMatch(/already has a licence public key/)
    expect(readFileSync(join(root, 'design/product.json'), 'utf8')).toBe(before)
  })

  test('issue makes a key the repo public key accepts', () => {
    const { root, lines, run } = sandbox()
    run('keygen')
    run('issue', '--id', 'beta-001', '--to', 'Test Tester')
    const product = JSON.parse(readFileSync(join(root, 'design/product.json'), 'utf8'))
    expect(verifyLicense(lines.at(-1), product.licensePublicKey)).toMatchObject({ id: 'beta-001', to: 'Test Tester' })
  })

  test('issue refuses a signing key that does not match the repo public key', () => {
    const { root, run } = sandbox()
    run('keygen')
    const stray = makeKeyPair().seed
    const attempt = () => main(['issue', '--id', 'x', '--root', root, '--key-file', '/nonexistent'],
      { env: { JETLAG_LICENSE_SIGNING_KEY: stray }, out: () => {} })
    expect(reasonFor(attempt)).toMatch(/does not match/)
  })
})
