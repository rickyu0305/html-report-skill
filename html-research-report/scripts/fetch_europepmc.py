#!/usr/bin/env python3
"""Fetch an open-access article from Europe PMC (JATS XML) and write paper JSON + figures.

Usage:
    python fetch_europepmc.py PMC1234567 --id ref-01 --out <report_dir>
    python fetch_europepmc.py --doi 10.1000/xyz --id ref-02 --out <report_dir>
    python fetch_europepmc.py --pmid 12345678  --id ref-03 --out <report_dir>
Options:
    --no-images     do not download figures (keep remote URLs)
    --force         overwrite existing data/papers/<id>.json

Writes <report_dir>/data/papers/<id>.json (translation fields left empty for the agent to fill)
and    <report_dir>/images/<id>-fig-N.<ext>
Keeps only abstract / body / methods / discussion sections; prints dropped section titles.
Standard library only.
"""
import argparse
import html
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

UA = "Mozilla/5.0 (compatible; html-research-report-skill/1.0; mailto:research-report@example.org)"
REST = "https://www.ebi.ac.uk/europepmc/webservices/rest"
XLINK = "{http://www.w3.org/1999/xlink}href"
XMLLANG = "{http://www.w3.org/XML/1998/namespace}lang"

METHODS_KW = ["method", "material", "experimental", "procedure", "study design", "participants", "statistical analysis", "patients and", "subjects and", "study population", "data collection", "方法", "材料"]
DISCUSSION_KW = ["discussion", "conclusion", "limitation", "perspective", "implication", "summary and outlook", "讨论", "结论"]
SUB_DROP_KW = ["acknowledg", "reference", "funding", "conflict", "competing", "author contribution", "authors' contribution", "supplementary", "supporting information", "data availability", "availability of data", "abbreviation", "致谢", "参考文献", "利益冲突"]
DROP_KW = SUB_DROP_KW + ["ethic", "consent", "declaration", "disclosure", "footnote", "additional information", "notes", "glossary", "key points", "highlights"]

SKIP_TAGS = {"fig", "table-wrap", "supplementary-material", "fig-group", "table-wrap-group"}
FORMULA_TAGS = {"inline-formula", "disp-formula", "tex-math"}
MATH_TAGS = {"math"}


def _local_tag(el):
    if not isinstance(el.tag, str):
        return ""
    return el.tag.split("}")[-1]


DOC_RE = re.compile(
    r"\$?\\documentclass.*?\\end\{document\}(?:\\tag\{[^}]+\})?\$?",
    re.S,
)


def _strip_tex_wrappers(tex):
    tex = (tex or "").strip()
    tex = re.sub(r"\s+", " ", tex)
    for a, b in (("$$", "$$"), ("\\[", "\\]"), ("\\(", "\\)")):
        if tex.startswith(a) and tex.endswith(b) and len(tex) >= len(a) + len(b):
            tex = tex[len(a) : -len(b)].strip()
            break
    else:
        if tex.startswith("$") and tex.endswith("$") and len(tex) >= 2:
            tex = tex[1:-1].strip()
    return tex


def _inner_from_documentclass(chunk):
    tag = ""
    tm = re.search(r"\\tag\{([^}]+)\}", chunk)
    if tm:
        tag = r"\tag{" + tm.group(1) + "}"
    inn = re.search(r"\\begin\{document\}(.+)\\end\{document\}", chunk, re.S)
    body = inn.group(1) if inn else chunk
    body = re.sub(r"\\documentclass(?:\[[^\]]*\])?\{[^}]*\}", "", body)
    body = re.sub(r"\\usepackage(?:\[[^\]]*\])?\{[^}]*\}", "", body)
    body = re.sub(r"\\setlength\{[^}]*\}\{[^}]*\}", "", body)
    body = _strip_tex_wrappers(body).replace("\\textrm", "\\mathrm")
    body = re.sub(r"\s+", " ", body).strip()
    if tag and r"\tag" not in body:
        body = body + tag
    display = any(x in body for x in (r"\begin{aligned}", r"\begin{equation}", r"\frac", r"\sum", r"\tag"))
    return f"$${body}$$" if display else f"${body}$"


def unwrap_publisher_tex(text):
    """Turn Springer/Nature mini-documents in running text into KaTeX $...$ / $$...$$."""
    if not text or r"\documentclass" not in text:
        return text
    s = DOC_RE.sub(lambda m: _inner_from_documentclass(m.group(0)), text)
    return wrap_display_envs(s)


