#!/usr/bin/env node
// Jetlag Pro licence keys from the command line. See docs/licensing.md.
//
//   npm run license --prefix web -- keygen                 make the signing key, once
//   npm run license --prefix web -- issue --id beta-001 --to "Name"
//   npm run license --prefix web -- check JL1.…
//   npm run license --prefix web -- fixtures               rewrite design/license-fixtures.json
//
// The signing key is read from $JETLAG_LICENSE_SIGNING_KEY, or else from the
// key file (default ~/.jetlag/license-signing-key). It never goes in the repo.

import { createHash } from 'node:crypto'
import { chmodSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { homedir } from 'node:os'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { parseArgs } from 'node:util'
import {
  LicenseError, issueLicense, makeKeyPair, publicKeyForSeed, signPayload, verifyLicense, PRODUCT,
} from './license.mjs'

const DEFAULT_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '../..')
const DEFAULT_KEY_FILE = join(homedir(), '.jetlag', 'license-signing-key')

const productPath = (root) => join(root, 'design', 'product.json')
const swiftPath = (root) => join(root, 'macos', 'Sources', 'Services', 'LicensePublicKey.swift')
const fixturesPath = (root) => join(root, 'design', 'license-fixtures.json')

export function swiftSource(publicKey) {
  return `// Written by \`npm run license --prefix web -- keygen\` from design/product.json.
// LicenseStoreTests holds it to that file; change the key there, never here.
enum LicensePublicKey {
    static let base64 = "${publicKey}"
}
`
}

function readProduct(root) {
  return JSON.parse(readFileSync(productPath(root), 'utf8'))
}

function writePublicKey(root, publicKey) {
  const product = readProduct(root)
  product.licensePublicKey = publicKey
  writeFileSync(productPath(root), JSON.stringify(product, null, 2) + '\n')
  writeFileSync(swiftPath(root), swiftSource(publicKey))
}

function readSeed(keyFile, env) {
  if (env.JETLAG_LICENSE_SIGNING_KEY) return env.JETLAG_LICENSE_SIGNING_KEY.trim()
  if (!existsSync(keyFile)) {
    throw new Error(`no signing key: set JETLAG_LICENSE_SIGNING_KEY or create ${keyFile} with keygen`)
  }
  return readFileSync(keyFile, 'utf8').trim()
}

function keygen({ root, keyFile, force }, out) {
  const current = readProduct(root).licensePublicKey
  if (current && !force) {
    throw new Error('design/product.json already has a licence public key. A new one makes every key issued so far stop working; pass --force only if that is what you want.')
  }
  if (existsSync(keyFile)) {
    throw new Error(`${keyFile} already exists; move it away first so no signing key is lost`)
  }
  const { seed, publicKey } = makeKeyPair()
  mkdirSync(dirname(keyFile), { recursive: true, mode: 0o700 })
  writeFileSync(keyFile, seed + '\n', { mode: 0o600 })
  chmodSync(keyFile, 0o600)
  writePublicKey(root, publicKey)
  out(`Signing key written to ${keyFile} (keep a backup somewhere safe, such as your password manager).`)
  out(`Public key written to design/product.json and macos/Sources/Services/LicensePublicKey.swift: ${publicKey}`)
}

function issue({ root, keyFile, id, to }, env, out) {
  if (!id) throw new Error('pass --id, e.g. --id beta-001')
  const seed = readSeed(keyFile, env)
  const publicKey = readProduct(root).licensePublicKey
  if (publicKeyForSeed(seed) !== publicKey) {
    throw new Error("this signing key does not match design/product.json's licensePublicKey, so the app would refuse its keys")
  }
  out(issueLicense({ seed, id, to }))
}

function check({ root, key }, out) {
  const payload = verifyLicense(key, readProduct(root).licensePublicKey)
  out(JSON.stringify(payload))
}

