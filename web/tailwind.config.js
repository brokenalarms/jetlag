/** @type {import('tailwindcss').Config} */
// Colours come from design/tokens.json through tokens.js (the site's light values);
// run design/generate-colorsets.py to sync the macOS app's colours.
import { siteColors, tokenVariables, tokens } from './tokens.js'

const cameras = Object.fromEntries(
  Object.entries(siteColors)
    .filter(([name]) => name.startsWith('camera-'))
    .map(([name, hex]) => [name.slice('camera-'.length), hex])
)

export default {
  content: [
    './index.html',
    './buy.html',
    './src/**/*.{js,ts}',
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Inter Variable"', 'Inter', '-apple-system', 'BlinkMacSystemFont', 'Helvetica', 'Arial', 'sans-serif'],
        serif: ['"Fraunces Variable"', 'Fraunces', 'Georgia', 'serif'],
        mono: ['"IBM Plex Mono"', '"SF Mono"', 'Menlo', 'monospace'],
      },
      colors: {
        // The brand accent (pink), shared with the app. The site shows its light-mode
        // value on paper; accent-bright is the app's dark-mode value, for the ink band.
        accent: {
          DEFAULT: siteColors['accent'],
          bright: tokens.colors['accent'],
        },
        // Site palette: warm paper, ink text, hairline rules.
        paper: {
          DEFAULT: siteColors['paper'],
          raised: siteColors['paper-raised'],
        },
        ink: {
          DEFAULT: siteColors['ink'],
          muted: siteColors['ink-muted'],
        },
        rule: siteColors['rule'],
        ok: siteColors['ok'],
        globe: siteColors['globe'],
        sun: siteColors['sun'],
        // One colour per camera make, shared with the app: bg-camera-gopro, text-camera-apple, …
        camera: cameras,
      },
      maxWidth: {
        page: '81rem',
      },
    },
  },
  plugins: [tokenVariables],
}
