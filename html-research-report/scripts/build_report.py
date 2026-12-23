#!/usr/bin/env python3
"""Build index.html and refs/*.html from <report_dir>/data/.

Usage:
    python build_report.py <report_dir>

Reads  data/papers/*.json
If data/report.json exists, also writes index.html.
Writes refs/<paper-id>.html  (all self-contained, relative links only)

Translation-only folders omit report.json. Paper id/filename is the article title
(with Windows-illegal characters stripped), not ref-XX.
"""
import html
import report_reader as reader
BUILTIN_READER = True
import copy
import json
import re
import shutil
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
TPL_DIR = HERE.parent / "templates"
KATEX_SRC = HERE.parent / "vendor" / "katex"

from fetch_europepmc import unwrap_publisher_tex, wrap_display_envs

SECTION_LABEL = {"abstract": "摘要", "body": "正文", "methods": "方法", "discussion": "讨论"}
LANG_NAME = {"en": "English", "zh": "中文", "ja": "日本語", "de": "Deutsch", "fr": "Français", "es": "Español", "ko": "한국어"}
CITE_RE = re.compile(r'<cite-ref href="([^"]+)">(.*?)</cite-ref>', re.S)


def esc(s):
    return html.escape("" if s is None else str(s), quote=True)


def load_json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def load_tpl(name):
    return (TPL_DIR / name).read_text(encoding="utf-8")


def katex_hrefs(from_ref_page=False):
    prefix = "../" if from_ref_page else ""
    return {
        "KATEX_HREF_CSS": prefix + "vendor/katex/katex.min.css",
        "KATEX_HREF_JS": prefix + "vendor/katex/katex.min.js",
        "KATEX_HREF_AUTO": prefix + "vendor/katex/contrib/auto-render.min.js",
    }


def copy_katex(out_dir):
    if not KATEX_SRC.is_dir():
        sys.exit(f"缺少 KaTeX 资源: {KATEX_SRC}")
    dest = out_dir / "vendor" / "katex"
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(KATEX_SRC, dest)


def as_display_math(text):
    """Turn markdown-table equation dumps into $$...$$ so KaTeX can render them."""
    if not text:
        return text
    if r"\documentclass" in text or r"\begin{" in text:
        text = wrap_display_envs(unwrap_publisher_tex(text))
    if "$" not in text:
        return text
    stripped = text.strip()
    if stripped.startswith("$$"):
        return text
    looks_table = stripped.startswith("|") or "| --- |" in text or "|---|" in text.replace(" ", "")
    if not looks_table:
        return text
    chunks = re.findall(r"\$([^$]+)\$", text)
    if not chunks:
        return text
    body = " ".join(c.strip() for c in chunks)
    compact = re.sub(r"[\s|$]|---+", "", text)
    latex_compact = re.sub(r"\s+", "", body)
    if len(latex_compact) < 0.45 * max(len(compact), 1):
        return text
    tagm = re.search(r"\((\d+[A-Za-z]?)\)", text)
    tag = r"\tag{" + tagm.group(1) + "}" if tagm else ""
    return f"$${body}{tag}$$"


def render(tpl, mapping):
    for k, v in mapping.items():
        tpl = tpl.replace("{{" + k + "}}", v)
    return tpl


# ----------------------------------------------------------------------------
# inline markers  [ref-01] -> link to ref page
# ----------------------------------------------------------------------------
def inline(text, ref_num, from_ref_page=False):
    s = esc(text)
    prefix = "../" if from_ref_page else ""

    def rf(m):
        rid = m.group(1)
        n = ref_num.get(rid)
        if n is None:
            return m.group(0)
        return f'<a href="{prefix}refs/{rid}.html">[{n}]</a>'

    s = re.sub(r"\[(ref-[0-9A-Za-z_-]+)\]", rf, s)
    return s


def paragraphs(text, ref_num):
    parts = [p.strip() for p in re.split(r"\n\s*\n", text or "") if p.strip()]
    return "".join(f"<p>{inline(p, ref_num)}</p>" for p in parts)


