#!/usr/bin/env python3
"""Build index.html and refs/*.html from <report_dir>/data/.

Usage:
    python build_report.py <report_dir>

Reads  data/report.json and data/papers/*.json
Writes index.html, refs/<ref-id>.html  (all self-contained, relative links only)
"""
import html
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
TPL_DIR = HERE.parent / "templates"

SECTION_LABEL = {"abstract": "摘要", "body": "正文", "methods": "方法", "discussion": "讨论"}
LANG_NAME = {"en": "English", "zh": "中文", "ja": "日本語", "de": "Deutsch", "fr": "Français", "es": "Español", "ko": "한국어"}


def esc(s):
    return html.escape("" if s is None else str(s), quote=True)


def load_json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def load_tpl(name):
    return (TPL_DIR / name).read_text(encoding="utf-8")


def render(tpl, mapping):
    for k, v in mapping.items():
        tpl = tpl.replace("{{" + k + "}}", v)
    return tpl


# ----------------------------------------------------------------------------
# inline markers  [E1] -> link to evidence,  [ref-01] -> link to ref page
# ----------------------------------------------------------------------------
def inline(text, ref_num, from_ref_page=False):
    s = esc(text)
    prefix = "../" if from_ref_page else ""

    def ev(m):
        return f'<a href="{prefix}index.html#{m.group(1)}">[{m.group(1)}]</a>' if from_ref_page else f'<a href="#{m.group(1)}">[{m.group(1)}]</a>'

    def rf(m):
        rid = m.group(1)
        n = ref_num.get(rid)
        if n is None:
            return m.group(0)
        return f'<a href="{prefix}refs/{rid}.html">[{n}]</a>'

    s = re.sub(r"\[(E\d+)\]", ev, s)
    s = re.sub(r"\[(ref-[0-9A-Za-z_-]+)\]", rf, s)
    return s


def paragraphs(text, ref_num):
    parts = [p.strip() for p in re.split(r"\n\s*\n", text or "") if p.strip()]
    return "".join(f"<p>{inline(p, ref_num)}</p>" for p in parts)


# ----------------------------------------------------------------------------
# reference page
# ----------------------------------------------------------------------------
def blocks_html(blocks, key, id_prefix):
    out = []
    cur_sec = None
    for i, b in enumerate(blocks, 1):
        sec = b.get("section", "body")
        if sec != cur_sec:
            out.append(f'<div class="sec-tag">{esc(SECTION_LABEL.get(sec, sec))}</div>')
            cur_sec = sec
        n = re.sub(r"^\D+", "", b.get("id", f"p-{i}")) or str(i)
        typ = b.get("type", "p")
        cls = "blk " + ("h" if typ == "h" else "pre" if typ == "pre" else "p")
        txt = esc(b.get(key, ""))
        if typ != "pre":
            txt = txt.replace("\n", "<br>")
        out.append(f'<div class="{cls}" id="{id_prefix}-{n}" data-n="{n}"><span class="n">{n}</span>{txt}</div>')
    return "\n".join(out)


def build_ref(paper, ref_num, out_dir):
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
        "ORIG_BLOCKS": blocks_html(paper.get("blocks", []), "original", "p"),
        "TRANS_BLOCKS": blocks_html(paper.get("blocks", []), "translation", "t") if has_trans else "",
        "FIG_BUTTONS": buttons,
        "FIG_INITIAL": "" if figs else '<div class="empty">该文献无可用图片</div>',
        "CAPTION_INITIAL": "" if figs else '<p style="color:#6a737d">无图注</p>',
        "FIGURES_JSON": fig_json,
    }
    (out_dir / "refs").mkdir(parents=True, exist_ok=True)
    (out_dir / "refs" / f"{paper['id']}.html").write_text(render(tpl, mapping), encoding="utf-8")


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


