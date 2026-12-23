#!/usr/bin/env python3
"""Validate a report folder before delivery.

Usage:
    python validate_report.py <report_dir>

Exit code 0 = OK (warnings allowed), 1 = errors found.

If data/report.json is absent, only bilingual reading pages are checked
(translation-only folders such as reports/translated_refs/).
"""
import json
import report_reader as reader
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SECTIONS = {"abstract", "body", "methods", "discussion"}
errors, warns = [], []
CITE_RE = re.compile(r'<cite-ref href="[^"]+">.*?</cite-ref>', re.S)
ABBR_RE = re.compile(
    r"(?<![A-Za-z0-9])"
    r"(?:[A-Z]{2,}|[A-Z]{1,4}\d+)"
    r"(?:[&-](?:[A-Z0-9]{1,}|qPCR))*"
    r"(?![A-Za-z0-9])"
)


def err(m):
    errors.append(m)


def warn(m):
    warns.append(m)


def load(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        err(f"{p}: JSON 解析失败 {e}")
        return None


def report_authored_texts(report):
    """Yield main-report prose in the same order readers encounter it."""
    for key in ("title", "question", "purpose", "requirements"):
        if isinstance(report.get(key), str):
            yield report[key]
    conclusion = report.get("conclusion") or {}
    if report.get("mode", "question") == "review":
        explanation = report.get("catalog_explanation") or {}
        for key in ("method", "rationale"):
            if isinstance(explanation.get(key), str):
                yield explanation[key]
    for category in report.get("catalog") or []:
        for key in ("category", "description"):
            if isinstance(category.get(key), str):
                yield category[key]
        for item in category.get("items") or []:
            if isinstance(item.get("note"), str):
                yield item["note"]
    for item in conclusion.get("items") or []:
        if isinstance(item.get("text"), str):
            yield item["text"]
        yield from (x for x in item.get("reasoning") or [] if isinstance(x, str))
    yield from (x for x in conclusion.get("methods") or [] if isinstance(x, str))
    yield from (x for x in report.get("notes") or [] if isinstance(x, str))


def check_abbreviations(report):
    definitions = report.get("abbreviations")
    exclusions = report.get("abbreviation_exclusions") or []
    if definitions is None:
        definitions = {}
    if not isinstance(definitions, dict):
        err("abbreviations 必须是 {缩写: 全称} 对象")
        definitions = {}
    if not isinstance(exclusions, list) or not all(isinstance(x, str) for x in exclusions):
        err("abbreviation_exclusions 必须是字符串数组")
        exclusions = []
    for abbr, full_name in definitions.items():
        if not isinstance(abbr, str) or not abbr.strip() or not isinstance(full_name, str) or not full_name.strip():
            err(f"abbreviations 含无效条目：{abbr!r}（缩写和全称均须为非空字符串）")

    prose = "\n".join(report_authored_texts(report))
    candidates = set(ABBR_RE.findall(prose))
    # Evidence markers are internal cross-references, not prose abbreviations.
    candidates = {x for x in candidates if not re.fullmatch(r"E\d+", x)}
    unmapped = sorted(candidates - set(definitions) - set(exclusions))
    for abbr in unmapped:
        err(f"缩写 {abbr} 未在 abbreviations 中声明全称，也未列入 abbreviation_exclusions")
    for abbr in sorted(set(definitions) - candidates):
        warn(f"abbreviations 中的 {abbr} 未在主报告正文出现")


def check_paper(p, f, root):
    pid = f.stem
    try:
        reader.metric(p)
        reader.data_html(p.get("imaging_data"))
        reader.study_label(p)
    except (ValueError, TypeError, AttributeError) as exc:
        err(f"{pid} 元数据错误，{exc}")
    if p.get("id") != pid:
        err(f"{f.name}: id 应为 {pid!r}，实际 {p.get('id')!r}")
    for k in ("title", "authors", "journal", "year", "source_url"):
        if not p.get(k):
            err(f"{pid}: 缺少字段 {k}")
    if p.get("source_url") and not re.match(r"^https?://", p["source_url"]):
        err(f"{pid}: source_url 必须是 http(s) 链接")
    lang = (p.get("lang") or "").lower()
    if not lang:
        err(f"{pid}: 缺少 lang")
    if p.get("source_type", "journal") not in ("journal", "other"):
        err(f"{pid}: source_type 只能是 journal / other")
    if p.get("source_type") == "other" and not (p.get("other_reason") or "").strip():
        err(f"{pid}: source_type=other 必须填写 other_reason")
    blocks = p.get("blocks") or []
    if not blocks:
        err(f"{pid}: blocks 为空")
    ids, seen_sections = set(), set()
    for i, b in enumerate(blocks):
        bid = b.get("id", "")
        if not re.match(r"^p-\d+$", bid):
            err(f"{pid}: block[{i}] id {bid!r} 不符合 p-N")
        if bid in ids:
            err(f"{pid}: block id 重复 {bid}")
        ids.add(bid)
        if b.get("section") not in SECTIONS:
            err(f"{pid}: {bid} section {b.get('section')!r} 不在 {sorted(SECTIONS)}")
        seen_sections.add(b.get("section"))
        original = b.get("original") or ""
        translation = b.get("translation") or ""
        if not original.strip():
            err(f"{pid}: {bid} original 为空")
        if "<cite-ref" in original and len(CITE_RE.findall(original)) != original.count("<cite-ref"):
            err(f"{pid}: {bid} original 含格式损坏的引用角标")
        if lang != "zh" and not translation.strip():
            err(f"{pid}: {bid} 缺少 translation（非中文文献必须逐块翻译）")
        if lang != "zh":
            original_cites = CITE_RE.findall(original)
            translated_cites = CITE_RE.findall(translation)
            if "<cite-ref" in translation and len(translated_cites) != translation.count("<cite-ref"):
                err(f"{pid}: {bid} translation 含格式损坏的引用角标")
            if translated_cites != original_cites:
                err(f"{pid}: {bid} 译文必须原样保留全部引用角标及其路径")
    if p.get("fulltext", True) and blocks and seen_sections == {"abstract"}:
        warn(f"{pid}: 只有摘要但 fulltext 未设为 false")
    if "abstract" not in seen_sections:
        warn(f"{pid}: 没有 abstract 章节")
    for fg in p.get("figures") or []:
        img = fg.get("image", "")
        if not img:
            err(f"{pid}: 图 {fg.get('id')} 缺少 image")
        elif re.match(r"^https?://", img):
            warn(f"{pid}: 图 {fg.get('id')} 使用远程图片 {img}（离线不可用）")
        elif not (root / img).exists():
            err(f"{pid}: 图片文件不存在 {img}")
        if not (fg.get("caption") or "").strip():
            warn(f"{pid}: 图 {fg.get('id')} 无图注")
    return ids


def citation_links(html, prefix):
    blocks = re.findall(
        rf'<div class="blk[^"]*" id="{prefix}-\d+"[^>]*>(.*?)</div>',
        html,
        re.S,
    )
    links = []
    for body in blocks:
        links.extend(re.findall(r'<sup class="cite-ref"><a href="([^"]+)"([^>]*)>', body))
    return links


def check_citation_html(paper, path, html):
    """Catch dead local fragments, collapsed superscript CSS, and click interception."""
    pid = paper.get("id", path.stem)
    if re.search(r"\.cite-ref[^{]*\{[^}]*line-height:\s*0", html):
        err(f"{path.name}: 角标 CSS 不得使用 line-height:0，否则上标会被压扁看不见")
    has_markers = any(
        "<cite-ref" in ((block.get("original") or "") + (block.get("translation") or ""))
        for block in paper.get("blocks") or []
    )
    if has_markers:
        if "vertical-align:super" not in html:
            err(f"{path.name}: 角标必须用上标样式 vertical-align:super")
        if "if(e.target.closest('a')) return;" not in html:
            err(f"{path.name}: 段落点击不得拦截角标链接")

    expected_orig = sum(len(CITE_RE.findall(block.get("original") or "")) for block in paper.get("blocks") or [])
    expected_trans = sum(len(CITE_RE.findall(block.get("translation") or "")) for block in paper.get("blocks") or [])
    orig_sup = citation_links(html, "p")
    trans_sup = citation_links(html, "t")
    if expected_orig != len(orig_sup):
        err(f"{pid}: 原文栏角标 {len(orig_sup)} 个，与 JSON cite-ref {expected_orig} 个不一致")
    lang = (paper.get("lang") or "").lower()
    if lang != "zh" and expected_trans != len(trans_sup):
        err(f"{pid}: 译文栏角标 {len(trans_sup)} 个，与 JSON cite-ref {expected_trans} 个不一致")
    for href, attrs in orig_sup + trans_sup:
        if href.startswith("#") or not re.match(r"^https?://", href):
            err(f"{pid}: 角标链接不能是本地无效片段 {href}；须接到原文网站同一路径")
        if 'target="_blank"' not in attrs:
            err(f"{pid}: 角标链接必须在新标签打开原文，避免打到本页空锚点")


def check_katex(root, papers):
    """Portable math: local KaTeX vendor, pages load it, JSON has no publisher TeX shells."""
    katex_js = root / "vendor" / "katex" / "katex.min.js"
    katex_css = root / "vendor" / "katex" / "katex.min.css"
    auto_js = root / "vendor" / "katex" / "contrib" / "auto-render.min.js"
    fonts = root / "vendor" / "katex" / "fonts"
    if not katex_js.exists() or not katex_css.exists() or not auto_js.exists():
        err("缺少本地 KaTeX（vendor/katex/katex.min.js、katex.min.css、contrib/auto-render.min.js）；请重新运行 build_report.py")
    if not fonts.is_dir() or not any(fonts.glob("KaTeX_*.woff2")):
        err("缺少本地 KaTeX 字体 vendor/katex/fonts/KaTeX_*.woff2；公式会退回系统字体且 \\mathbb 等会缺字")
    pages = list((root / "refs").glob("*.html"))
    idx = root / "index.html"
    if idx.exists():
        pages.append(idx)
    for path in pages:
        html = path.read_text(encoding="utf-8")
        if "katex.min.js" not in html or "renderMathInElement" not in html:
            err(f"{path.name}: 页面必须加载本地 KaTeX 并调用 renderMathInElement")
        if "cdn.jsdelivr" in html or "cdnjs.cloudflare" in html or "katex.org/" in html:
            err(f"{path.name}: 不得使用外网 CDN 加载 KaTeX；报告文件夹须可离线拷贝")
    for p in papers:
        pid = p.get("id", "")
        for block in p.get("blocks") or []:
            blob = (block.get("original") or "") + (block.get("translation") or "")
            if r"\documentclass" in blob:
                err(f"{pid}: {block.get('id')} 公式仍含 \\documentclass 外壳，KaTeX 无法渲染；须剥到 $...$ / $$...$$")
        for fg in p.get("figures") or []:
            if r"\documentclass" in (fg.get("caption") or ""):
                err(f"{pid}: 图 {fg.get('id')} 图注仍含 \\documentclass 外壳")


def check_html(root, papers, report):
    idx = root / "index.html"
    if not idx.exists():
        err("index.html 不存在，请先运行 build_report.py")
        return
    html = idx.read_text(encoding="utf-8")
    if 'id="references"' in html or "<h2>参考文献</h2>" in html:
        err("index.html 不应单独列出参考文献；review 模式须在文献分类目录中完整列出")
    for required in (
        "<h2>结论</h2>",
        "<h3>1. 结论</h3>",
        "<h3>2. 得出这些结论的手段</h3>",
    ):
        if required not in html:
            err(f"index.html 缺少固定结论结构：{required}")
    if "<h3>2. 得出这一结论的逻辑推理</h3>" in html:
        err("index.html 不应单独列出结论的逻辑推理部分")
    data_mtime = max([f.stat().st_mtime for f in (root / "data").rglob("*.json")] or [0])
    if idx.stat().st_mtime < data_mtime:
        warn("index.html 比 data/ 里的 JSON 旧，请重新构建")
    items = report.get("conclusion", {}).get("items") or []
    arts = re.findall(r'<article class="conclusion-item" id="([^"]*)">(.*?)</article>', html, re.S)
    if len(arts) != len(items):
        err(f"index.html 结论卡片数 {len(arts)} ≠ report.json conclusion.items 数 {len(items)}")
    if 'name="reader-id"' in html or 'id="report-notes-v1"' in html:
        try:
            uid,_ = reader.read_notes(html)
            reader.arrange(report,papers)
            by_id={p["id"]:p for p in papers}
            for p in papers:
                ref=root/"refs"/(p["id"]+".html")
                if ref.is_file():
                    page=ref.read_text(encoding="utf8")
                    if reader.ID.findall(page)!=[uid] or f'data-note-target="{p["id"]}"' not in page:
                        err(f"{p['id']} 阅读页与主报告笔记标识不一致")
                    if reader.metric(p) not in page:
                        err(f"{p['id']} 没有正确显示期刊指标")
            for (_,article),item in zip(arts,items):
                loc=re.findall(r'<a class="btn loc" href="([^"]*)"',article)
                expected=[f"refs/{s['ref_id']}.html#{s['anchor']}" for s in item['sources']]
                if loc!=expected:err("结论文献的顺序或锚点与数据不符")
                for row,src in zip(article.split('<div class="conclusion-source">')[1:],item['sources']):
                    if reader.metric(by_id[src['ref_id']]) not in row:err("结论来源缺少期刊指标")
            if report.get('mode')=='review':
                rows=re.findall(r'<tr>(<td class="num">.*?)</tr>',html,re.S)
                entries=[i for g in report['catalog'] for i in g['items']]
                if len(rows)!=len(entries):err("目录条目数量不一致")
                for row,it in zip(rows,entries):
                    p=by_id[it['ref_id']]
                    if f'href="refs/{p["id"]}.html"' not in row or reader.metric(p) not in row or reader.data_html(p.get('imaging_data')) not in row:
                        err(f"{p['id']} 目录顺序、指标或数据入口不一致")
        except (ValueError,KeyError,TypeError,AttributeError) as exc:
            err(f"笔记、指标或文献元数据错误，{exc}")
    for cid, body in arts:
        expected_sources = len(items[int(cid[1:]) - 1].get("sources") or []) if re.fullmatch(r"C\d+", cid) else 0
        if body.count('<div class="conclusion-reasoning">') != 1:
            err(f"{cid}: 每条结论下必须显示且只显示一个逻辑推理区块")
        ext = re.findall(r'<a class="btn ext" href="([^"]*)"', body)
        loc = re.findall(r'<a class="btn loc" href="([^"]*)"', body)
        if len(ext) != expected_sources or len(loc) != expected_sources:
            err(f"{cid}: 每项来源必须恰有两个链接；应有 {expected_sources}/{expected_sources} 个，实际 {len(ext)}/{len(loc)}")
            continue
        for external in ext:
            if not re.match(r"^https?://", external):
                err(f"{cid}: 原始来源链接不是 http(s)：{external}")
        for local in loc:
            path, _, anchor = local.partition("#")
            target = root / path
            if not target.exists():
                err(f"{cid}: 本地文献不存在 {path}")
            elif anchor and f'id="{anchor}"' not in target.read_text(encoding="utf-8"):
                err(f"{cid}: 锚点 #{anchor} 在 {path} 中不存在")
    check_ref_pages(root, papers)


def check_ref_pages(root, papers):
    for p in papers:
        rp = root / "refs" / f"{p['id']}.html"
        if not rp.exists():
            err(f"refs/{p['id']}.html 不存在")
            continue
        h = rp.read_text(encoding="utf-8")
        need = ['id="orig"', 'id="figscroll"', 'id="caption"']
        if (p.get("lang") or "").lower() != "zh":
            need.append('id="trans"')
        for n in need:
            if n not in h:
                err(f"refs/{p['id']}.html 缺少窗格 {n}")
        if p.get("figures") and 'id="figfold"' not in h:
            err(f"refs/{p['id']}.html 图片切换按钮缺少可折叠控件 figfold")
        if 'class="no-trans"' in h and (p.get("lang") or "").lower() != "zh":
            err(f"refs/{p['id']}.html 非中文文献却隐藏了翻译栏")
        check_citation_html(p, rp, h)
    check_katex(root, papers)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    root = Path(sys.argv[1]).resolve()
    data = root / "data"
    report_path = data / "report.json"
    if not report_path.exists():
        paper_files = sorted((data / "papers").glob("*.json")) if (data / "papers").exists() else []
        if not paper_files:
            err("data/papers/ 下没有文献 JSON")
            return finish()
        papers = []
        for f in paper_files:
            p = load(f)
            if p is None:
                continue
            p.setdefault("id", f.stem)
            papers.append(p)
            check_paper(p, f, root)
        check_ref_pages(root, papers)
        return finish()
    report = load(report_path)
    if report is None:
        return finish()
    for k in ("question", "purpose", "requirements"):
        if not (report.get(k) or "").strip():
            err(f"report.json 缺少 {k}")
    mode = report.get("mode", "question")
    if mode not in ("question", "review"):
        err(f"mode 必须是 question / review，实际 {mode!r}")
    check_abbreviations(report)

    paper_files = sorted((data / "papers").glob("*.json")) if (data / "papers").exists() else []
    if not paper_files:
        err("data/papers/ 下没有文献 JSON")
    papers, block_ids = [], {}
    for f in paper_files:
        p = load(f)
        if p is None:
            continue
        p.setdefault("id", f.stem)
        papers.append(p)
        block_ids[f.stem] = check_paper(p, f, root)
    pids = set(block_ids)

    if mode == "review":
        explanation = report.get("catalog_explanation")
        required_explanation_keys = {"method", "rationale"}
        if not isinstance(explanation, dict):
            err("review 模式必须有 catalog_explanation 对象")
        else:
            actual_keys = set(explanation)
            if actual_keys != required_explanation_keys:
                err("catalog_explanation 应当且只应当包含 method 和 rationale")
            for key in required_explanation_keys:
                if not isinstance(explanation.get(key), str) or not explanation[key].strip():
                    err(f"catalog_explanation.{key} 必须是非空文本")
        cats = report.get("catalog") or []
        if not cats:
            err("review 模式必须有 catalog")
        for c in cats:
            if not c.get("category"):
                err("catalog 项缺少 category")
            for it in c.get("items") or []:
                if it.get("ref_id") not in pids:
                    err(f"catalog[{c.get('category')}] 引用了不存在的 ref_id {it.get('ref_id')}")
        covered = {it.get("ref_id") for c in cats for it in c.get("items") or []}
        for pid in pids - covered:
            err(f"{pid} 未出现在任何分类目录中（分类目录必须完整覆盖全部文献）")

    conclusion = report.get("conclusion")
    if not isinstance(conclusion, dict):
        err("必须有 conclusion 对象")
        conclusion = {}
    conclusion_items = conclusion.get("items")
    if not isinstance(conclusion_items, list) or not conclusion_items:
        err("conclusion.items 必须是非空结论数组")
        conclusion_items = []
    for index, item in enumerate(conclusion_items, 1):
        label = f"conclusion.items[{index - 1}]"
        if not isinstance(item, dict):
            err(f"{label} 必须是对象")
            continue
        if set(item) != {"text", "reasoning", "sources"}:
            err(f"{label} 应当且只应当包含 text、reasoning 和 sources")
        if not isinstance(item.get("text"), str) or not item["text"].strip():
            err(f"{label}.text 必须是非空结论文本")
        reasoning = item.get("reasoning")
        if not isinstance(reasoning, list) or not reasoning or not all(
            isinstance(step, str) and step.strip() for step in reasoning
        ):
            err(f"{label}.reasoning 必须是非空字符串数组，说明得出本条结论的逻辑推理")
        sources = item.get("sources")
        if not isinstance(sources, list) or not sources:
            err(f"{label}.sources 必须是非空来源数组")
            continue
        for source_index, source in enumerate(sources):
            source_label = f"{label}.sources[{source_index}]"
            if not isinstance(source, dict):
                err(f"{source_label} 必须是对象")
                continue
            unexpected = set(source) - {"ref_id", "anchor", "source_url"}
            if unexpected:
                err(f"{source_label} 含不允许字段 {sorted(unexpected)}；来源只保留文献、锚点和链接")
            rid = source.get("ref_id")
            if rid not in pids:
                err(f"{source_label}.ref_id {rid!r} 不存在")
                continue
            anchor = source.get("anchor")
            if not anchor:
                err(f"{source_label}.anchor 必填，以便本地链接定位到原文")
            elif anchor not in block_ids[rid]:
                err(f"{source_label}.anchor {anchor} 不在 {rid} 的 blocks 中")
            if source.get("source_url") and not re.match(r"^https?://", source["source_url"]):
                err(f"{source_label}.source_url 不是 http(s)")
    if "reasoning" in conclusion:
        err("conclusion.reasoning 已废弃；请迁移到每个 conclusion.items[].reasoning")
    methods = conclusion.get("methods")
    if not isinstance(methods, list) or not methods or not all(
        isinstance(method, str) and method.strip() for method in methods
    ):
        err("conclusion.methods 必须是非空字符串数组（得出这些结论的手段）")
    if "how" in report:
        err("how 字段已废弃；请迁移到 conclusion.items[].reasoning / conclusion.methods")
    if "evidence" in report:
        err("evidence 字段已废弃；请把论据来源迁移到 conclusion.items[].sources")

    check_html(root, papers, report)
    finish()


def finish():
    for w in warns:
        print("WARN ", w)
    for e in errors:
        print("ERROR", e)
    if errors:
        print(f"\nFAILED: {len(errors)} error(s), {len(warns)} warning(s)")
        sys.exit(1)
    print(f"\nOK: 0 errors, {len(warns)} warning(s)")
    sys.exit(0)


if __name__ == "__main__":
    main()