def citation_base_url(paper):
    """Original article URL used to resolve in-paper bibliography fragments."""
    paper = paper or {}
    pmcid = (paper.get("pmcid") or "").strip()
    if pmcid:
        if not pmcid.upper().startswith("PMC"):
            pmcid = "PMC" + pmcid
        return f"https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}/"
    url = (paper.get("source_url") or "").strip()
    return (url.rstrip("/") + "/") if url else ""


def resolve_cite_href(href, paper=None):
    """Keep the original fragment/path, but make local #CR1 links open the source article."""
    href = (href or "").strip()
    if re.match(r"^https?://", href, re.I):
        return href
    if href.startswith("#"):
        base = citation_base_url(paper)
        return f"{base.rstrip('/')}/{href}" if base else href
    return href or "#"


def block_text(value, paper=None):
    """Escape block text while rendering only trusted cite-ref markers as links."""
    value = "" if value is None else str(value)
    out, pos = [], 0
    for match in CITE_RE.finditer(value):
        out.append(esc(value[pos:match.start()]))
        href = resolve_cite_href(html.unescape(match.group(1)), paper)
        label = html.unescape(match.group(2))
        out.append(
            f'<sup class="cite-ref"><a href="{esc(href)}" target="_blank" rel="noopener">{esc(label)}</a></sup>'
        )
        pos = match.end()
    out.append(esc(value[pos:]))
    return "".join(out)


# ----------------------------------------------------------------------------
# reference page
# ----------------------------------------------------------------------------
def blocks_html(blocks, key, id_prefix, paper=None):
    out = []
    cur_sec = None
    for i, b in enumerate(blocks, 1):
        sec = b.get("section", "body")
        if sec != cur_sec:
            out.append(f'<div class="sec-tag">{esc(SECTION_LABEL.get(sec, sec))}</div>')
            cur_sec = sec
        n = re.sub(r"^\D+", "", b.get("id", f"p-{i}")) or str(i)
        typ = b.get("type", "p")
        raw = as_display_math(b.get(key, ""))
        if raw != (b.get(key) or "") and typ == "pre":
            typ = "p"
        cls = "blk " + ("h" if typ == "h" else "pre" if typ == "pre" else "p")
        txt = block_text(raw, paper)
        if typ != "pre":
            txt = txt.replace("\n", "<br>")
        out.append(f'<div class="{cls}" id="{id_prefix}-{n}" data-n="{n}"><span class="n">{n}</span>{txt}</div>')
    return "\n".join(out)


def build_ref(paper, ref_num, out_dir, notebook=None):
    tpl = load_tpl("ref.html.tpl")
    lang = (paper.get("lang") or "en").lower()
    has_trans = lang != "zh"
    figs = paper.get("figures", []) or []
    fig_json = json.dumps(
        [{"label": f.get("label", ""), "image": "../" + f.get("image", "") if f.get("image") and not re.match(r"^https?://", f["image"]) else f.get("image", ""), "caption": f.get("caption", "")} for f in figs],
        ensure_ascii=False,
    )
    buttons = "".join(f'<button type="button" data-i="{i}"{" class=on" if i == 0 else ""}>{esc(f.get("label") or f"Fig {i+1}")}</button>' for i, f in enumerate(figs))
    flags = []
    if paper.get("fulltext") is False:
        flags.append('<span class="flag">仅摘要</span>')
    if paper.get("source_type") == "other":
        flags.append('<span class="flag">非期刊来源</span>')
    mapping = {
        "PAGE_LANG": "zh-CN",
        "TITLE": esc(paper.get("title", paper["id"])),
        "TITLE_ATTR": esc(paper.get("title", "")),
        "AUTHORS": esc(paper.get("authors", "")),
        "JOURNAL": esc(paper.get("journal", "")),
        "YEAR": esc(paper.get("year", "")),
        "VOLPAGES": esc(paper.get("volume_pages", "")),
        "FLAGS": "".join(flags),
        "SOURCE_URL": esc(paper.get("source_url", "#")),
        "BODY_CLASS": "has-trans" if has_trans else "no-trans",
        "LANG_NAME": esc(LANG_NAME.get(lang, lang)),
        "ORIG_BLOCKS": blocks_html(paper.get("blocks", []), "original", "p", paper),
        "TRANS_BLOCKS": blocks_html(paper.get("blocks", []), "translation", "t", paper) if has_trans else "",
        "FIG_BUTTONS": buttons,
        "FIG_INITIAL": "" if figs else '<div class="empty">该文献无可用图片</div>',
        "CAPTION_INITIAL": "" if figs else '<p style="color:#6a737d">无图注</p>',
        "FIGURES_JSON": fig_json,
    }
    if BUILTIN_READER:
        tpl=tpl.replace('{{AUTHORS}} · <i>{{JOURNAL}}</i> · {{YEAR}} {{VOLPAGES}}{{FLAGS}}',
                        '<i>{{JOURNAL}}</i> · {{YEAR}} {{METRIC}} {{VOLPAGES}}{{FLAGS}} · {{AUTHORS}}')
        mapping['METRIC']=reader.metric(paper)
        if paper.get('coverage'):
            mapping['FLAGS']='<span class="flag" title="'+esc(paper.get('translation_note',''))+'">'+esc(paper['coverage'])+'</span>'
        if not notebook:
            tpl=tpl.replace('<a class="back" href="../index.html">← 返回主报告</a>', '')
    mapping.update(katex_hrefs(from_ref_page=True))
    (out_dir / "refs").mkdir(parents=True, exist_ok=True)
    text = render(tpl, mapping)
    if notebook:
        text = notebook.page(text,paper["id"])
    (out_dir / "refs" / f"{paper['id']}.html").write_text(text, encoding="utf-8")


