#!/usr/bin/env python3
"""手冊 Word 版：pandoc 轉正文，python-docx 加封面、版權頁、目次、圖目次、頁首章名、頁碼。"""
import copy, html, os, re, subprocess, sys
from bs4 import BeautifulSoup
from PIL import Image
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

D = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(D, "out/兵推系統操作手冊.docx")
import json
PAGES = json.load(open(sys.argv[2], encoding="utf-8")) if len(sys.argv) > 2 else {}
TITLE = "兵推系統操作手冊"
DATE_ZH = "2026 年 12 月 12 日"
EDITOR = "Chung Kao Ying"
SYS_URL = "https://claude.ai/artifact/YPV3VYqQ7wdBkUqaypphDm"
DOC_URL = "https://claude.ai/artifact/HqofRPmMpojHAyXgGi7DVr"
CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"
SERIF, SANS = "新細明體", "微軟正黑體"
SERIF_L, SANS_L = "Times New Roman", "Arial"
NAVY, GRAY = RGBColor(0x14, 0x32, 0x5C), RGBColor(0x4A, 0x54, 0x62)

# ---------- 1. 正文 HTML（給 pandoc） ----------
soup = BeautifulSoup(open(os.path.join(D, "exp/doc.html"), encoding="utf-8").read(), "html.parser")
soup.find("h1").decompose()
fp = soup.find("p")
if fp and fp.find("time"):
    fp.decompose()

def txt(el):
    return el.get_text("", strip=True)

def styled(style, inner):
    return BeautifulSoup(f'<div data-custom-style="{style}">{inner}</div>', "html.parser")

HEADS = [(("1" if h.name == "h2" else "2"), txt(h)) for h in soup.find_all(["h2", "h3"])]
FIGS = [txt(p) for p in soup.find_all("p") if re.match(r"圖\d+　", txt(p))]
json.dump({"heads": HEADS, "figs": FIGS}, open(os.path.join(D, "docx_targets.json"), "w", encoding="utf-8"), ensure_ascii=False)
for h2 in soup.find_all("h2"):
    h2.name = "h1"
for h3 in soup.find_all("h3"):
    h3.name = "h2"

for img in list(soup.find_all("img")):
    p = img.parent
    cap = p.find_next_sibling()
    blob = img["src"].split("/")[-1]
    path = os.path.join(D, f"img/{blob}.png")
    w, h = Image.open(path).size
    wcm = min(7.4, 21.0 * w / h)
    nxt = cap.find_next_sibling()
    parts = [f'<div data-custom-style="圖片"><p><img src="{path}" alt="{html.escape(img.get("alt",""))}" width="{wcm:.2f}cm"></p></div>',
             f'<div data-custom-style="圖說"><p>{html.escape(txt(cap))}</p></div>']
    if nxt and nxt.name == "ul" and all(txt(li)[:1] in CIRCLED for li in nxt.find_all("li", recursive=False)):
        items = "".join(f"<p>{html.escape(txt(li))}</p>" for li in nxt.find_all("li", recursive=False))
        parts.append(f'<div data-custom-style="圖示說明">{items}</div>')
        nxt.decompose()
    p.replace_with(BeautifulSoup("".join(parts), "html.parser"))
    cap.decompose()

emb = soup.find("figure", attrs={"data-embed": True})
if emb:
    cap = txt(emb.find("figcaption")).replace(" · ", "：")
    emb.replace_with(BeautifulSoup(
        f'<div data-custom-style="圖片"><p><img src="{D}/img/flow.png" alt="每回合循環流程圖" width="13.6cm"></p></div>'
        f'<div data-custom-style="流程圖說"><p>{html.escape(cap)}</p></div>', "html.parser"))

for ul in list(soup.find_all("ul")):
    lis = ul.find_all("li", recursive=False)
    if lis and lis[0].has_attr("data-checked"):
        ul.replace_with(styled("檢核項目", "".join(f"<p>☐　{html.escape(txt(li))}</p>" for li in lis)))
    elif lis and all(txt(li)[:1] in CIRCLED for li in lis):
        ul.replace_with(styled("圖示說明", "".join(f"<p>{html.escape(txt(li))}</p>" for li in lis)))

