#!/usr/bin/env python3
"""排出最終 PDF：兩次排版填目次頁碼，再蓋上頁首（章名）與頁碼。"""
import json, os, re, subprocess, sys
from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject, DictionaryObject, NumberObject, ArrayObject

D = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(D, "exp/doc.html")
OUTPDF = sys.argv[1] if len(sys.argv) > 1 else os.path.normpath(os.path.join(D, "..", "兵推系統操作手冊（出版版）", "兵推系統操作手冊.pdf"))
TITLE = "兵推系統操作手冊"

def run(*a):
    subprocess.run(a, check=True, cwd=D)

def norm(s):
    return re.sub(r"\s+", "", s)

def page_texts(pdf):
    t = subprocess.run(["pdftotext", "-enc", "UTF-8", pdf, "-"], capture_output=True, text=True, check=True).stdout
    return [norm(x) for x in t.split("\f")]

def locate(pdf, tg):
    pages = page_texts(pdf)
    def seq(items, start=0):
        res, i = {}, start
        for key, text in items:
            n = norm(text)
            j = i
            while j < len(pages) and n not in pages[j]:
                j += 1
            if j == len(pages):
                raise SystemExit(f"找不到：{key} {text}")
            res[key] = j
            i = j
        return res
    # 前置頁也有這些字（目次），所以從封面後、第一章開頭的那頁開始找：
    ch1 = norm(tg["chapters"][0][1].split("　", 1)[1])
    # 目次頁也含第一章標題，取最後一個「頁首就是第1章」的頁：找含 "第1章" 標籤且含標題、且不含 "目次" 的頁
    first = next(i for i, p in enumerate(pages) if ch1 in p and "目次" not in p and "目　次" not in p and i > 1)
    h = seq(tg["headings"], first)
    f = seq(tg["figures"], first)
    return first, h, f, len(pages) - (1 if pages[-1] == "" else 0)

os.makedirs(os.path.dirname(os.path.abspath(OUTPDF)), exist_ok=True)
book = os.path.join(D, "book.html")
run("python3", "build.py", SRC, book)
tg = json.load(open(book + ".targets.json", encoding="utf-8"))
run("node", "render.js", book, "pass1.pdf")
first, h, f, n1 = locate(os.path.join(D, "pass1.pdf"), tg)
pages = {k: v - first + 1 for k, v in {**h, **f}.items()}
json.dump(pages, open(os.path.join(D, "pages.json"), "w"), indent=1)
run("python3", "build.py", SRC, book, "pages.json")
run("node", "render.js", book, "pass2.pdf", "tagged")
first2, h2, f2, n2 = locate(os.path.join(D, "pass2.pdf"), tg)
assert (first2, h2, f2) == (first, h, f), "第二次排版頁碼位移"

reader = PdfReader(os.path.join(D, "pass2.pdf"))
N = len(reader.pages)
chstart = {h["ch" + no]: (no, label) for no, label in tg["chapters"]}

def roman(n):
    vals = [(10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")]
    s = ""
    for v, r in vals:
        while n >= v:
            s += r; n -= v
    return s

# 蓋章用的頁面：每頁一張 A4，只有頁首與頁碼
rows = []
cur = None
for i in range(N):
    head = foot = ""
    if i == 0:
        pass
    elif i < first:
        foot = roman(i + 1)
    else:
        if i in chstart:
            cur = chstart[i]
        else:
            head = f'<div class="hl">{TITLE}</div><div class="hr">{cur[1]}</div>'
        foot = str(i - first + 1)
    rows.append(f'<div class="pg"><div class="hd">{head}</div><div class="ft">{foot}</div></div>')
ov = f"""<!doctype html><html lang="zh-Hant-TW"><head><meta charset="utf-8"><style>
@page {{ size: A4; margin: 0; }}
body {{ margin: 0; font-family: "Noto Sans CJK TC"; color: #4a5462; }}
.pg {{ width: 210mm; height: 297mm; position: relative; break-after: page; overflow: hidden; }}
.hd {{ position: absolute; left: 20mm; right: 20mm; top: 11mm; height: 6mm; font-size: 8pt; }}
.hd:not(:empty) {{ border-bottom: 0.5pt solid #9aa3ad; }}
.hl {{ position: absolute; left: 0; bottom: 1.2mm; letter-spacing: 0.1em; }}
.hr {{ position: absolute; right: 0; bottom: 1.2mm; }}
.ft {{ position: absolute; left: 0; right: 0; bottom: 11mm; text-align: center; font-size: 9pt; letter-spacing: 0.05em; }}
</style></head><body>{''.join(rows)}</body></html>"""
open(os.path.join(D, "overlay.html"), "w", encoding="utf-8").write(ov)
run("node", "render.js", "overlay.html", "overlay.pdf")
ovr = PdfReader(os.path.join(D, "overlay.pdf"))
assert len(ovr.pages) == N, (len(ovr.pages), N)

w = PdfWriter(clone_from=reader)
for i in range(N):
    w.pages[i].merge_page(ovr.pages[i], over=True)
# 頁碼標籤：封面、前置頁用小寫羅馬數字，正文從 1 起
w.set_page_label(0, first - 1, style="/r", start=1)
w.set_page_label(first, N - 1, style="/D", start=1)
w.add_metadata({"/Title": TITLE, "/Author": "Chung Kao Ying", "/Subject": "兵推系統原型 連線演練 操作手冊",
                "/Creator": TITLE, "/Producer": TITLE})
# 書籤：目次、圖目次、各章（下含各節）
ptxt = page_texts(os.path.join(D, "pass2.pdf"))
toc_i = next(i for i in range(first) if ptxt[i].startswith("目次"))
lof_i = next(i for i in range(first) if ptxt[i].startswith("圖目次"))
w._root_object.pop(NameObject("/Outlines"), None)
w.add_outline_item("目次", toc_i)
w.add_outline_item("圖目次", lof_i)
chap_item = None
for key, text in tg["headings"]:
    if key.startswith("ch"):
        no = key[2:]
        label = dict((n, l) for n, l in tg["chapters"])[no]
        chap_item = w.add_outline_item(label, h[key])
    else:
        w.add_outline_item(text, h[key], parent=chap_item)
w.page_mode = "/UseOutlines"
for pg_ in w.pages:
    pg_.compress_content_streams()
w.compress_identical_objects(remove_identicals=True, remove_orphans=True)
with open(OUTPDF, "wb") as fh:
    w.write(fh)
print(json.dumps({"pages": N, "front": first, "body": N - first, "out": OUTPDF}, ensure_ascii=False))