# ----------------------------------------------------------------------------
# main report
# ----------------------------------------------------------------------------
def short_authors(s, n=3):
    parts = [a.strip() for a in re.split(r",\s*", s.rstrip(". ")) if a.strip()]
    return s if len(parts) <= n else ", ".join(parts[:n]) + ", et al."


def cite_str(p):
    bits = [esc(short_authors(p.get("authors", ""))), f"<i>{esc(p.get('journal', ''))}</i>", esc(p.get("year", ""))]
    if p.get("volume_pages"):
        bits.append(esc(p["volume_pages"]))
    return ". ".join(b for b in bits if b and b != "<i></i>")


def badges(p):
    b = ""
    if p.get("source_type") == "other":
        b += '<span class="badge other">非期刊来源</span>'
    if p.get("fulltext") is False:
        b += '<span class="badge abs">仅摘要</span>'
    return b


class AbbreviationExpander:
    """Expand each declared abbreviation once, in page reading order."""

    def __init__(self, definitions):
        self.definitions = definitions or {}
        self.seen = set()

    def text(self, value):
        if not isinstance(value, str):
            return value
        for abbr, full_name in self.definitions.items():
            if abbr in self.seen:
                continue
            pattern = re.compile(rf"(?<![A-Za-z0-9]){re.escape(abbr)}(?![A-Za-z0-9])")
            match = pattern.search(value)
            if not match:
                continue
            # Respect manually expanded text when the declared full name already
            # immediately precedes the first abbreviation.
            before = value[max(0, match.start() - len(full_name) - 8):match.start()]
            if full_name not in before:
                value = value[:match.start()] + f"{full_name}（{abbr}）" + value[match.end():]
            self.seen.add(abbr)
        return value


def expand_report_abbreviations(report):
    """Return a copy with first uses expanded in visible page order."""
    report = copy.deepcopy(report)
    expander = AbbreviationExpander(report.get("abbreviations"))

    def field(obj, key):
        if isinstance(obj, dict) and key in obj:
            obj[key] = expander.text(obj[key])

    def string_list(obj, key):
        if isinstance(obj, dict) and isinstance(obj.get(key), list):
            obj[key] = [expander.text(x) for x in obj[key]]

    # Header appears first.
    for key in ("title", "question", "purpose", "requirements"):
        field(report, key)
    # Then catalog (review mode), conclusion, and notes.
    conclusion = report.get("conclusion") or {}
    if report.get("mode", "question") == "review":
        explanation = report.get("catalog_explanation") or {}
        field(explanation, "method")
        field(explanation, "rationale")
    for category in report.get("catalog") or []:
        field(category, "category")
        field(category, "description")
        for item in category.get("items") or []:
            field(item, "note")
    for item in conclusion.get("items") or []:
        field(item, "text")
        string_list(item, "reasoning")
    string_list(conclusion, "methods")
    string_list(report, "notes")
    return report