body_html = os.path.join(D, "docx_body.html")
open(body_html, "w", encoding="utf-8").write(f'<!doctype html><html lang="zh-Hant-TW"><head><meta charset="utf-8"></head><body>{soup}</body></html>')

# ---------- 2. 樣式範本 ----------
ref = os.path.join(D, "reference.docx")
subprocess.run(["pandoc", "-o", ref, "--print-default-data-file", "reference.docx"], check=True)
rd = Document(ref)

def set_font(style, east, latin, size=None, bold=None, color=None):
    f = style.font
    f.name = latin
    rpr = style.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); rpr.insert(0, rf)
    for a in ("w:ascii", "w:hAnsi", "w:cs"):
        rf.set(qn(a), latin)
    rf.set(qn("w:eastAsia"), east)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        rf.attrib.pop(qn(a), None)
    if size: f.size = Pt(size)
    if bold is not None: f.bold = bold
    if color is not None: f.color.rgb = color

def para(style, before=None, after=None, line=None, align=None, keep=None, indent=None, first=None):
    pf = style.paragraph_format
    if before is not None: pf.space_before = Pt(before)
    if after is not None: pf.space_after = Pt(after)
    if line is not None: pf.line_spacing = line
    if align is not None: pf.alignment = align
    if keep is not None: pf.keep_with_next = keep
    if indent is not None: pf.left_indent = indent
    if first is not None: pf.first_line_indent = first

def find_style(name):
    for s_ in rd.styles:
        if s_.name == name or s_.element.get(qn("w:styleId")) == name.replace(" ", ""):
            return s_
    return None

BUILTIN_ID = {"toc 1": "TOC1", "toc 2": "TOC2", "table of figures": "TableofFigures"}
def get_style(name, base="Normal", kind=1):
    s_ = find_style(name)
    if s_ is None:
        s_ = rd.styles.add_style(name, kind)
        s_.base_style = find_style(base)
        if name in BUILTIN_ID:
            s_.element.set(qn("w:styleId"), BUILTIN_ID[name])
    return s_

class _S:
    def __getitem__(self, k):
        r = find_style(k)
        if r is None:
            raise KeyError(k)
        return r
S = _S()
set_font(S["Normal"], SERIF, SERIF_L, 10.5, color=RGBColor(0x1A, 0x1A, 0x1A))
para(S["Normal"], 0, 4, 1.5)
for n in ("Body Text", "First Paragraph", "Compact"):
    set_font(S[n], SERIF, SERIF_L, 10.5)
    para(S[n], 0, 4 if n != "Compact" else 2, 1.5, WD_ALIGN_PARAGRAPH.JUSTIFY)
h1 = S["Heading 1"]
set_font(h1, SANS, SANS_L, 18, True, NAVY)
para(h1, 0, 14, 1.3, WD_ALIGN_PARAGRAPH.LEFT, True)
h1.paragraph_format.page_break_before = True
ppr = h1.element.get_or_add_pPr()
bdr = OxmlElement("w:pBdr"); b = OxmlElement("w:bottom")
for k, v in (("w:val", "single"), ("w:sz", "12"), ("w:space", "6"), ("w:color", "14325C")):
    b.set(qn(k), v)
bdr.append(b); ppr.append(bdr)
h2 = S["Heading 2"]
set_font(h2, SANS, SANS_L, 13, True, NAVY)
para(h2, 14, 6, 1.3, WD_ALIGN_PARAGRAPH.LEFT, True)
for n in ("Heading 1", "Heading 2"):
    S[n].font.italic = False

