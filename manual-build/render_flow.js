// 把 build.py 裡的流程圖（向量圖）轉成高解析度圖檔 img/flow.png，給 Word 版使用。
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

(async () => {
  const src = fs.readFileSync(path.join(__dirname, 'build.py'), 'utf8');
  const svg = src.split('DIAGRAM = """')[1].split('"""')[0].replace('class="diagram"', 'width="1000" height="360"');
  const browser = await chromium.launch();
  const page = await browser.newPage({ deviceScaleFactor: 4 });
  await page.setContent(`<html><body style="margin:0;background:#fff"><div id="d" style="width:1000px;padding:10px;background:#fff">${svg}</div></body></html>`);
  await page.evaluate(() => document.fonts.ready);
  await (await page.$('#d')).screenshot({ path: path.join(__dirname, 'img', 'flow.png') });
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