def build_index(report, papers, ref_num, out_dir, notebook=None):
    report = expand_report_abbreviations(report)
    tpl = load_tpl("index.html.tpl")
    mode = report.get("mode", "question")
    pmap = {p["id"]: p for p in papers}

    # literature catalog (review mode only)
    if mode == "review":
        parts = []
        explanation = report.get("catalog_explanation") or {}
        parts.append('<div class="summary"><h3 style="margin-top:0">分类说明</h3>')
        parts.append(f'<p><b>如何分类：</b>{inline(explanation.get("method", ""), ref_num)}</p>')
        parts.append(f'<p><b>为什么这样分类：</b>{inline(explanation.get("rationale", ""), ref_num)}</p></div>')
        for cat in report.get("catalog", []):
            parts.append(f'<h3 class="cat">{esc(cat.get("category", ""))}</h3>')
            if cat.get("description"):
                parts.append(f'<p class="cat-desc">{inline(cat["description"], ref_num)}</p>')
            rows = []
            for it in cat.get("items", []):
                p = pmap.get(it.get("ref_id"))
                if not p:
                    rows.append(f'<tr><td colspan="5">未知文献 {esc(it.get("ref_id"))}</td></tr>')
                    continue
                identifiers = []
                if p.get("doi"):
                    identifiers.append(f'DOI: {esc(p["doi"])}')
                if p.get("pmid"):
                    identifiers.append(f'PMID: {esc(p["pmid"])}')
                if p.get("pmcid"):
                    identifiers.append(esc(p["pmcid"]))
                bibliographic = " ".join(
                    x for x in (
                        f'<i>{esc(p.get("journal", ""))}</i>',
                        esc(p.get("year", "")),
                        esc(p.get("volume_pages", "")),
                    ) if x and x != "<i></i>"
                )
                identifiers_html = f'<br><span class="note">{" · ".join(identifiers)}</span>' if identifiers else ""
                rows.append(
                    "<tr>"
                    f'<td class="num">[{ref_num[p["id"]]}]</td>'
                    f'<td class="au">{esc(p.get("authors", ""))}</td>'
                    f'<td class="jn">{bibliographic}{reader.metric(p)+reader.coverage(p) if notebook else badges(p)}</td>'
                    f'<td class="ti"><b>{esc(p.get("title", ""))}</b>'
                    f'{identifiers_html}'
                    f'<br><span class="note">{reader.study_label(p) if notebook else ""}{inline(it.get("note", ""), ref_num)}</span>'
                    f'{reader.data_html(p.get("imaging_data")) if notebook else ""}</td>' 
                    f'<td class="links"><a class="btn ext" href="{esc(p.get("source_url", "#"))}" target="_blank" rel="noopener">原始来源 ↗</a>'
                    f'<a class="btn loc" style="margin-top:6px" href="refs/{p["id"]}.html">本地文献 →</a></td>'
                    "</tr>"
                )
            parts.append('<table class="catalog"><thead><tr><th>#</th><th>完整作者</th><th>期刊 · 年份 · 卷页</th><th>题目 · 标识符 · 说明</th><th>链接</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table>")
        catalog_section = '<section id="catalog"><h2>文献分类目录</h2>' + "\n".join(parts) + "</section>"
        catalog_toc = '<a href="#catalog">文献分类目录</a>'
    else:
        catalog_section = ""
        catalog_toc = ""

    # conclusion: each item carries its own reasoning
    conclusion = report.get("conclusion") or {}
    conclusion_items = []
    for i, item in enumerate(conclusion.get("items") or [], 1):
        reasoning = item.get("reasoning") or []
        reasoning_html = (
            '<div class="conclusion-reasoning"><b>得出本条结论的逻辑推理：</b><ol>'
            + "".join(f"<li>{inline(step, ref_num)}</li>" for step in reasoning)
            + "</ol></div>"
        )
        source_rows = []
        for source in item.get("sources") or []:
            p = pmap.get(source.get("ref_id"))
            if not p:
                raise SystemExit(
                    f"conclusion item {i} references unknown ref_id {source.get('ref_id')}"
                )
            anchor = source.get("anchor", "")
            local = f"refs/{p['id']}.html" + (f"#{anchor}" if anchor else "")
            external = source.get("source_url") or p.get("source_url") or "#"
            source_rows.append(
                '<div class="conclusion-source">'
                f'<div class="source-title">《{esc(p.get("title", ""))}》 · '
                f'<i>{esc(p.get("journal", ""))}</i>{reader.metric(p) if notebook else ""}'
                f'{reader.study_label(p)+reader.data_html(p.get("imaging_data"),True) if notebook else ""}</div>' 
                '<div class="source-links">'
                f'<a class="btn ext" href="{esc(external)}" target="_blank" rel="noopener">原始来源 ↗</a>'
                f'<a class="btn loc" href="{esc(local)}">本地文献 →</a>'
                "</div></div>"
            )
        conclusion_items.append(
            f'<article class="conclusion-item" id="C{i}">'
            f'<p class="conclusion-text"><b>{i}.</b> {inline(item.get("text", ""), ref_num)}</p>'
            f"{reasoning_html}"
            f'{"".join(source_rows)}</article>'
        )
    final_conclusion_html = '<div class="conclusion-list">' + "".join(conclusion_items) + "</div>"
    methods_html = '<ol class="steps">' + "".join(
        f"<li>{inline(item, ref_num)}</li>" for item in conclusion.get("methods") or []
    ) + "</ol>"

    notes = report.get("notes") or []
    notes_html = ('<section id="notes"><h2>说明与局限</h2><ul class="notes">' + "".join(f"<li>{inline(n, ref_num)}</li>" for n in notes) + "</ul></section>") if notes else ""
    notes_toc = '<a href="#notes">说明与局限</a>' if notes else ""

    n_journal = sum(1 for p in papers if p.get("source_type", "journal") != "other")
    mapping = {
        "TITLE": esc(report.get("title") or report.get("question", "研究报告")),
        "MODE_LABEL": "文献调研" if mode == "review" else "问题研究",
        "DATE": esc(report.get("date", "")),
        "N_CONCLUSIONS": str(len(conclusion.get("items") or [])),
        "N_REFS": str(len(papers)),
        "N_JOURNAL": str(n_journal),
        "QUESTION": esc(report.get("question", "")),
        "PURPOSE": esc(report.get("purpose", "")),
        "REQUIREMENTS": esc(report.get("requirements", "")),
        "CATALOG_TOC": catalog_toc,
        "CATALOG_SECTION": catalog_section,
        "FINAL_CONCLUSION_HTML": final_conclusion_html,
        "METHODS_HTML": methods_html,
        "NOTES_HTML": notes_html,
        "NOTES_TOC": notes_toc,
    }
    mapping.update(katex_hrefs(from_ref_page=False))
    text=render(tpl,mapping)
    if notebook:
        notebook.write(text)
    else:
        (out_dir / "index.html").write_text(text, encoding="utf-8")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    out_dir = Path(sys.argv[1]).resolve()
    copy_katex(out_dir)
    data = out_dir / "data"
    paper_files = sorted((data / "papers").glob("*.json"))
    papers = [load_json(f) for f in paper_files]
    for f, p in zip(paper_files, papers):
        if p.get("id") != f.stem:
            print(f"WARN: {f.name} has id {p.get('id')!r}; using filename as id")
            p["id"] = f.stem
    ref_num = {p["id"]: i for i, p in enumerate(papers, 1)}
    report_path = data / "report.json"
    report = load_json(report_path) if report_path.exists() else None
    notebook = None
    if BUILTIN_READER and report is not None:
        try:
            reader.arrange(report,papers)
            for p in papers:
                reader.metric(p)
                reader.study_label(p)
            notebook=reader.Reader(out_dir,papers)
        except (ValueError,KeyError,TypeError) as exc:
            raise SystemExit(f'停止构建，保留原报告。{exc}') from exc
    for p in papers:
        build_ref(p, ref_num, out_dir, notebook)
    if report is not None:
        build_index(report, papers, ref_num, out_dir, notebook)
        print(f"OK: built index.html and {len(papers)} ref page(s) in {out_dir}")
    else:
        print(f"OK: built {len(papers)} translation page(s) in {out_dir} (no report.json)")


if __name__ == "__main__":
    main()