def wrap_display_envs(text):
    """Ensure aligned/equation environments are wrapped in $$...$$ after wrapper collapse."""

    def wrap(m):
        body = m.group(0)
        body = body.strip()
        if body.startswith("$$") and body.endswith("$$"):
            return body
        body = re.sub(r"^\$+|\$+$", "", body).strip()
        return f"$${body}$$"

    return re.sub(
        r"(?:\$\$)?\\begin\{(?:aligned|align|equation\*?|gather\*?|multline\*?)\}"
        r"[\s\S]*?"
        r"\\end\{(?:aligned|align|equation\*?|gather\*?|multline\*?)\}"
        r"(?:\\tag\{[^}]+\})?"
        r"(?:\$\$)?",
        wrap,
        text.replace("$$$$", "$$\n$$"),
    )


def clean_tex(tex):
    """Strip publisher mini-document wrappers so KaTeX can render the inner formula."""
    tex = tex or ""
    if r"\documentclass" in tex:
        m = DOC_RE.search(tex)
        chunk = m.group(0) if m else tex
        inner = _inner_from_documentclass(chunk)
        tex = _strip_tex_wrappers(inner)
    tex = re.sub(r"\\documentclass(?:\[[^\]]*\])?\{[^}]*\}", "", tex)
    tex = re.sub(r"\\usepackage(?:\[[^\]]*\])?\{[^}]*\}", "", tex)
    tex = re.sub(r"\\setlength\{[^}]*\}\{[^}]*\}", "", tex)
    tex = _strip_tex_wrappers(tex)
    tex = tex.replace("\\textrm", "\\mathrm")
    return re.sub(r"\s+", " ", tex).strip()


def mml_to_latex(el):
    """Best-effort MathML → LaTeX for formulas that have no <tex-math>."""
    tag = _local_tag(el)
    kids = [c for c in list(el) if isinstance(c.tag, str)]
    text = "".join(el.itertext()) if not kids else ""

    def join_kids():
        return "".join(mml_to_latex(c) for c in kids)

    if tag == "semantics":
        tex_ann = ""
        other = []
        for c in kids:
            if _local_tag(c) == "annotation" and "tex" in (c.get("encoding") or "").lower():
                tex_ann = clean_tex("".join(c.itertext()))
            elif _local_tag(c) not in ("annotation", "annotation-xml"):
                other.append(c)
        if tex_ann:
            return tex_ann
        return "".join(mml_to_latex(c) for c in other)
    if tag in ("math", "mrow", "mstyle", "annotation-xml"):
        return join_kids()
    if tag == "annotation" and (el.get("encoding") or "").lower().find("tex") >= 0:
        return clean_tex("".join(el.itertext()))
    if tag in ("mi", "mn"):
        t = "".join(el.itertext()).strip() or (el.text or "").strip()
        if tag == "mi" and len(t) > 1 and t.isalpha():
            return r"\mathrm{" + t + "}"
        return t
    if tag == "mo":
        t = ("".join(el.itertext()) or "").strip()
        return {
            "−": "-",
            "–": "-",
            "×": r"\times",
            "·": r"\cdot",
            "∑": r"\sum",
            "∏": r"\prod",
            "∫": r"\int",
            "≤": r"\leq",
            "≥": r"\geq",
            "≠": r"\neq",
            "≈": r"\approx",
            "∞": r"\infty",
            "→": r"\to",
            "∈": r"\in",
            "±": r"\pm",
            "⟨": r"\langle",
            "⟩": r"\rangle",
            "⊤": r"^\top",
        }.get(t, t)
    if tag == "msup" and len(kids) >= 2:
        return "{" + mml_to_latex(kids[0]) + "}^{" + mml_to_latex(kids[1]) + "}"
    if tag == "msub" and len(kids) >= 2:
        return "{" + mml_to_latex(kids[0]) + "}_{" + mml_to_latex(kids[1]) + "}"
    if tag == "msubsup" and len(kids) >= 3:
        return "{" + mml_to_latex(kids[0]) + "}_{" + mml_to_latex(kids[1]) + "}^{" + mml_to_latex(kids[2]) + "}"
    if tag == "mfrac" and len(kids) >= 2:
        return r"\frac{" + mml_to_latex(kids[0]) + "}{" + mml_to_latex(kids[1]) + "}"
    if tag == "msqrt":
        return r"\sqrt{" + join_kids() + "}"
    if tag == "mroot" and len(kids) >= 2:
        return r"\sqrt[" + mml_to_latex(kids[1]) + "]{" + mml_to_latex(kids[0]) + "}"
    if tag == "munderover" and len(kids) >= 3:
        return "{" + mml_to_latex(kids[0]) + "}_{" + mml_to_latex(kids[1]) + "}^{" + mml_to_latex(kids[2]) + "}"
    if tag == "munder" and len(kids) >= 2:
        return "{" + mml_to_latex(kids[0]) + "}_{" + mml_to_latex(kids[1]) + "}"
    if tag == "mover" and len(kids) >= 2:
        return r"\overline{" + mml_to_latex(kids[0]) + "}"
    if tag == "mfenced":
        op = el.get("open") or "("
        cl = el.get("close") or ")"
        return op + join_kids() + cl
    if tag in ("mtable", "mtr", "mtd"):
        return join_kids()
    return join_kids() or (text.strip())


