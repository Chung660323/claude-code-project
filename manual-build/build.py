#!/usr/bin/env python3
"""把手冊的 HTML 匯出檔排成出版用的 HTML（封面、版權頁、目次、圖目次、各章）。
用法：build.py <輸入 doc.html> <輸出 book.html> [pages.json]
pages.json 有的話，把目次頁碼填進去；沒有就填佔位符。"""
import sys, re, json, html
from bs4 import BeautifulSoup, NavigableString
from PIL import Image

SRC, OUT = sys.argv[1], sys.argv[2]
PAGES = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {}

TITLE = "兵推系統操作手冊"
DATE_ZH = "2026 年 12 月 12 日"
EDITOR = "Chung Kao Ying"
SYS_URL = "https://claude.ai/artifact/YPV3VYqQ7wdBkUqaypphDm"
DOC_URL = "https://claude.ai/artifact/HqofRPmMpojHAyXgGi7DVr"
CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"

soup = BeautifulSoup(open(SRC, encoding="utf-8").read(), "html.parser")

# 去掉線上版的標題列與日期／作者列（改放封面與版權頁）
soup.find("h1").decompose()
first_p = soup.find("p")
if first_p and first_p.find("time"):
    first_p.decompose()

DIAGRAM = """<svg class="diagram" viewBox="0 0 1000 360" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="每回合循環：下達想定、回覆或提交命令、結算本回合，判斷是否為最後一回合；否則進入下一回合，是則進入復盤">
<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#5b6675"/></marker></defs>
<g font-family="Noto Sans CJK TC" text-anchor="middle">
<g stroke="#5b6675" stroke-width="2" fill="none">
<path d="M210,140 H252" marker-end="url(#ah)"/>
<path d="M450,140 H492" marker-end="url(#ah)"/>
<path d="M690,140 H732" marker-end="url(#ah)"/>
<path d="M835,85 V40 H115 V97" marker-end="url(#ah)"/>
<path d="M835,195 V252" marker-end="url(#ah)"/>
</g>
<g stroke="#5b6675" stroke-width="2" fill="#fff">
<rect x="20" y="100" width="190" height="80" rx="10"/>
<rect x="260" y="100" width="190" height="80" rx="10"/>
<rect x="500" y="100" width="190" height="80" rx="10"/>
<path d="M835,85 L935,140 L835,195 L735,140 z"/>
</g>
<rect x="745" y="258" width="180" height="80" rx="10" fill="#e3ecf7" stroke="#14325c" stroke-width="2.5"/>
<g font-size="22" font-weight="700" fill="#1a1a1a">
<text x="115" y="136">下達想定</text><text x="355" y="136">回覆或提交命令</text><text x="595" y="136">結算本回合</text><text x="835" y="294">復盤 AAR</text>
</g>
<g font-size="17" fill="#4a5462">
<text x="115" y="164">導調組</text><text x="355" y="164">參演者</text><text x="595" y="164">導調組</text><text x="835" y="321">討論與改善</text>
</g>
<text x="835" y="147" font-size="19" fill="#1a1a1a">最後一回合？</text>
<g font-size="17" fill="#4a5462"><text x="475" y="30">否：進入下一回合</text><text x="848" y="232" text-anchor="start">是：演練結束</text></g>
</g></svg>"""

def text_of(el):
    return el.get_text("", strip=True)

# ---- 圖：<p><img></p><p>圖N　說明</p><ul>①…</ul> 合成一個圖塊 ----
fig_list = []
for img in list(soup.find_all("img")):
    p = img.parent
    cap = p.find_next_sibling()
    m = re.match(r"圖(\d+)　(.+)", text_of(cap)) if cap else None
    if not m:
        raise SystemExit("找不到圖說：" + img.get("src"))
    num, captext = m.group(1), m.group(2)
    blob = img["src"].split("/")[-1]
    path = f"img/{blob}.png"
    w, h = Image.open(path).size
    # 同一比例尺：800 像素寬排 74 毫米；太長的圖改以高度 226 毫米為上限
    wmm = min(74.0, 226.0 * w / h)
    nxt = cap.find_next_sibling()
    fig = soup.new_tag("figure", attrs={"class": "fig", "id": f"fig{num}",
                                         "style": f"grid-template-columns:{wmm:.1f}mm 1fr"})
    shot = soup.new_tag("div", attrs={"class": "shot"})
    new_img = soup.new_tag("img", attrs={"src": path, "alt": img.get("alt", ""),
                                          "style": f"width:{wmm:.1f}mm"})
    shot.append(new_img)
    fc = BeautifulSoup(f'<figcaption><b>圖{num}</b>　{html.escape(captext)}</figcaption>', "html.parser")
    shot.append(fc)
    fig.append(shot)
    if nxt and nxt.name == "ul" and all(text_of(li)[:1] in CIRCLED for li in nxt.find_all("li", recursive=False)):
        nxt.extract()
        nxt["class"] = "callouts"
        fig.append(nxt)
    else:
        fig["class"] = "fig solo"
    p.replace_with(fig)
    cap.decompose()
    fig_list.append((num, captext))

# ---- 流程圖 ----
emb = soup.find("figure", attrs={"data-embed": True})
if emb:
    cap = text_of(emb.find("figcaption")).replace(" · ", "：")
    emb.replace_with(BeautifulSoup(
        f'<figure class="flow">{DIAGRAM}<figcaption>{html.escape(cap)}</figcaption></figure>', "html.parser"))

