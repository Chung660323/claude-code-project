#!/usr/bin/env python3
"""Word 版：先排一次，用 LibreOffice 算出每章、每節、每張圖在第幾頁，再把頁碼填進目次。"""
import json, os, pathlib, re, shutil, subprocess, sys

D = os.path.dirname(os.path.abspath(__file__))
FINAL = sys.argv[1] if len(sys.argv) > 1 else os.path.normpath(os.path.join(D, "..", "兵推系統操作手冊（出版版）", "兵推系統操作手冊.docx"))
PROF = "-env:UserInstallation=" + pathlib.Path(D, ".lo_profile").as_uri()

def norm(s):
    return re.sub(r"\s+", "", s)

def to_pdf(docx):
    outdir = os.path.join(D, "lo_pdf")
    os.makedirs(outdir, exist_ok=True)
    subprocess.run(["soffice", PROF, "--headless", "--convert-to", "pdf", "--outdir", outdir, docx],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=240)
    return os.path.join(outdir, os.path.splitext(os.path.basename(docx))[0] + ".pdf")

def locate(pdf):
    t = subprocess.run(["pdftotext", "-enc", "UTF-8", pdf, "-"], capture_output=True, text=True, check=True).stdout
    pages = [norm(x) for x in t.split("\f")]
    tg = json.load(open(os.path.join(D, "docx_targets.json"), encoding="utf-8"))
    ch1 = norm(tg["heads"][0][1])
    first = next(i for i, p in enumerate(pages) if ch1 in p and not p.startswith("目次") and i > 2)
    res = {}
    for prefix, items in (("h:", [t for _, t in tg["heads"]]), ("f:", tg["figs"])):
        i = first
        for text in items:
            n = norm(text)
            while n not in pages[i]:
                i += 1
            res[prefix + text] = i - first + 1
    return first, res, len([p for p in pages if p])

def run(*a):
    subprocess.run(a, check=True, cwd=D)

run("node", "render_flow.js")  # Word 版用的流程圖圖檔
tmp = os.path.join(D, "docx_pass1.docx")
run("python3", "make_docx.py", tmp)
first1, pages1, n1 = locate(to_pdf(tmp))
json.dump(pages1, open(os.path.join(D, "docx_pages.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
tmp2 = os.path.join(D, "docx_pass2.docx")
run("python3", "make_docx.py", tmp2, "docx_pages.json")
first2, pages2, n2 = locate(to_pdf(tmp2))
assert (first1, pages1) == (first2, pages2), "第二次排版頁碼位移"
shutil.copy(tmp2, FINAL)
print(json.dumps({"front": first2, "pages": n2, "out": FINAL}, ensure_ascii=False))
