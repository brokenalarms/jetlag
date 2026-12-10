/**
 * Token colours for markup that needs a literal value (SVG attributes), at the
 * value the light site shows: a token's light-mode value where it has one.
 * Everything else uses the Tailwind classes or CSS variables from tokens.js.
 */
import tokens from '../../../design/tokens.json' with { type: 'json' }

const site = { ...tokens.colors, ...tokens['light-mode'] }

export function color(name) {
  const hex = site[name]
  if (!hex) throw new Error(`No colour token "${name}"`)
  return hex
}

/** The token for a camera make as cameras write it ('GoPro', 'Apple', …). */
export function cameraToken(make) {
  return `camera-${make.toLowerCase()}`
}
