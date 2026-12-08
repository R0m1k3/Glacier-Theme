// Measures what Glacier costs the browser, next to stock Unraid, on the mock pages served by
// render.mjs. Two scenarios per page, with the CPU slowed down 4x (a laptop or a phone):
//   scroll  the page scrolled top to bottom and back;
//   live    what a running server does every second: texts and bars rewritten in place.
// Prints the main-thread time per kind of work (ms) and the slowest frames.
//
//   SERVE=1 GL_PORT=8090 node test/render.mjs /path/to/unraid/webgui &
//   node test/perf.mjs [http://127.0.0.1:8090]      PAGES=a,b MODES=stock,glacier,dark WIDTH=1920
//   To find a culprit: BLOCK=<regex of URLs not to load>, EVAL=<script run in the page first>.
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');

const base = process.argv[2] || 'http://127.0.0.1:8090';
const pages = (process.env.PAGES || 'dashboard-full,docker-full,main-array,apps-home-wrapped').split(',');
const modes = (process.env.MODES || 'stock,glacier,dark').split(',');
const width = Number(process.env.WIDTH) || 1920;
const KINDS = { style: ['UpdateLayoutTree', 'RecalculateStyles'], layout: ['Layout'], paint: ['Paint', 'PrePaint', 'Layerize', 'UpdateLayerTree', 'Commit'], raster: ['RasterTask', 'ImageDecodeTask'], script: ['FunctionCall', 'EvaluateScript', 'TimerFire', 'FireAnimationFrame', 'EventDispatch'] };

const browser = await chromium.launch();

async function traced(tab, cdp, run) {
  const events = [];
  const onData = (d) => events.push(...d.value);
  cdp.on('Tracing.dataCollected', onData);
  await cdp.send('Tracing.start', { transferMode: 'ReportEvents', traceConfig: { includedCategories: ['devtools.timeline', 'disabled-by-default-devtools.timeline', 'cc'] } });
  const frames = await run();
  const done = new Promise((r) => cdp.once('Tracing.tracingComplete', r));
  await cdp.send('Tracing.end');
  await done;
  cdp.off('Tracing.dataCollected', onData);
  const sums = {};
  for (const [kind, names] of Object.entries(KINDS)) {
    sums[kind] = Math.round(events.filter((e) => e.ph === 'X' && names.includes(e.name)).reduce((s, e) => s + e.dur, 0) / 1000);
  }
  frames.sort((a, b) => a - b);
  sums.p95 = Math.round(frames[Math.floor(frames.length * 0.95)] || 0);
  sums.max = Math.round(frames[frames.length - 1] || 0);
  sums.slow = frames.filter((f) => f > 34).length + '/' + frames.length;
  return sums;
}

// Scrolls the document down and up in 60 steps each way, one per frame; returns frame times.
const scroll = () => new Promise((resolve) => {
  const el = document.scrollingElement;
  const max = el.scrollHeight - innerHeight;
  const frames = [];
  let i = 0;
  let last = performance.now();
  (function step(now) {
    frames.push(now - last);
    last = now;
    i += 1;
    el.scrollTop = max * (i <= 60 ? i / 60 : (120 - i) / 60);
    if (i < 120) requestAnimationFrame(step); else resolve(frames.slice(1));
  })(last);
});

// 40 rounds of the updates Unraid pushes: numbers rewritten, bar widths changed.
const live = () => new Promise((resolve) => {
  const box = document.getElementById('displaybox') || document.body;
  const texts = [...box.querySelectorAll('span, td, div')].filter((e) => !e.children.length && /\d/.test(e.textContent) && e.textContent.length < 24).slice(0, 150);
  const bars = [...box.querySelectorAll('.usage-disk > span, .usage-bar > span')].slice(0, 80);
  const frames = [];
  let round = 0;
  let last = performance.now();
  (function step(now) {
    frames.push(now - last);
    last = now;
    round += 1;
    texts.forEach((e, n) => { e.textContent = e.textContent.replace(/\d/, String((round + n) % 10)); });
    bars.forEach((e, n) => { e.style.width = ((round * 7 + n * 13) % 100) + '%'; });
    if (round < 40) requestAnimationFrame(step); else resolve(frames.slice(1));
  })(last);
});

const rows = [];
for (const name of pages) {
  for (const mode of modes) {
    const ctx = await browser.newContext({ viewport: { width, height: width < 600 ? 800 : 1000 }, deviceScaleFactor: 1 });
    const tab = await ctx.newPage();
    if (process.env.BLOCK) await tab.route(new RegExp(process.env.BLOCK), (r) => r.abort());
    await tab.goto(`${base}/page/${name}/${mode}`, { waitUntil: 'networkidle' });
    await tab.evaluate(() => document.fonts.ready);
    await tab.waitForTimeout(800);
    if (process.env.EVAL) await tab.evaluate(process.env.EVAL);
    const cdp = await ctx.newCDPSession(tab);
    await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });
    for (const [label, fn] of [['scroll', scroll], ['live', live]]) {
      const sums = await traced(tab, cdp, () => tab.evaluate(fn));
      rows.push({ page: name, mode, run: label, ...sums });
    }
    await ctx.close();
  }
}
await browser.close();
console.table(rows);
