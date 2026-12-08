# Web — Marketing Site

## Design intent

The site is dark with one pink accent (the app icon's playhead colour). Headlines are plain type in Space Grotesk (bundled, not fetched); motion is limited to entrance fades and scroll reveals, all of which the `prefers-reduced-motion` rule in `style.css` turns off, and nothing loops. The earlier neon effects (spray-paint glow, VHS scanlines and glitch, CRT box, gradient text) were removed for legibility and WCAG 2.2.2; `web/tests/dist.test.js` holds the motion rules.

Vanilla JS with template literals (no framework) — each section is a self-contained render function. This is deliberate; don't introduce React/Vue/etc.

## Structure

- `src/page.js` — `SECTIONS` (content sections in page order), `renderPage()`, `initPage()`. `prerender.js` (a Vite plugin) renders `renderPage()` into `index.html`'s `#app` at build time and in dev, so the HTML carries the content without JavaScript; `main.js` only marks `<html>` with `.js` and calls `initPage()`.
- `src/sections/` — one module per section, exporting its anchor `id` and `render()`. `nav.js` and `footer.js` are the page chrome; `nav.js` owns `NAV_LINKS`.
- `src/components/` — shared pieces, each exporting `render…()` and, if interactive, `init…()` (section header, timeline, mobile nav, back-to-top).
- `src/content.js` — price, buy URL, free file limit and other product facts used in more than one place.

## Tests

`npm test` (Vitest) runs `web/tests/`: timeline maths, token wiring, component behaviour in jsdom, a page smoke test (unique ids, every `#anchor` has a target, content constants used everywhere, the timeline slider working from `initPage()`), and `dist.test.js` against the built `web/dist` — run `npm run build` first (`make test-web` does).

## Color pipeline

`design/tokens.json` is the single source of truth for colors, shared between web and the macOS app. Don't define colors in CSS or Tailwind config directly — always go through tokens. The pipeline:

- Web: `design/tokens.json` → `web/tokens.js` → `tailwind.config.js` at build time. Tokens become Tailwind colours (`accent`, with `accent-300/400/500` for its shades, and `neutral-850/925/950` for the backgrounds) and `:root` CSS variables holding `r g b` triplets. In `style.css` write `rgb(var(--accent))` or `rgb(var(--accent) / 0.3)`, never a hex or `rgba(...)` of a token colour. The site has one brand colour, the accent; other hues are only for meaning (success and failure in the timeline).
- macOS app: `design/tokens.json` → `design/generate-colorsets.py` → `Assets.xcassets` color sets. `python3 design/generate-colorsets.py --check` exits 1 if the colour sets have drifted from the tokens.
- App icon, favicons and the nav/footer logo: `design/generate-app-icon.py` draws the mark (globe and playhead) from one geometry, in the `accent` and `bg-primary` tokens, and writes `AppIcon.png`, `apple-touch-icon.png`, `favicon.png` and `favicon.svg`.

Changing a color in `tokens.json` updates the website at the next build; re-run `generate-colorsets.py` for the app.

## Screenshot protocol

Mandatory for every change to files under `web/`:

1. Run screenshots before committing: `npm run screenshot --prefix web`
2. Read and share each saved screenshot image with the user using the Read tool before committing, so they can review the rendered output
3. Screenshots overwrite PNGs in `design/screenshots/` with fixed names (`<section id>.png` for each entry in `SECTIONS`, plus `full.png`) so each commit shows a visual diff. A full run deletes any other PNG there.

If the Playwright browser is missing: `npx playwright install chromium` inside `web/`.