def latex_of_formula(el, display=False):
    """Prefer JATS <tex-math>; fall back to MathML alttext. Return $...$ / $$...$$ or ''."""
    tex = ""
    for child in el.iter():
        if _local_tag(child) == "tex-math":
            tex = clean_tex("".join(child.itertext()))
            if tex:
                break
    if not tex:
        for child in el.iter():
            if _local_tag(child) == "math":
                tex = clean_tex(child.get("alttext") or "")
                if tex:
                    break
                tex = mml_to_latex(child)
                if tex:
                    break
    if not tex:
        return ""
    label = ""
    lab = el.find("label") if hasattr(el, "find") else None
    if lab is not None:
        label = norm("".join(lab.itertext()))
    if display:
        tag = ""
        m = re.search(r"\(?([0-9]+[A-Za-z]?)\)?", label)
        if m:
            tag = r"\tag{" + m.group(1) + "}"
        return f"$${tex}{tag}$$"
    return f"${tex}$"


def fetch(url, binary=False, timeout=60, retries=3):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
                return data if binary else data.decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < retries - 1:
                time.sleep(2 * (attempt + 1))
                continue
            raise
        except urllib.error.URLError:
            if attempt < retries - 1:
                time.sleep(2 * (attempt + 1))
                continue
            raise


def norm(s):
    return re.sub(r"\s+", " ", s or "").strip()


def text_of(el, skip=SKIP_TAGS):
    """Text of element, preserving bibliographic xrefs and LaTeX formulas."""
    parts = []

    def walk(e):
        tag0 = _local_tag(e)
        if tag0 in ("inline-formula", "disp-formula"):
            latex = latex_of_formula(e, display=(tag0 == "disp-formula"))
            if latex:
                parts.append(latex)
            elif e.text:
                parts.append(e.text)
            if e.tail:
                parts.append(e.tail)
            return
        if tag0 == "tex-math":
            latex = latex_of_formula(e, display=False)
            if latex:
                parts.append(latex)
            if e.tail:
                parts.append(e.tail)
            return
        if tag0 in MATH_TAGS:
            alt = clean_tex(e.get("alttext") or "")
            tex = alt or mml_to_latex(e)
            if tex:
                parts.append(f"${tex}$")
            elif e.text:
                parts.append(e.text)
            if e.tail:
                parts.append(e.tail)
            return
        if e.text:
            parts.append(e.text)
        for c in e:
            tag = _local_tag(c)
            if tag == "xref" and (c.get("ref-type") or "").lower() == "bibr":
                label = norm("".join(c.itertext()))
                rid = (c.get("rid") or "").strip().split()
                href = c.get(XLINK) or (f"#{rid[0]}" if rid else "#")
                if label:
                    parts.append(
                        f'<cite-ref href="{html.escape(href, quote=True)}">'
                        f"{html.escape(label)}</cite-ref>"
                    )
                if c.tail:
                    parts.append(c.tail)
                continue
            if tag not in skip:
                walk(c)
                if tag not in FORMULA_TAGS and tag not in MATH_TAGS and c.tail:
                    parts.append(c.tail)
            elif c.tail:
                parts.append(c.tail)

    walk(el)
    return unwrap_publisher_tex(norm("".join(parts)))


def classify(title, inherited, top=True):
    """Top-level sections are classified by title; sub-sections inherit the parent
    (a 'Sensitivity analysis' under Results stays body) but can still be dropped."""
    t = (title or "").lower()
    if not top:
        return "drop" if any(k in t for k in SUB_DROP_KW) else (inherited or "body")
    if any(k in t for k in DROP_KW) and not any(k in t for k in METHODS_KW + DISCUSSION_KW):
        return "drop"
    if any(k in t for k in METHODS_KW):
        return "methods"
    if any(k in t for k in DISCUSSION_KW):
        return "discussion"
    return inherited or "body"


