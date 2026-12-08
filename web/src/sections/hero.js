import { PRICE } from '../content.js'

export const id = 'hero'

export function render() {
  return /* html */`
    <section id="${id}" class="relative flex min-h-screen flex-col items-center justify-center overflow-hidden px-6 pt-24 pb-16">
      <!-- Background glow: one soft accent wash behind the headline -->
      <div class="pointer-events-none absolute inset-0 flex items-center justify-center" aria-hidden="true">
        <div class="h-[600px] w-[600px] rounded-full bg-accent/10 blur-3xl"></div>
      </div>

      <!-- Badge -->
      <div class="mb-6 animate-fade-up opacity-0" style="opacity:0;animation-delay:0.1s">
        <span class="section-label">macOS App</span>
      </div>

      <!-- Headline: plain type, the accent on the payoff line -->
      <h1 class="animate-fade-up opacity-0 font-display relative mx-auto max-w-3xl text-center text-4xl font-bold leading-tight tracking-tight text-white sm:text-5xl lg:text-7xl" style="opacity:0;animation-delay:0.2s">
        Every camera.<br>
        <span class="text-accent">One timeline.</span>
      </h1>

      <!-- Subheadline -->
      <p class="animate-fade-up opacity-0 mx-auto mt-6 max-w-xl text-center text-lg leading-relaxed text-white/55" style="animation-delay: 0.35s">
        Jetlag fixes timestamps across GoPro, iPhone, drone, and cinema cameras so your footage lands in
        the right place in your video editor — automatically.
      </p>

      <!-- CTAs -->
      <div class="animate-fade-up opacity-0 mt-10 flex flex-wrap items-center justify-center gap-4" style="animation-delay: 0.5s">
        <a href="#download" class="btn-primary text-base px-8 py-3.5">
          <svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
            <path d="M8 1v9M4 7l4 4 4-4M2 14h12" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
          Download free for macOS
        </a>
        <a href="#pricing" class="btn-secondary text-base px-8 py-3.5">
          Unlock Pro — one-time ${PRICE}
        </a>
      </div>

      <!-- Trust line -->
      <p class="animate-fade-up opacity-0 mt-6 text-sm text-white/55" style="animation-delay: 0.6s">
        Native on Apple Silicon &nbsp;·&nbsp; No subscription &nbsp;·&nbsp; Free tier included
      </p>

      <!-- App preview / diagram -->
      <div class="animate-fade-up opacity-0 mt-16 w-full max-w-4xl" style="animation-delay: 0.75s">
        <div class="relative rounded-2xl border border-white/10 bg-neutral-900/60 p-1 shadow-2xl backdrop-blur-sm">
          <!-- Fake window chrome -->
          <div class="flex items-center gap-1.5 px-4 py-3 border-b border-white/8">
            <div class="h-3 w-3 rounded-full bg-red-500/70"></div>
            <div class="h-3 w-3 rounded-full bg-yellow-500/70"></div>
            <div class="h-3 w-3 rounded-full bg-green-500/70"></div>
            <span class="ml-3 text-xs text-white/55 font-mono">Jetlag — Workflow</span>
          </div>
          <!-- Fake app content -->
          <div class="grid grid-cols-1 sm:grid-cols-[180px_1fr] min-h-[240px]">
            <!-- Sidebar -->
            <div class="border-b sm:border-b-0 sm:border-r border-white/8 p-4 flex sm:block gap-2 sm:space-y-1">
              <div class="flex items-center gap-2 rounded-lg bg-accent/15 px-3 py-2">
                <div class="h-4 w-4 rounded bg-accent/50"></div>
                <span class="text-xs text-accent font-medium">Workflow</span>
              </div>
              ${['Profiles', 'Verify'].map(name => /* html */`
                <div class="flex items-center gap-2 rounded-lg px-3 py-2">
                  <div class="h-4 w-4 rounded bg-white/15"></div>
                  <span class="text-xs text-white/60">${name}</span>
                </div>
              `).join('')}
            </div>
            <!-- Main content -->
            <div class="p-5 space-y-4">
              <div class="space-y-2">
                <div class="text-xs text-white/55 uppercase tracking-widest font-medium">Profile</div>
                <div class="inline-flex items-center gap-2 rounded-lg border border-white/10 bg-white/5 px-3 py-2 text-sm text-white/70">
                  <div class="h-2 w-2 rounded-full bg-accent-400"></div>
                  GoPro HERO12
                </div>
              </div>
              <div class="space-y-2">
                <div class="text-xs text-white/55 uppercase tracking-widest font-medium">Pipeline</div>
                <div class="flex items-center gap-1">
                  ${['Ingest', 'Tag', 'Set Timestamps', 'Organize', 'Gyroflow'].map((step, i, steps) => /* html */`
                    <div class="rounded px-2 py-1 text-xs font-medium ${i < 4 ? 'bg-accent/15 text-accent-300' : 'bg-white/5 text-white/55'}">${step}</div>
                    ${i < steps.length - 1 ? '<div class="text-white/55 text-xs" aria-hidden="true">›</div>' : ''}
                  `).join('')}
                </div>
              </div>
              <div class="mt-2 rounded-xl bg-neutral-950/60 p-3 font-mono text-xs leading-relaxed text-white/55">
                <span class="text-green-400/80">✓</span> GH012345.MP4 &nbsp; birth → 2024-03-15 08:07:22 +0800<br>
                <span class="text-green-400/80">✓</span> IMG_0923.MOV &nbsp; birth → 2024-03-15 08:09:44 +0800<br>
                <span class="text-green-400/80">✓</span> DJI_0011.MP4 &nbsp; birth → 2024-03-15 08:11:03 +0800<br>
                <span class="text-accent/60">→</span> 3 files processed, 0 errors
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  `
}
