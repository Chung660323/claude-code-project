// 用 Chromium 把 HTML 印成 PDF。用法：node render.js <in.html> <out.pdf> [tagged]
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const [inp, out, outline] = process.argv.slice(2);
  const b = await chromium.launch();
  const p = await b.newPage();
  await p.goto('file://' + path.resolve(inp), { waitUntil: 'load' });
  await p.evaluate(() => document.fonts.ready);
  await p.pdf({ path: out, preferCSSPageSize: true, printBackground: true,
                outline: false, tagged: outline === 'tagged' });
  await b.close();
})().catch(e => { console.error(e); process.exit(1); });
