/**
 * Renders the page into index.html's #app so the HTML carries the content
 * itself; main.js then only attaches behaviour. The dev server and the build
 * load src/page.js the same way, through Vite's SSR module loader.
 */
import { createServer } from 'vite'

const EMPTY_APP = '<div id="app"></div>'
const PAGE_MODULE = '/src/page.js'

export function prerender({ fsAllow }) {
  let root
  let devServer

  async function renderPage() {
    if (devServer) {
      const { renderPage } = await devServer.ssrLoadModule(PAGE_MODULE)
      return renderPage()
    }
    const server = await createServer({
      root,
      configFile: false,
      server: { middlewareMode: true, fs: { allow: fsAllow } },
      appType: 'custom',
    })
    try {
      const { renderPage } = await server.ssrLoadModule(PAGE_MODULE)
      return renderPage()
    } finally {
      await server.close()
    }
  }

  return {
    name: 'prerender',
    configResolved(config) {
      root = config.root
    },
    configureServer(server) {
      devServer = server
    },
    // Only the home page is prerendered; buy.html draws its own steps.
    async transformIndexHtml(html, { path }) {
      if (path !== '/index.html') return html
      if (!html.includes(EMPTY_APP)) throw new Error(`index.html has no ${EMPTY_APP} to render into`)
      return html.replace(EMPTY_APP, `<div id="app">${await renderPage()}</div>`)
    },
  }
}