st = get_style("圖片"); para(st, 6, 2, 1.0, WD_ALIGN_PARAGRAPH.CENTER, True)
st = get_style("圖說"); set_font(st, SANS, SANS_L, 9, color=GRAY); para(st, 0, 6, 1.2, WD_ALIGN_PARAGRAPH.CENTER, True)
st = get_style("流程圖說"); set_font(st, SANS, SANS_L, 9, color=GRAY); para(st, 0, 8, 1.2, WD_ALIGN_PARAGRAPH.CENTER)
st = get_style("圖示說明"); set_font(st, SERIF, SERIF_L, 10); para(st, 0, 2, 1.4, WD_ALIGN_PARAGRAPH.LEFT, None, Cm(0.75), Cm(-0.55))
st = get_style("檢核項目"); set_font(st, SERIF, SERIF_L, 10.5); para(st, 0, 3, 1.4, WD_ALIGN_PARAGRAPH.LEFT, None, Cm(0.75), Cm(-0.75))
for n, size in (("toc 1", 11), ("toc 2", 10)):
    st = get_style(n)
    set_font(st, SANS, SANS_L, size, n == "toc 1", NAVY if n == "toc 1" else None)
    para(st, 6 if n == "toc 1" else 0, 2, 1.3)
S["toc 2"].paragraph_format.left_indent = Cm(0.8)
st = get_style("table of figures"); set_font(st, SANS, SANS_L, 10); para(st, 0, 2, 1.3)
st = get_style("封面標題"); set_font(st, SANS, SANS_L, 36, True, NAVY); para(st, 0, 18, 1.2, WD_ALIGN_PARAGRAPH.LEFT)
st = get_style("封面小標"); set_font(st, SANS, SANS_L, 13, color=GRAY); para(st, 0, 6, 1.3, WD_ALIGN_PARAGRAPH.LEFT)
st = get_style("前置標題"); set_font(st, SANS, SANS_L, 20, True, NAVY); para(st, 0, 14, 1.2, WD_ALIGN_PARAGRAPH.LEFT)
st = get_style("版權頁"); set_font(st, SANS, SANS_L, 9, color=GRAY); para(st, 0, 2, 1.4, WD_ALIGN_PARAGRAPH.LEFT)
st = get_style("頁首頁尾"); set_font(st, SANS, SANS_L, 8, color=GRAY); para(st, 0, 0, 1.0)
st = get_style("表格文字"); set_font(st, SANS, SANS_L, 9); para(st, 0, 0, 1.25, WD_ALIGN_PARAGRAPH.LEFT)
rd.save(ref)

# ---------- 3. pandoc ----------
mid = os.path.join(D, "docx_mid.docx")
subprocess.run(["pandoc", body_html, "-f", "html", "-t", "docx", "--reference-doc", ref, "-o", mid,
                "--resource-path", D], check=True, cwd=D)

# ---------- 4. 後製 ----------
doc = Document(mid)
body = doc.element.body

def fld(par, instr, placeholder):
    def r(tag, **attrs):
        run = OxmlElement("w:r")
        el = OxmlElement(tag)
        for k, v in attrs.items():
            el.set(qn(k), v)
        if tag == "w:instrText":
            el.set(qn("xml:space"), "preserve"); el.text = instr
        run.append(el)
        return run
    par._p.append(r("w:fldChar", **{"w:fldCharType": "begin", "w:dirty": "true"}))
    par._p.append(r("w:instrText"))
    par._p.append(r("w:fldChar", **{"w:fldCharType": "separate"}))
    pr = par.add_run(placeholder)
    par._p.append(r("w:fldChar", **{"w:fldCharType": "end"}))
    return par

# 表格：細框線、表頭底色、字小一號
for t in doc.tables:
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblPr = t._tbl.tblPr
    for old in tblPr.findall(qn("w:tblBorders")):
        tblPr.remove(old)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}")
        for k, v in (("w:val", "single"), ("w:sz", "4"), ("w:space", "0"), ("w:color", "9AA3AD")):
            e.set(qn(k), v)
        borders.append(e)
    tblPr.append(borders)
    w = tblPr.find(qn("w:tblW"))
    if w is None:
        w = OxmlElement("w:tblW"); tblPr.append(w)
    w.set(qn("w:w"), "5000"); w.set(qn("w:type"), "pct")
    for ri, row in enumerate(t.rows):
        trPr = row._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit"); trPr.append(cs)
        if ri == 0:
            th = OxmlElement("w:tblHeader"); trPr.append(th)
        for cell in row.cells:
            if ri == 0:
                tcPr = cell._tc.get_or_add_tcPr()
                shd = OxmlElement("w:shd")
                shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), "E8EDF3")
                tcPr.append(shd)
            for p in cell.paragraphs:
                p.style = doc.styles["表格文字"]
                if ri == 0:
                    for run in p.runs:
                        run.bold = True

