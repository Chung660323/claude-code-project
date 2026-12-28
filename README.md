# claude-code-project

這個版本庫存放用 Claude Code 做的工作成果。

## 內容

| 資料夾 | 是什麼 |
| --- | --- |
| `兵推系統操作手冊（出版版）/` | 手冊成品：PDF（A4，44 頁，可直接印刷或發送）與 Word（可再編輯） |
| `manual-build/` | 排出上面兩個檔案的工具與原稿（線上手冊的匯出檔、27 張截圖） |
| `my-typewriter-mode/` | Obsidian「打字機模式」外掛：打字或用方向鍵移動時，讓正在打的那一行停在畫面中間 |
| `my-typewriter-mode-test/` | 打字機模式外掛的模擬測試（20 項） |
| `wargame-system/` | 兵推系統原型的頁面原始檔，對應線上版本 1797067989-93ef（2026 年 12 月 12 日） |

## 線上版

- 兵推系統原型：https://claude.ai/artifact/YPV3VYqQ7wdBkUqaypphDm
- 兵推系統操作手冊：https://claude.ai/artifact/HqofRPmMpojHAyXgGi7DVr

`wargame-system/index.html` 只能在 Claude 網站上執行（多人入座、即時同步都靠 Claude 網站），這裡的檔案是備份。

## 安裝打字機模式外掛

1. 把整個 `my-typewriter-mode` 資料夾複製到筆記庫的 `.obsidian/plugins/` 裡。
2. 在 Obsidian 的「設定 → 第三方外掛」打開它。第一次要先關閉「受限模式」。
3. 左側工具列的鍵盤圖示，或指令面板的「切換打字機模式」可以開關。

文件底部的留白在 `styles.css`，預設 `50vh`（半個畫面）；嫌太多可改成 `40vh` 或 `30vh`。

## 重新排版手冊

需要：Python 3（beautifulsoup4、Pillow、pypdf、python-docx）、Node.js 與 Playwright（含 Chromium）、pandoc、LibreOffice、poppler（pdftotext）、Noto Sans CJK TC 與 Noto Serif CJK TC 字型。

```
cd manual-build
python3 paginate.py        # 產生 PDF
python3 docx_paginate.py   # 產生 Word
```

成品會寫進 `兵推系統操作手冊（出版版）/`。手冊內容取自 `manual-build/exp/doc.html`（2026 年 12 月 12 日的線上版匯出）。線上手冊改過之後，要先重新匯出 HTML 與截圖，再排版。

## 跑外掛的模擬測試

需要 Node.js 與 Playwright（含 Chromium）。

```
cd my-typewriter-mode-test
npm install
npm test
```