# ---- 其他清單：說明編號清單、檢核清單 ----
for ul in soup.find_all("ul"):
    lis = ul.find_all("li", recursive=False)
    if lis and lis[0].has_attr("data-checked"):
        ul["class"] = "check"
        for li in lis:
            inp = li.find("input")
            if inp:
                inp.decompose()
            del li["data-checked"]
    elif "callouts" not in (ul.get("class") or []) and lis and all(text_of(li)[:1] in CIRCLED for li in lis):
        ul["class"] = "callouts"

# 連結：網址很長，允許任意處換行
for a in soup.find_all("a"):
    a["class"] = "url"

# 表格：第一欄是短名稱時不換行
for t in soup.find_all("table"):
    t["class"] = "tbl"

# ---- 切章 ----
chapters = []  # (no, title, [nodes])
sections = []  # (id, label, chapter_no)
cur = None
for node in list(soup.contents):
    if isinstance(node, NavigableString):
        if node.strip() == "":
            continue
    if getattr(node, "name", None) == "h2":
        t = text_of(node)
        no, title = t.split("　", 1)
        cur = {"no": re.search(r"\d+", no).group(), "label": no, "title": title, "nodes": []}
        chapters.append(cur)
        continue
    if cur is None:
        raise SystemExit("第一章之前有內容")
    if getattr(node, "name", None) == "h3":
        t = text_of(node)
        sid = "s" + t.split("　")[0].replace(".", "-")
        node["id"] = sid
        sections.append((sid, t, cur["no"]))
    cur["nodes"].append(node)

def pg(key):
    v = PAGES.get(key)
    return str(v) if v is not None else "000"

# ---- 目次 ----
toc = ['<section class="front toc"><h1 class="fronth">目　次</h1><ol class="toclist">']
for ch in chapters:
    toc.append(f'<li class="tch"><a href="#ch{ch["no"]}"><span class="tl">{ch["label"]}　{html.escape(ch["title"])}</span>'
               f'<span class="dots"></span><span class="pn">{pg("ch"+ch["no"])}</span></a></li>')
    for sid, label, chno in sections:
        if chno == ch["no"]:
            num, name = label.split("　", 1)
            toc.append(f'<li class="tsec"><a href="#{sid}"><span class="tl"><span class="sn">{num}</span>{html.escape(name)}</span>'
                       f'<span class="dots"></span><span class="pn">{pg(sid)}</span></a></li>')
toc.append("</ol></section>")

lof = ['<section class="front lof"><h1 class="fronth">圖 目 次</h1><ol class="toclist">']
for num, cap in fig_list:
    lof.append(f'<li class="tsec"><a href="#fig{num}"><span class="tl"><span class="fn">圖{num}</span>{html.escape(cap)}</span>'
               f'<span class="dots"></span><span class="pn">{pg("fig"+num)}</span></a></li>')
lof.append("</ol></section>")

# ---- 封面與版權頁 ----
cover = f"""<section class="cover">
<div class="cv-top"><div class="cv-eyebrow">兵推系統原型　連線演練</div></div>
<div class="cv-main"><h1 class="cv-title">{TITLE}</h1>
<div class="cv-rule"></div>
<div class="cv-sub">導調組・參演者・觀察員　適用</div></div>
<div class="cv-foot">{DATE_ZH}</div>
</section>"""

colophon = f"""<section class="front colophon"><div class="colo">
<table class="colo-t">
<tr><th>書　　名</th><td>{TITLE}</td></tr>
<tr><th>適用系統</th><td>兵推系統原型（連線演練）</td></tr>
<tr><th>版本日期</th><td>{DATE_ZH}</td></tr>
<tr><th>編　　製</th><td>{EDITOR}</td></tr>
<tr><th>系統連結</th><td class="url">{SYS_URL}</td></tr>
<tr><th>線上版手冊</th><td class="url">{DOC_URL}</td></tr>
</table>
<p class="colo-note">資料性質：系統內全部單位為虛擬編制，參數為示意、未經驗證，不得當作實際評估。</p>
</div></section>"""

body = []
for ch in chapters:
    inner = "".join(str(n) for n in ch["nodes"])
    body.append(f'<section class="chapter" data-ch="{ch["no"]}"><header class="chhead" id="ch{ch["no"]}">'
                f'<div class="chno">{ch["label"]}</div><h2>{html.escape(ch["title"])}</h2></header>{inner}</section>')

CSS = open(__file__.rsplit("/", 1)[0] + "/book.css", encoding="utf-8").read()
doc = f"""<!doctype html><html lang="zh-Hant-TW"><head><meta charset="utf-8"><title>{TITLE}</title>
<style>{CSS}</style></head><body>
{cover}{colophon}{''.join(toc)}{''.join(lof)}<main>{''.join(body)}</main></body></html>"""
open(OUT, "w", encoding="utf-8").write(doc)

# 給排頁程式用的對照：要找頁碼的項目（依文件順序）
targets = [("ch" + ch["no"], ch["title"]) for ch in chapters]
order = []
for ch in chapters:
    order.append(("ch" + ch["no"], ch["title"]))
    for sid, label, chno in sections:
        if chno == ch["no"]:
            order.append((sid, label))
            # 該節裡的圖
    # 圖放在後面以章節內順序處理
json.dump({"chapters": [(c["no"], c["label"] + "　" + c["title"]) for c in chapters],
           "headings": order,
           "figures": [("fig" + n, f"圖{n}　{c}") for n, c in fig_list]},
          open(OUT + ".targets.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("chapters", len(chapters), "sections", len(sections), "figures", len(fig_list))