# 表格後的段落留一點距離
from docx.text.paragraph import Paragraph
for t in doc.tables:
    nxt = t._tbl.getnext()
    if nxt is not None and nxt.tag == qn("w:p"):
        Paragraph(nxt, t._parent).paragraph_format.space_before = Pt(8)

# 前置頁：封面、版權頁、目次、圖目次（插在正文最前面）
first_el = body[0]
def add_before(par):
    first_el.addprevious(par._p)
    return par

def new_par(text="", style=None):
    p = doc.add_paragraph(text, style=style)
    body.remove(p._p)
    return p

def page_break_par():
    p = new_par()
    p.add_run().add_break(WD_BREAK.PAGE)
    return p

from docx.enum.text import WD_LINE_SPACING, WD_TAB_ALIGNMENT, WD_TAB_LEADER

def spacer(pt):
    p = new_par()
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    p.paragraph_format.line_spacing = Pt(pt)
    p.paragraph_format.space_before = Pt(0); p.paragraph_format.space_after = Pt(0)
    return p

def fld_runs(par, kind, instr=None):
    r = OxmlElement("w:r")
    if kind == "instr":
        e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = instr
    else:
        e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), kind)
    r.append(e); par._p.append(r)

def toc_block(instr, entries):
    """entries: [(style, text, page)]；整段是一個 TOC 功能變數，結果先填好，Word 開檔時會再更新。"""
    pars = []
    for i, (style, text, page) in enumerate(entries):
        p = new_par(style=style)
        p.paragraph_format.tab_stops.add_tab_stop(Cm(17), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        if i == 0:
            fld_runs(p, "begin"); fld_runs(p, "instr", instr); fld_runs(p, "separate")
        p.add_run(f"{text}\t{page}")
        if i == len(entries) - 1:
            fld_runs(p, "end")
        pars.append(p)
    return pars

def pnum(key):
    return str(PAGES.get(key, "00"))

toc_entries = [("toc " + lv, t, pnum("h:" + t)) for lv, t in HEADS]
lof_entries = [("table of figures", t, pnum("f:" + t)) for t in FIGS]

cover = []
cover.append(spacer(150))
cover.append(new_par("兵推系統原型　連線演練", "封面小標"))
cover.append(new_par(TITLE, "封面標題"))
cover.append(new_par("導調組・參演者・觀察員　適用", "封面小標"))
cover.append(spacer(300))
cover.append(new_par(DATE_ZH, "封面小標"))
cover.append(page_break_par())
# 版權頁
cover.append(spacer(520))
for k, v in (("書　　名", TITLE), ("適用系統", "兵推系統原型（連線演練）"), ("版本日期", DATE_ZH), ("編　　製", EDITOR),
             ("系統連結", SYS_URL), ("線上版手冊", DOC_URL)):
    cover.append(new_par(f"{k}　{v}", "版權頁"))
p = new_par("資料性質：系統內全部單位為虛擬編制，參數為示意、未經驗證，不得當作實際評估。", "版權頁")
p.paragraph_format.space_before = Pt(8); cover.append(p)
cover.append(page_break_par())
cover.append(new_par("目　次", "前置標題"))
cover.extend(toc_block('TOC \\o "1-2" \\h \\z \\u', toc_entries))
cover.append(page_break_par())
cover.append(new_par("圖 目 次", "前置標題"))
lof_pars = toc_block('TOC \\h \\z \\t "圖說,1"', lof_entries)
cover.extend(lof_pars)
last = lof_pars[-1]
for p in cover:
    add_before(p)

# 分節：前置頁一節（小寫羅馬頁碼、封面不印），正文一節（阿拉伯數字從 1 起、頁首印章名）
body_sect = doc.sections[0]
def setup(sec):
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.top_margin, sec.bottom_margin = Cm(2.4), Cm(2.2)
    sec.left_margin = sec.right_margin = Cm(2.0)
    sec.header_distance = sec.footer_distance = Cm(1.1)
setup(body_sect)
front_sectPr = copy.deepcopy(body_sect._sectPr)
for el in list(front_sectPr):
    if el.tag in (qn("w:headerReference"), qn("w:footerReference")):
        front_sectPr.remove(el)
pPr = last._p.get_or_add_pPr()
pPr.append(front_sectPr)

def pg_num(sectPr, fmt, start=None):
    for old in sectPr.findall(qn("w:pgNumType")):
        sectPr.remove(old)
    e = OxmlElement("w:pgNumType"); e.set(qn("w:fmt"), fmt)
    if start: e.set(qn("w:start"), str(start))
    # pgNumType 要放在 pgMar 之後
    sectPr.find(qn("w:pgMar")).addnext(e)

pg_num(front_sectPr, "lowerRoman", 1)
tp = OxmlElement("w:titlePg"); front_sectPr.append(tp)
pg_num(body_sect._sectPr, "decimal", 1)

front_sect, body_sect = doc.sections[0], doc.sections[1]

def field_run(par, instr):
    for tag, extra in (("begin", None), ("instr", instr), ("separate", None), ("end", None)):
        r = OxmlElement("w:r")
        if tag == "instr":
            e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = instr
        else:
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), tag)
        r.append(e)
        par._p.append(r)
        if tag == "separate":
            par.add_run("1")

