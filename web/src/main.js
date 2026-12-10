// Fonts are self-hosted, so the page makes no third-party requests.
import '@fontsource-variable/fraunces/standard.css'
import '@fontsource-variable/fraunces/standard-italic.css'
import '@fontsource-variable/inter/wght.css'
import '@fontsource/ibm-plex-mono/400.css'
import '@fontsource/ibm-plex-mono/500.css'
import '@fontsource/ibm-plex-mono/600.css'
import './style.css'

import { initPage } from './page.js'

document.documentElement.classList.add('js')
document.addEventListener('DOMContentLoaded', initPage)