# ----------------------------------------------------------------------------
# metadata
# ----------------------------------------------------------------------------
def resolve(pmcid, doi, pmid):
    """Return (pmcid, meta dict) via Europe PMC search."""
    if pmcid:
        q = f"PMCID:{pmcid}"
    elif doi:
        q = f'DOI:"{doi}"'
    else:
        q = f"EXT_ID:{pmid} AND SRC:MED"
    url = REST + "/search?" + urllib.parse.urlencode({"query": q, "format": "json", "resultType": "core", "pageSize": 1})
    data = json.loads(fetch(url))
    res = data.get("resultList", {}).get("result", [])
    if not res:
        sys.exit(f"Europe PMC 未找到: {q}")
    r = res[0]
    ji = r.get("journalInfo", {}) or {}
    vol, issue, pages = ji.get("volume", ""), ji.get("issue", ""), r.get("pageInfo", "")
    volpages = vol + (f"({issue})" if issue else "") + (f":{pages}" if pages else "")
    meta = {
        "title": norm(r.get("title", "")).rstrip("."),
        "authors": r.get("authorString", ""),
        "journal": (ji.get("journal") or {}).get("title") or r.get("journalTitle", ""),
        "year": r.get("pubYear", ""),
        "volume_pages": volpages,
        "doi": r.get("doi", ""),
        "pmid": r.get("pmid", ""),
        "pmcid": r.get("pmcid", "") or pmcid or "",
        "lang": (r.get("language") or "eng")[:2].replace("en", "en"),
        "abstract": norm(re.sub(r"<[^>]+>", " ", r.get("abstractText", ""))),
        "is_oa": r.get("isOpenAccess") == "Y",
    }
    lang_map = {"en": "en", "eng": "en", "chi": "zh", "zho": "zh", "ger": "de", "fre": "fr", "spa": "es", "jpn": "ja", "kor": "ko"}
    meta["lang"] = lang_map.get((r.get("language") or "eng").lower(), (r.get("language") or "en")[:2])
    return meta["pmcid"], meta


# ----------------------------------------------------------------------------
# JATS parsing
# ----------------------------------------------------------------------------
class Parser:
    def __init__(self):
        self.blocks, self.figures, self.dropped = [], [], []
        self.n = 0

    def add(self, section, typ, text):
        text = text if typ == "pre" else norm(text)
        if not text:
            return
        self.n += 1
        self.blocks.append({"id": f"p-{self.n}", "section": section, "type": typ, "original": text, "translation": ""})

    def table_text(self, tw):
        rows = []
        for tr in tw.iter():
            if _local_tag(tr) == "tr":
                rows.append("\t".join(text_of(c) for c in tr if _local_tag(c) in ("td", "th")))
        label = text_of(tw.find("label")) if tw.find("label") is not None else ""
        cap = text_of(tw.find("caption")) if tw.find("caption") is not None else ""
        head = " ".join(x for x in (label, cap) if x)
        return (head + "\n" if head else "") + "\n".join(rows)

    def walk_sec(self, sec, section, top=True):
        title_el = sec.find("title")
        title = text_of(title_el) if title_el is not None else ""
        cls = classify(title, section, top)
        if cls == "drop":
            self.dropped.append(title or "(untitled)")
            return
        if title:
            self.add(cls, "h", title)
        for child in sec:
            tag = child.tag.split("}")[-1]
            if tag == "title":
                continue
            if tag == "sec":
                self.walk_sec(child, cls, top=False)
            elif tag == "p":
                self.add(cls, "p", text_of(child))
            elif tag == "list":
                for li in child.iter():
                    if li.tag.split("}")[-1] == "list-item":
                        self.add(cls, "p", "• " + text_of(li))
            elif tag == "table-wrap":
                self.add(cls, "pre", self.table_text(child))
            elif tag == "disp-formula":
                latex = latex_of_formula(child, display=True) or text_of(child)
                self.add(cls, "p", latex)
            elif tag == "disp-quote" or tag == "statement":
                self.add(cls, "p", text_of(child))
            elif tag == "boxed-text":
                self.walk_sec(child, cls, top=False)
            # fig handled globally

    def parse_abstract(self, front):
        am = front.find("article-meta")
        if am is None:
            return
        for ab in am.findall("abstract"):
            typ = (ab.get("abstract-type") or "").lower()
            if typ in ("graphical", "teaser", "precis", "toc", "video", "summary", "author-highlights", "highlights"):
                continue
            self.add("abstract", "h", text_of(ab.find("title")) if ab.find("title") is not None else "Abstract")
            secs = ab.findall("sec")
            if secs:
                for s in secs:
                    t = s.find("title")
                    if t is not None:
                        self.add("abstract", "h", text_of(t))
                    for p in s.findall("p"):
                        self.add("abstract", "p", text_of(p))
            else:
                for p in ab.findall("p"):
                    self.add("abstract", "p", text_of(p))
            break  # first real abstract only

    def parse_figures(self, root):
        for fig in root.iter("fig"):
            label = text_of(fig.find("label")) if fig.find("label") is not None else ""
            cap_el = fig.find("caption")
            caption = ""
            if cap_el is not None:
                paras = [text_of(x) for x in cap_el if x.tag.split("}")[-1] in ("title", "p")]
                caption = "\n".join(p for p in paras if p) or text_of(cap_el)
            g = fig.find("graphic")
            if g is None:
                g = fig.find(".//graphic")
            href = g.get(XLINK) if g is not None else ""
            if not href:
                continue
            self.figures.append({"id": fig.get("id") or f"fig-{len(self.figures)+1}", "label": label or f"Figure {len(self.figures)+1}", "href": href, "caption": caption})


