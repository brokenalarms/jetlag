// Headline face, bundled by Vite so the page makes no font request to a third party.
import '@fontsource-variable/space-grotesk'
import './style.css'

import { initPage } from './page.js'

document.documentElement.classList.add('js')
document.addEventListener('DOMContentLoaded', initPage)