// A fixed test key, so the fixtures are the same on every run and never
// signed with the real key.
export const FIXTURE_SEED = createHash('sha256').update('jetlag licence fixtures').digest('base64')
const OTHER_SEED = createHash('sha256').update('jetlag licence fixtures: another signer').digest('base64')

export function buildFixtures() {
  const seed = FIXTURE_SEED
  const named = issueLicense({ seed, id: 'txn_01fixture', to: 'Test Person', issued: '2026-12-21' })
  const [payload, signature] = named.slice(4).split('.')
  const flipped = payload.slice(0, -2) + (payload.at(-2) === 'A' ? 'B' : 'A') + payload.at(-1)
  return {
    note: 'Written by `npm run license --prefix web -- fixtures` with a test key. The web tests and LicenseKeyTests both check these.',
    publicKey: publicKeyForSeed(seed),
    valid: [
      { name: 'named', key: named, id: 'txn_01fixture', to: 'Test Person', issued: '2026-12-21' },
      { name: 'unnamed', key: issueLicense({ seed, id: 'beta-001', issued: '2026-12-21' }), id: 'beta-001', to: null, issued: '2026-12-21' },
      { name: 'wrapped across lines', key: `${named.slice(0, 60)}\n  ${named.slice(60, 140)}\r\n${named.slice(140)} `, id: 'txn_01fixture', to: 'Test Person', issued: '2026-12-21' },
    ],
    invalid: [
      { name: 'payload changed after signing', key: `JL1.${flipped}.${signature}`, reason: 'bad-signature' },
      { name: 'signed by another key', key: issueLicense({ seed: OTHER_SEED, id: 'txn_01fixture', issued: '2026-12-21' }), reason: 'bad-signature' },
      { name: 'another product', key: signPayload(seed, { v: 1, product: 'other-app', id: 'x', issued: '2026-12-21' }), reason: 'wrong-product' },
      { name: 'a later format', key: signPayload(seed, { v: 2, product: PRODUCT, id: 'x', issued: '2026-12-21' }), reason: 'unsupported-version' },
      { name: 'no id', key: signPayload(seed, { v: 1, product: PRODUCT, issued: '2026-12-21' }), reason: 'malformed' },
      { name: 'wrong prefix', key: named.replace('JL1.', 'JL9.'), reason: 'malformed' },
      { name: 'no signature', key: `JL1.${payload}`, reason: 'malformed' },
      { name: 'not base64url', key: `JL1.${payload}.not*base64`, reason: 'malformed' },
      { name: 'empty', key: '', reason: 'malformed' },
    ],
  }
}

function fixtures({ root }, out) {
  writeFileSync(fixturesPath(root), JSON.stringify(buildFixtures(), null, 2) + '\n')
  out(`Wrote ${fixturesPath(root)}`)
}

export function main(argv, { env = process.env, out = console.log } = {}) {
  const { values, positionals } = parseArgs({
    args: argv,
    allowPositionals: true,
    options: {
      root: { type: 'string', default: DEFAULT_ROOT },
      'key-file': { type: 'string', default: DEFAULT_KEY_FILE },
      id: { type: 'string' },
      to: { type: 'string' },
      force: { type: 'boolean', default: false },
    },
  })
  const [command, ...rest] = positionals
  const opts = { root: values.root, keyFile: values['key-file'], id: values.id, to: values.to, force: values.force }
  switch (command) {
    case 'keygen': return keygen(opts, out)
    case 'issue': return issue(opts, env, out)
    case 'check': return check({ ...opts, key: rest.join(' ') }, out)
    case 'fixtures': return fixtures(opts, out)
    default: throw new Error('usage: license keygen | issue --id ID [--to NAME] | check KEY | fixtures')
  }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  try {
    main(process.argv.slice(2))
  } catch (error) {
    console.error(`error: ${error instanceof LicenseError ? `invalid key (${error.reason})` : error.message}`)
    process.exit(1)
  }
}
