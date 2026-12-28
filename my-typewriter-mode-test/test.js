// 模擬測試：在真的 CodeMirror 編輯器裡測打字機模式
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const results = [];
function check(name, ok, detail) {
  results.push({ name, ok, detail });
  console.log(`${ok ? '通過' : '失敗'}  ${name}  ${detail || ''}`);
}

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1000, height: 800 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto('file://' + path.join(__dirname, 'index.html'));
  await page.evaluate((css) => { document.getElementById('plugincss').textContent = css; },
    fs.readFileSync(path.join(__dirname, '..', 'my-typewriter-mode', 'styles.css'), 'utf8'));
  await page.waitForFunction(() => window.__ready);
  const tw = (expr) => page.evaluate(expr);
  const settle = () => page.waitForTimeout(120);
  const lh = await tw(() => __tw.lineHeight());
  const near = (v) => v !== null && Math.abs(v) <= 4;

  check('外掛預設是開的，畫面加上開啟標記', await tw(() => document.body.classList.contains('my-typewriter-mode')));
  check('底部留白是 50vh（視窗高 800，應為 400px）', (await tw(() => __tw.padBottom())) === '400px', await tw(() => __tw.padBottom()));
  check('有工具列按鈕（鍵盤圖示）與指令「切換打字機模式」',
    (await tw(() => __tw.app._ribbon[0].icon + '|' + __tw.app._commands[0].name)) === 'keyboard|切換打字機模式');

  // 用程式把游標放到第 100 行（不是使用者操作，不應觸發）
  await tw(() => { const v = __tw.view; v.focus(); const pos = v.state.doc.line(100).to; v.dispatch({ selection: { anchor: pos }, scrollIntoView: true }); });
  await settle();
  const offProg = await tw(() => __tw.caretOffset());
  check('程式移動游標不會觸發置中', !near(offProg), `游標離中線 ${offProg}px`);

  await page.keyboard.type('abc');
  await settle();
  let off = await tw(() => __tw.caretOffset());
  check('打字後，游標那行停在中間', near(off), `離中線 ${off}px`);

  // 同一行繼續打字：不該再捲（不抖）
  const st0 = await tw(() => __tw.scrollTop());
  await tw(() => { window.__scrolls = 0; __tw.view.scrollDOM.addEventListener('scroll', () => window.__scrolls++); });
  await page.keyboard.type('def');
  await settle();
  check('同一行繼續打字，畫面不動', (await tw(() => window.__scrolls)) === 0 && (await tw(() => __tw.scrollTop())) === st0,
    `捲動次數 ${await tw(() => window.__scrolls)}`);

  let allOk = true; const offs = [];
  for (let i = 0; i < 5; i++) {
    await page.keyboard.press('ArrowDown');
    await settle();
    const o = await tw(() => __tw.caretOffset());
    offs.push(o); if (!near(o)) allOk = false;
  }
  check('方向鍵往下 5 次，每次都停在中間', allOk, `離中線 ${offs.join(', ')}px`);
  await page.keyboard.press('ArrowUp'); await page.keyboard.press('ArrowUp');
  await settle();
  off = await tw(() => __tw.caretOffset());
  check('方向鍵往上也停在中間', near(off), `離中線 ${off}px`);

  // 滑鼠點畫面上方某一行：不觸發
  const before = await tw(() => __tw.scrollTop());
  const lineBefore = await tw(() => __tw.line());
  const box = await page.locator('.cm-scroller').boundingBox();
  await page.mouse.click(box.x + 300, box.y + 3 * lh);
  await settle(); await page.waitForTimeout(300);
  const after = await tw(() => __tw.scrollTop());
  const lineAfter = await tw(() => __tw.line());
  check('滑鼠點別行，畫面不跳', after === before && lineAfter !== lineBefore, `捲動位置 ${before}→${after}，第 ${lineBefore}→${lineAfter} 行`);

  // 中文輸入法：組字中不捲動，選字完成才置中一次
  const cdp = await page.context().newCDPSession(page);
  await page.keyboard.press('End');   // 這是鍵盤操作，會先置中
  await settle();
  await page.mouse.click(box.x + 300, box.y + 3 * lh); // 再用滑鼠點到上方，製造「不在中間」的狀態
  await page.keyboard.press('End');
  await page.mouse.click(box.x + 300, box.y + 3 * lh);
  await settle();
  const offBeforeIme = await tw(() => __tw.caretOffset());
  const stIme = await tw(() => __tw.scrollTop());
  await tw(() => { window.__scrolls = 0; });
  for (const t of ['ㄓ', 'ㄓㄨ', 'ㄓㄨㄥ', '中', '中ㄨ', '中ㄨㄣ', '中文']) {
    await cdp.send('Input.imeSetComposition', { text: t, selectionStart: t.length, selectionEnd: t.length });
    await page.waitForTimeout(60);
  }
  const scrollsDuringIme = await tw(() => window.__scrolls);
  const stDuring = await tw(() => __tw.scrollTop());
  check('注音組字中，畫面完全不動', scrollsDuringIme === 0 && stDuring === stIme, `組字時捲動 ${scrollsDuringIme} 次（組字前游標離中線 ${offBeforeIme}px）`);
  await cdp.send('Input.insertText', { text: '中文' });
  await settle(); await page.waitForTimeout(150);
  off = await tw(() => __tw.caretOffset());
  const scrollsAfter = await tw(() => window.__scrolls);
  const txt = await tw(() => { const v = __tw.view; const l = v.state.doc.lineAt(v.state.selection.main.head); return l.text.slice(Math.max(0, v.state.selection.main.head - l.from - 4), v.state.selection.main.head - l.from); });
  check('選字完成後置中一次', near(off) && txt.endsWith('中文'), `離中線 ${off}px，捲動 ${scrollsAfter} 次，游標前文字「${txt}」`);

  // 語音輸入式的長組字：一段話持續長出來、跨好幾行，組字中不跟著抖
  await page.mouse.click(box.x + 300, box.y + 3 * lh);
  await settle();
  await tw(() => { window.__trace = []; const s = __tw.view.scrollDOM; s.addEventListener('scroll', () => window.__trace.push(Math.round(s.scrollTop))); });
  let sentence = '';
  const words = '今天下午兩點在指揮所召開協調會議請各單位準時出席並攜帶最新的狀況資料與兵力部署表會後各組回報處置情形'.split('');
  for (const w of words.concat(words)) {
    sentence += w;
    await cdp.send('Input.imeSetComposition', { text: sentence, selectionStart: sentence.length, selectionEnd: sentence.length });
  }
  await page.waitForTimeout(100);
  const traceDuring = await tw(() => window.__trace.slice());
  await cdp.send('Input.insertText', { text: sentence });
  await settle(); await page.waitForTimeout(150);
  off = await tw(() => __tw.caretOffset());
  const traceAll = await tw(() => window.__trace.slice());
  const backAndForth = traceAll.some((v, i) => i > 1 && (v - traceAll[i - 1]) * (traceAll[i - 1] - traceAll[i - 2]) < 0);
  check('語音式長句組字：組字中不來回抖，說完置中', near(off) && !backAndForth,
    `組字中捲動 ${traceDuring.length} 次、全程 ${traceAll.length} 次、有無來回：${backAndForth ? '有' : '無'}，最後離中線 ${off}px`);

  // 語音輸入式的連續直接送字（不經組字），一小段一小段快速插入
  await page.mouse.click(box.x + 300, box.y + 3 * lh);
  await settle();
  await tw(() => { window.__trace = []; });
  const chunks = [];
  for (let i = 0; i < 25; i++) chunks.push(cdp.send('Input.insertText', { text: '收到，第' + (i + 1) + '段語音內容已經寫入編輯器。' }));
  await Promise.all(chunks);
  await settle(); await page.waitForTimeout(200);
  off = await tw(() => __tw.caretOffset());
  const tr2 = await tw(() => window.__trace.slice());
  const back2 = tr2.some((v, i) => i > 1 && (v - tr2[i - 1]) * (tr2[i - 1] - tr2[i - 2]) < 0);
  check('語音式快速連續送字：只往下捲、不來回', near(off) && !back2, `捲動 ${tr2.length} 次、有無來回：${back2 ? '有' : '無'}，最後離中線 ${off}px`);

  // 復原
  await page.keyboard.press('Control+z');
  await settle(); await page.waitForTimeout(150);
  off = await tw(() => __tw.caretOffset());
  check('復原（Ctrl+Z）後也停在中間', near(off), `離中線 ${off}px`);

  // 文件最後一行也能到中間
  await page.keyboard.press('Control+End');
  await settle(); await page.waitForTimeout(200);
  off = await tw(() => __tw.caretOffset());
  check('跳到文件最後一行，也能停在中間', near(off) && (await tw(() => __tw.line())) === 200, `第 ${await tw(() => __tw.line())} 行，離中線 ${off}px`);

  // 關閉
  await tw(() => __tw.app._commands[0].callback());
  await page.waitForTimeout(100);
  check('用指令關閉：標記拿掉、底部留白恢復', !(await tw(() => document.body.classList.contains('my-typewriter-mode'))) && (await tw(() => __tw.padBottom())) !== '400px',
    `底部留白 ${await tw(() => __tw.padBottom())}，提示「${await tw(() => window.__notices.slice(-1)[0])}」`);
  await page.keyboard.press('Control+Home');
  for (let i = 0; i < 3; i++) await page.keyboard.press('ArrowDown');
  await page.keyboard.type('xyz');
  await settle();
  off = await tw(() => __tw.caretOffset());
  check('關閉後打字，不會置中', !near(off), `離中線 ${off}px`);
  const saved = await tw(() => JSON.stringify(__tw.plugin._data));
  check('開關狀態有存起來', saved === '{"enabled":false}', saved);

  // 再打開（工具列按鈕）
  await tw(() => __tw.app._ribbon[0].cb());
  await page.waitForTimeout(100);
  for (let i = 0; i < 30; i++) await page.keyboard.press('ArrowDown');
  await settle();
  off = await tw(() => __tw.caretOffset());
  check('用工具列按鈕再打開，方向鍵又會置中', near(off) && (await tw(() => document.body.classList.contains('my-typewriter-mode'))), `離中線 ${off}px`);

  check('過程中沒有任何錯誤訊息', errors.length === 0, errors.join(' | '));
  await page.screenshot({ path: path.join(__dirname, 'shot.png') });
  await browser.close();
  const failed = results.filter((r) => !r.ok).length;
  console.log(`\n共 ${results.length} 項，失敗 ${failed} 項`);
  process.exit(failed ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(2); });