def build_index(report, papers, ref_num, out_dir):
    tpl = load_tpl("index.html.tpl")
    mode = report.get("mode", "question")
    pmap = {p["id"]: p for p in papers}

    # conclusion / catalog
    if mode == "review":
        heading = "文献分类目录"
        parts = []
        summ = (report.get("conclusion") or {}).get("summary")
        if summ:
            parts.append(f'<div class="summary">{inline(summ, ref_num)}</div>')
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
                rows.append(
                    "<tr>"
                    f'<td class="num">[{ref_num[p["id"]]}]</td>'
                    f'<td class="au" title="{esc(p.get("authors", ""))}">{esc(short_authors(p.get("authors", "")))}</td>'
                    f'<td class="jn"><i>{esc(p.get("journal", ""))}</i> {esc(p.get("year", ""))}{badges(p)}</td>'
                    f'<td class="ti">{esc(p.get("title", ""))}<br><span class="note">{inline(it.get("note", ""), ref_num)}</span></td>'
                    f'<td class="links"><a class="btn ext" href="{esc(p.get("source_url", "#"))}" target="_blank" rel="noopener">原始来源 ↗</a>'
                    f'<a class="btn loc" style="margin-top:6px" href="refs/{p["id"]}.html">本地文献 →</a></td>'
                    "</tr>"
                )
            parts.append('<table class="catalog"><thead><tr><th>#</th><th>作者</th><th>期刊 · 年份</th><th>题目 / 说明</th><th>链接</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table>")
        conclusion_html = "\n".join(parts)
    else:
        heading = "研究问题的结论"
        c = report.get("conclusion") or {}
        parts = []
        if c.get("summary"):
            parts.append(f'<div class="summary">{inline(c["summary"], ref_num)}</div>')
        if c.get("points"):
            parts.append('<ol class="points">' + "".join(f"<li>{inline(pt, ref_num)}</li>" for pt in c["points"]) + "</ol>")
        conclusion_html = "\n".join(parts)

    # how
    h = report.get("how") or {}
    how_parts = []
    if h.get("summary"):
        how_parts.append(paragraphs(h["summary"], ref_num))
    if h.get("steps"):
        how_parts.append('<ol class="steps">' + "".join(f"<li>{inline(s, ref_num)}</li>" for s in h["steps"]) + "</ol>")
    how_html = "\n".join(how_parts)

    # evidence
    ev_parts = []
    for ev in report.get("evidence", []):
        p = pmap.get(ev.get("ref_id"))
        if not p:
            raise SystemExit(f"evidence {ev.get('id')} references unknown ref_id {ev.get('ref_id')}")
        anchor = ev.get("anchor", "")
        local = f"refs/{p['id']}.html" + (f"#{anchor}" if anchor else "")
        ext = ev.get("source_url") or p.get("source_url") or "#"
        body = [f'<p class="claim">{inline(ev.get("claim", ""), ref_num)}</p>']
        if ev.get("quote"):
            body.append(f'<blockquote class="quote">“{esc(ev["quote"])}”</blockquote>')
        body.append(f'<p class="cite">[{ref_num[p["id"]]}] {cite_str(p)}{badges(p)}</p>')
        if ev.get("note"):
            body.append(f'<p class="note">{inline(ev["note"], ref_num)}</p>')
        ev_parts.append(
            f'<article class="ev" id="{esc(ev.get("id", ""))}">'
            f'<div class="ev-num">{esc(ev.get("id", ""))}</div>'
            f'<div class="ev-body">{"".join(body)}</div>'
            f'<div class="ev-links"><a class="btn ext" href="{esc(ext)}" target="_blank" rel="noopener">原始来源 ↗</a>'
            f'<a class="btn loc" href="{esc(local)}">本地文献 →</a></div>'
            "</article>"
        )
    evidence_html = "\n".join(ev_parts) or '<p class="note">（无论据）</p>'

    # references
    ref_items = []
    for p in papers:
        links = [f'<a href="{esc(p.get("source_url", "#"))}" target="_blank" rel="noopener">原始来源 ↗</a>', f'<a href="refs/{p["id"]}.html">本地文献 →</a>']
        if p.get("doi"):
            links.append(f'DOI: {esc(p["doi"])}')
        if p.get("pmid"):
            links.append(f'PMID: {esc(p["pmid"])}')
        if p.get("pmcid"):
            links.append(f'{esc(p["pmcid"])}')
        other = f'<div class="note">非期刊来源理由：{esc(p.get("other_reason", ""))}</div>' if p.get("source_type") == "other" else ""
        ref_items.append(
            f'<li id="{p["id"]}"><span class="num">[{ref_num[p["id"]]}]</span><div>{esc(p.get("authors", ""))}. <b>{esc(p.get("title", ""))}</b>. '
            f'<i>{esc(p.get("journal", ""))}</i>. {esc(p.get("year", ""))}{"; " + esc(p["volume_pages"]) if p.get("volume_pages") else ""}.{badges(p)}'
            f'<div class="rlinks">{" ".join(links)}</div>{other}</div></li>'
        )
    refs_html = '<ol class="refs">' + "".join(ref_items) + "</ol>"

    notes = report.get("notes") or []
    notes_html = ('<section id="notes"><h2>说明与局限</h2><ul class="notes">' + "".join(f"<li>{inline(n, ref_num)}</li>" for n in notes) + "</ul></section>") if notes else ""
    notes_toc = '<a href="#notes">说明与局限</a>' if notes else ""

    n_journal = sum(1 for p in papers if p.get("source_type", "journal") != "other")
    mapping = {
        "TITLE": esc(report.get("title") or report.get("question", "研究报告")),
        "MODE_LABEL": "文献调研" if mode == "review" else "问题研究",
        "DATE": esc(report.get("date", "")),
        "N_EVIDENCE": str(len(report.get("evidence", []))),
        "N_REFS": str(len(papers)),
        "N_JOURNAL": str(n_journal),
        "QUESTION": esc(report.get("question", "")),
        "PURPOSE": esc(report.get("purpose", "")),
        "REQUIREMENTS": esc(report.get("requirements", "")),
        "CONCLUSION_HEADING": heading,
        "CONCLUSION_HTML": conclusion_html,
        "HOW_HTML": how_html,
        "EVIDENCE_HTML": evidence_html,
        "REFS_HTML": refs_html,
        "NOTES_HTML": notes_html,
        "NOTES_TOC": notes_toc,
    }
    (out_dir / "index.html").write_text(render(tpl, mapping), encoding="utf-8")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    out_dir = Path(sys.argv[1]).resolve()
    data = out_dir / "data"
    report = load_json(data / "report.json")
    paper_files = sorted((data / "papers").glob("*.json"))
    papers = [load_json(f) for f in paper_files]
    for f, p in zip(paper_files, papers):
        if p.get("id") != f.stem:
            print(f"WARN: {f.name} has id {p.get('id')!r}; using filename as id")
            p["id"] = f.stem
    ref_num = {p["id"]: i for i, p in enumerate(papers, 1)}
    for p in papers:
        build_ref(p, ref_num, out_dir)
    build_index(report, papers, ref_num, out_dir)
    print(f"OK: built index.html and {len(papers)} ref page(s) in {out_dir}")


if __name__ == "__main__":
    main()
