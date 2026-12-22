# Web — Marketing Site

## Design intent

The site is a light travel-journal look: warm paper, ink type, hairline rules, a serif (Fraunces) for headings, Inter for text and a monospace (IBM Plex Mono) for times, files and labels, with the brand pink as the one accent. It shows rather than tells: the hero is an animated timeline, each principle has a small picture, and app UI comes from real app captures (`public/app-profiles.png`), never a recreation. The macOS app follows the Mac's appearance; the site stays light and shares the accent and camera colours with it through `design/tokens.json`. Accessibility floors: body, muted, accent and success text at 4.5:1 on both paper tones, white text on the accent and camera colours, and a `prefers-reduced-motion` rule in `style.css` that shows the hero in its corrected state instead of looping. Fonts are bundled through `@fontsource` (no external font requests).

Vanilla JS with template literals (no framework) — each section is a self-contained render function. This is deliberate; don't introduce React/Vue/etc.

## Structure

- `src/page.js` — `SECTIONS` (content sections in page order), `renderPage()`, `initPage()`. `prerender.js` (a Vite plugin) renders `renderPage()` into `index.html`'s `#app` at build time and in dev, so the HTML carries the content without JavaScript; `main.js` only marks `<html>` with `.js` and calls `initPage()`.
- `src/sections/` — one module per section, exporting its anchor `id` and `render()`. `nav.js` and `footer.js` are the page chrome; `nav.js` owns `NAV_LINKS`.
- `src/components/` — shared pieces, each exporting `render…()` and, if interactive, `init…()` (section header, hero timeline, sync timeline, colour lookup, logo, mobile nav, back-to-top).
- `buy.html`, `src/buy/` — the checkout page at `/buy`: Paddle's checkout, then the buyer's key. Not prerendered; `render.js` draws each step.
- `licensing/` and `netlify/functions/license.mjs` — Jetlag Pro licence keys: the signer, the sale check behind `/api/license`, and `npm run license` for keys by hand (`docs/licensing.md`). Not part of the page bundle.
- `src/content.js` — price, buy URL, free file limit and other product facts used in more than one place.

## Tests

`npm test` (Vitest) runs `web/tests/`: timeline maths, token wiring, component behaviour in jsdom, a page smoke test (unique ids, every `#anchor` has a target, content constants used everywhere, the sync timeline's tabs and slider working from `initPage()`), the hero picture's story, and `dist.test.js` against the built `web/dist` — run `npm run build` first (`make test-web` does).

## Copy

Copy follows the three principles in `docs/product-brief.md`: sync, organize, verify, each led by the outcome it gives.

## Color pipeline

`design/tokens.json` is the single source of truth for colors, shared between web and the macOS app. Don't define colors in CSS or Tailwind config directly — always go through tokens. The pipeline:

- Web: `design/tokens.json` → `web/tokens.js` → `tailwind.config.js` at build time. Tokens become Tailwind colours and `:root` CSS variables. The site is light, so a token with a `light-mode` value uses it (`siteColors` in `tokens.js`). Tailwind colours: `accent` (the brand pink the app shares; `accent-bright` is the app's dark-mode value, for text on the ink band), `paper`/`paper-raised`, `ink`/`ink-muted`, `rule`, `ok`, `globe`, `sun`, and `camera-<make>` (shared with the app). CSS variables are one per token, so the camera colours are `rgb(var(--camera-gopro))` and so on, holding `r g b` triplets. In `style.css` write `rgb(var(--accent))` or `rgb(var(--accent) / 0.3)`, never a hex or `rgba(...)` of a token colour.
- macOS app: `design/tokens.json` → `design/generate-colorsets.py` → `Assets.xcassets` color sets. `python3 design/generate-colorsets.py --check` exits 1 if the colour sets have drifted from the tokens.
- App icon, favicons and the nav/footer logo: `design/generate-app-icon.py` draws the mark (globe and playhead) from one geometry, in the `accent` and `bg-primary` tokens, and writes `AppIcon.png`, `apple-touch-icon.png`, `favicon.png` and `favicon.svg`.

Changing a color in `tokens.json` updates the website at the next build; re-run `generate-colorsets.py` for the app.

## Screenshot protocol

Mandatory for every change to files under `web/`:

1. Run screenshots before committing: `npm run screenshot --prefix web`
2. Screenshots are taken with reduced motion, so the hero shows its corrected state.
3. Read and share each saved screenshot image with the user using the Read tool before committing, so they can review the rendered output
4. Screenshots overwrite PNGs in `design/screenshots/` with fixed names (`<section id>.png` for each entry in `SECTIONS`, plus `full.png`) so each commit shows a visual diff. A full run deletes any other PNG there.

If the Playwright browser is missing: `npx playwright install chromium` inside `web/`.
