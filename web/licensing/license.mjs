// Jetlag Pro licence keys: signed, not stored.
//
// A key is a small JSON payload and an Ed25519 signature over it. The app holds
// only the public key (design/product.json → macos LicensePublicKey.swift) and
// checks a key on the Mac without going online, so a key works on a trip with no
// signal and needs no server or database to look it up. Whoever holds the
// private key can issue keys: Daniel's own script for testers and refunds, and
// later the site's checkout function for Paddle sales.
//
// Format:  JL1.<payload>.<signature>
//   payload    base64url of the UTF-8 JSON {"v":1,"product":"jetlag-pro","id":…,"to":…,"issued":…}
//   signature  base64url of the 64-byte Ed25519 signature over the payload's bytes
//
// The Swift reader is macos/Sources/Services/LicenseKey.swift; both are held to
// design/license-fixtures.json.

import { createPrivateKey, createPublicKey, generateKeyPairSync, sign, verify } from 'node:crypto'

export const PREFIX = 'JL1.'
export const PRODUCT = 'jetlag-pro'

// An Ed25519 private key's PKCS#8 DER is this fixed prefix and the 32-byte seed;
// its SPKI DER is a fixed prefix and the 32-byte public key.
const PKCS8_PREFIX = Buffer.from('302e020100300506032b657004220420', 'hex')
const SPKI_PREFIX = Buffer.from('302a300506032b6570032100', 'hex')

const b64url = (buf) => Buffer.from(buf).toString('base64url')

function fromB64url(text) {
  if (!/^[A-Za-z0-9_-]+$/.test(text)) throw new LicenseError('malformed')
  return Buffer.from(text, 'base64url')
}

export class LicenseError extends Error {
  constructor(reason) {
    super(reason)
    this.reason = reason
  }
}

/** A private key object from a base64 32-byte seed. */
export function privateKeyFromSeed(seedBase64) {
  const seed = Buffer.from(seedBase64, 'base64')
  if (seed.length !== 32) throw new Error('a signing key is 32 bytes, base64-encoded')
  return createPrivateKey({ key: Buffer.concat([PKCS8_PREFIX, seed]), format: 'der', type: 'pkcs8' })
}

function publicKeyFromBase64(publicBase64) {
  const raw = Buffer.from(publicBase64 ?? '', 'base64')
  if (raw.length !== 32) throw new LicenseError('not-configured')
  return createPublicKey({ key: Buffer.concat([SPKI_PREFIX, raw]), format: 'der', type: 'spki' })
}

/** The base64 32-byte public key for a base64 seed. */
export function publicKeyForSeed(seedBase64) {
  const der = createPublicKey(privateKeyFromSeed(seedBase64)).export({ format: 'der', type: 'spki' })
  return der.subarray(SPKI_PREFIX.length).toString('base64')
}

/** A new signing key pair, both halves base64. */
export function makeKeyPair() {
  const { privateKey } = generateKeyPairSync('ed25519')
  const der = privateKey.export({ format: 'der', type: 'pkcs8' })
  const seed = der.subarray(PKCS8_PREFIX.length).toString('base64')
  return { seed, publicKey: publicKeyForSeed(seed) }
}

/**
 * Sign a licence. `id` names what it was issued for (a Paddle transaction, or
 * beta-… for a tester); `to` is who it is shown as licensed to, if anyone.
 */
export function issueLicense({ seed, id, to, issued }) {
  if (!id) throw new Error('a licence needs an id')
  const payload = { v: 1, product: PRODUCT, id: String(id) }
  if (to) payload.to = String(to)
  payload.issued = issued ?? new Date().toISOString().slice(0, 10)
  return signPayload(seed, payload)
}

/** Sign any payload as a key. Only the fixtures use it directly, to make keys a reader must refuse. */
export function signPayload(seed, payload) {
  const bytes = Buffer.from(JSON.stringify(payload), 'utf8')
  const signature = sign(null, bytes, privateKeyFromSeed(seed))
  return `${PREFIX}${b64url(bytes)}.${b64url(signature)}`
}

/**
 * Check a key against a public key. Returns the payload, or throws a
 * LicenseError whose reason is one of: not-configured, malformed,
 * bad-signature, unsupported-version, wrong-product.
 */
export function verifyLicense(key, publicBase64) {
  const publicKey = publicKeyFromBase64(publicBase64)
  // Keys are pasted from mail, which can wrap them across lines.
  const text = String(key).replace(/\s+/g, '')
  if (!text.startsWith(PREFIX)) throw new LicenseError('malformed')
  const parts = text.slice(PREFIX.length).split('.')
  if (parts.length !== 2) throw new LicenseError('malformed')
  const bytes = fromB64url(parts[0])
  const signature = fromB64url(parts[1])
  if (signature.length !== 64 || !verify(null, bytes, publicKey, signature)) {
    throw new LicenseError('bad-signature')
  }
  let payload
  try {
    payload = JSON.parse(bytes.toString('utf8'))
  } catch {
    throw new LicenseError('malformed')
  }
  if (payload?.v !== 1) throw new LicenseError('unsupported-version')
  if (payload.product !== PRODUCT) throw new LicenseError('wrong-product')
  if (typeof payload.id !== 'string' || !payload.id) throw new LicenseError('malformed')
  return payload
}