def fetch_jats_xml(pmcid):
    """Europe PMC fullTextXML, then NCBI efetch. Return XML string or None."""
    xml = None
    try:
        xml = fetch(f"{REST}/{pmcid}/fullTextXML")
        if not xml.strip().startswith("<"):
            xml = None
    except Exception as e:  # noqa: BLE001
        print(f"  WARN Europe PMC 全文 XML 不可用: {e}")
        xml = None
    if xml is None:
        numeric = re.sub(r"^PMC", "", pmcid, flags=re.I)
        try:
            xml = fetch(
                f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id={numeric}&rettype=full&retmode=xml"
            )
            if not xml.strip().startswith("<"):
                xml = None
            else:
                print("  改用 NCBI efetch 全文 XML")
        except Exception as e:  # noqa: BLE001
            print(f"  WARN NCBI 全文 XML 不可用: {e}")
            xml = None
    return xml


def parse_jats_xml(xml):
    """Return (Parser, article element) from JATS XML, or (None, None)."""
    root = ET.fromstring(xml)
    for el in root.iter():
        if isinstance(el.tag, str) and "}" in el.tag and not el.tag.startswith("{http://www.w3.org/1998/Math"):
            el.tag = el.tag.split("}")[-1]
    art = root if root.tag == "article" else root.find(".//article")
    if art is None:
        return None, None
    p = Parser()
    front, body, back = art.find("front"), art.find("body"), art.find("back")
    if front is not None:
        p.parse_abstract(front)
    if body is not None:
        top_secs = body.findall("sec")
        if top_secs:
            for s in top_secs:
                p.walk_sec(s, "body")
        else:
            p.walk_sec(body, "body")
    if back is not None:
        for s in back.findall("sec"):
            t = s.find("title")
            if classify(text_of(t) if t is not None else "", None) in ("methods", "discussion"):
                p.walk_sec(s, "body")
    p.parse_figures(art)
    return p, art


def pmc_cdn_map(pmcid):
    """Map graphic basename -> CDN URL by reading the PMC article HTML (Europe PMC /bin/ is bot-blocked)."""
    try:
        h = fetch(f"https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}/", timeout=60)
    except Exception as e:  # noqa: BLE001
        print(f"  WARN 无法读取 PMC 页面获取图片地址: {e}")
        return {}
    m = {}
    for u in set(re.findall(r"https://cdn\.ncbi\.nlm\.nih\.gov/pmc/blobs/[^\"' >]+", h)):
        name = u.rsplit("/", 1)[-1]
        m[re.sub(r"\.(jpe?g|png|gif)$", "", name, flags=re.I).lower()] = u
    return m