# 前置頁頁尾：羅馬數字置中；首頁（封面）空白
front_sect.different_first_page_header_footer = True
front_sect.header.is_linked_to_previous = False
front_sect.footer.is_linked_to_previous = False
fp = front_sect.footer.paragraphs[0]; fp.style = doc.styles["頁首頁尾"]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
field_run(fp, "PAGE")
# 正文：頁首左書名、右章名；頁尾頁碼
body_sect.different_first_page_header_footer = False
body_sect.header.is_linked_to_previous = False
body_sect.footer.is_linked_to_previous = False
hp = body_sect.header.paragraphs[0]; hp.style = doc.styles["頁首頁尾"]
hp.paragraph_format.tab_stops.add_tab_stop(Cm(17), 2)  # 靠右定位點
hp.add_run(TITLE + "\t")
field_run(hp, 'STYLEREF "Heading 1" \\* MERGEFORMAT')
hpPr = hp._p.get_or_add_pPr()
bdr = OxmlElement("w:pBdr"); b = OxmlElement("w:bottom")
for k, v in (("w:val", "single"), ("w:sz", "4"), ("w:space", "3"), ("w:color", "9AA3AD")):
    b.set(qn(k), v)
bdr.append(b); hpPr.append(bdr)
bp = body_sect.footer.paragraphs[0]; bp.style = doc.styles["頁首頁尾"]; bp.alignment = WD_ALIGN_PARAGRAPH.CENTER
field_run(bp, "PAGE")

# 第1章不需要再分頁（分節已換頁）
for p in doc.paragraphs:
    if p.style.name == "Heading 1":
        p.paragraph_format.page_break_before = False
        break

# 開檔時更新目次頁碼
settings = doc.settings.element
uf = OxmlElement("w:updateFields"); uf.set(qn("w:val"), "true")
settings.append(uf)
# 文件語言：繁體中文
for st_ in doc.styles:
    pass
core = doc.core_properties
core.title, core.author, core.subject = TITLE, EDITOR, "兵推系統原型 連線演練 操作手冊"
core.language = "zh-TW"
doc.save(OUT)
print("saved", OUT)
