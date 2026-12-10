/** The app icon as the site shows it: the white tile from public/favicon.svg. */
export function renderLogo(size, className = '') {
  return `<img src="/favicon.svg" width="${size}" height="${size}" alt="" aria-hidden="true" class="${className}">`
}