def download_figures(pmcid, figures, ref_id, out_dir):
    img_dir = out_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    cdn = pmc_cdn_map(pmcid)
    for i, f in enumerate(figures, 1):
        href = f.pop("href")
        base = re.sub(r"\.(jpe?g|png|gif|tif{1,2})$", "", href, flags=re.I)
        tried = []
        cands = []
        if base.lower() in cdn:
            cands.append(cdn[base.lower()])
        cands += [f"https://europepmc.org/articles/{pmcid}/bin/{base}.jpg", f"https://europepmc.org/articles/{pmcid}/bin/{href}", f"https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}/bin/{base}.jpg"]
        for cand in cands:
            if cand in tried:
                continue
            tried.append(cand)
            try:
                data = fetch(cand, binary=True)
                if len(data) < 500:
                    continue
                ext = ".png" if data[:8] == b"\x89PNG\r\n\x1a\n" else ".gif" if data[:3] == b"GIF" else ".jpg"
                name = f"{ref_id}-fig-{i}{ext}"
                (img_dir / name).write_bytes(data)
                f["image"] = f"images/{name}"
                f["id"] = f"fig-{i}"
                print(f"  图 {i}: {f['label']} -> images/{name} ({len(data)//1024} KB)")
                break
            except Exception:  # noqa: BLE001
                continue
            finally:
                time.sleep(0.6)
        else:
            f["image"] = tried[0]
            f["id"] = f"fig-{i}"
            print(f"  WARN 图 {i} 下载失败，保留远程 URL {tried[0]}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pmcid", nargs="?", help="PMCID, e.g. PMC1234567")
    ap.add_argument("--doi")
    ap.add_argument("--pmid")
    ap.add_argument("--id", required=True, help="ref id, e.g. ref-01")
    ap.add_argument("--out", required=True, help="report directory")
    ap.add_argument("--no-images", action="store_true")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    if not (args.pmcid or args.doi or args.pmid):
        ap.error("需要 PMCID、--doi 或 --pmid 之一")

    out_dir = Path(args.out).resolve()
    dest = out_dir / "data" / "papers" / f"{args.id}.json"
    if dest.exists() and not args.force:
        sys.exit(f"{dest} 已存在，加 --force 覆盖")

    pmcid, meta = resolve(args.pmcid, args.doi, args.pmid)
    print(f"{meta['title']}\n  {meta['authors']}\n  {meta['journal']} {meta['year']} {meta['volume_pages']}  DOI {meta['doi']}  {pmcid or '(no PMCID)'}  OA={meta['is_oa']}")

    paper = {
        "id": args.id, "title": meta["title"], "authors": meta["authors"], "journal": meta["journal"], "year": meta["year"],
        "volume_pages": meta["volume_pages"], "doi": meta["doi"], "pmid": meta["pmid"], "pmcid": pmcid,
        "source_url": f"https://doi.org/{meta['doi']}" if meta["doi"] else (f"https://europepmc.org/article/PMC/{pmcid}" if pmcid else f"https://pubmed.ncbi.nlm.nih.gov/{meta['pmid']}/"),
        "lang": meta["lang"], "fulltext": False, "source_type": "journal", "other_reason": "", "blocks": [], "figures": [],
    }

    p = Parser()
    xml = fetch_jats_xml(pmcid) if pmcid else None
    if xml:
        parsed, art = parse_jats_xml(xml)
        if parsed is not None:
            p = parsed
            if art is not None and art.get(XMLLANG):
                paper["lang"] = art.get(XMLLANG)[:2].lower()
            paper["fulltext"] = any(b["section"] != "abstract" for b in p.blocks)
    if not p.blocks and meta["abstract"]:
        p.add("abstract", "h", "Abstract")
        p.add("abstract", "p", meta["abstract"])
    if paper["lang"] == "zh":
        for b in p.blocks:
            b.pop("translation", None)

    if p.figures:
        if args.no_images:
            for i, f in enumerate(p.figures, 1):
                href = f.pop("href")
                f["image"] = f"https://europepmc.org/articles/{pmcid}/bin/{href}.jpg"
                f["id"] = f"fig-{i}"
        else:
            download_figures(pmcid, p.figures, args.id, out_dir)
    paper["blocks"], paper["figures"] = p.blocks, p.figures

    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(paper, ensure_ascii=False, indent=2), encoding="utf-8")

    counts = {}
    for b in p.blocks:
        counts[b["section"]] = counts.get(b["section"], 0) + 1
    print(f"  blocks: {counts}  figures: {len(p.figures)}  fulltext={paper['fulltext']}  lang={paper['lang']}")
    if p.dropped:
        print(f"  dropped sections: {p.dropped}")
    if not paper["fulltext"]:
        print("  NOTE 仅获得摘要；请尝试出版社页面手工补全，或在报告中标注仅摘要。")
    print(f"  -> {dest}")


if __name__ == "__main__":
    main()
