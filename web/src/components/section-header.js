/**
 * The heading block every section opens with: a monospace kicker in the
 * accent, a serif heading and an optional lede paragraph.
 */
export function renderSectionHeader({ kicker, title, lede = '', ledeClass = '' }) {
  return /* html */`
    <p class="kicker">${kicker}</p>
    <h2 class="heading">${title}</h2>
    ${lede ? `<p class="lede ${ledeClass}">${lede}</p>` : ''}
  `
}

/** A titled point under a hairline: the site's bullet. */
export function renderPoint(title, text) {
  return /* html */`
    <div class="point"><dt>${title}</dt><dd>${text}</dd></div>
  `
}
