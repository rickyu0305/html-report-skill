#!/usr/bin/env python3
"""Validate a report folder before delivery.

Usage:
    python validate_report.py <report_dir>

Exit code 0 = OK (warnings allowed), 1 = errors found.
"""
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SECTIONS = {"abstract", "body", "methods", "discussion"}
errors, warns = [], []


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


def check_paper(p, f, root):
    pid = f.stem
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
        if not (b.get("original") or "").strip():
            err(f"{pid}: {bid} original 为空")
        if lang != "zh" and not (b.get("translation") or "").strip():
            err(f"{pid}: {bid} 缺少 translation（非中文文献必须逐块翻译）")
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


def check_html(root, papers, report):
    idx = root / "index.html"
    if not idx.exists():
        err("index.html 不存在，请先运行 build_report.py")
        return
    html = idx.read_text(encoding="utf-8")
    data_mtime = max([f.stat().st_mtime for f in (root / "data").rglob("*.json")] or [0])
    if idx.stat().st_mtime < data_mtime:
        warn("index.html 比 data/ 里的 JSON 旧，请重新构建")
    arts = re.findall(r'<article class="ev" id="([^"]*)">(.*?)</article>', html, re.S)
    if len(arts) != len(report.get("evidence", [])):
        err(f"index.html 论据卡片数 {len(arts)} ≠ report.json evidence 数 {len(report.get('evidence', []))}")
    for eid, body in arts:
        ext = re.findall(r'<a class="btn ext" href="([^"]*)"', body)
        loc = re.findall(r'<a class="btn loc" href="([^"]*)"', body)
        if len(ext) != 1 or len(loc) != 1:
            err(f"{eid}: 必须恰有 1 个原始来源链接和 1 个本地文献链接（实际 {len(ext)}/{len(loc)}）")
            continue
        if not re.match(r"^https?://", ext[0]):
            err(f"{eid}: 原始来源链接不是 http(s)：{ext[0]}")
        path, _, anchor = loc[0].partition("#")
        target = root / path
        if not target.exists():
            err(f"{eid}: 本地文献不存在 {path}")
        elif anchor and f'id="{anchor}"' not in target.read_text(encoding="utf-8"):
            err(f"{eid}: 锚点 #{anchor} 在 {path} 中不存在")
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
        if 'class="no-trans"' in h and (p.get("lang") or "").lower() != "zh":
            err(f"refs/{p['id']}.html 非中文文献却隐藏了翻译栏")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    root = Path(sys.argv[1]).resolve()
    data = root / "data"
    report = load(data / "report.json")
    if report is None:
        return finish()
    for k in ("question", "purpose", "requirements"):
        if not (report.get(k) or "").strip():
            err(f"report.json 缺少 {k}")
    mode = report.get("mode", "question")
    if mode not in ("question", "review"):
        err(f"mode 必须是 question / review，实际 {mode!r}")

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

    if mode == "question":
        if not ((report.get("conclusion") or {}).get("summary") or "").strip():
            err("question 模式必须有 conclusion.summary")
    else:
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
            warn(f"{pid} 未出现在任何分类目录中")

    how = report.get("how") or {}
    if not (how.get("summary") or how.get("steps")):
        err("缺少 how（如何得出结论）")

    evs = report.get("evidence") or []
    if not evs:
        err("evidence 为空")
    seen = set()
    used_refs = set()
    for ev in evs:
        eid = ev.get("id", "?")
        if eid in seen:
            err(f"evidence id 重复 {eid}")
        seen.add(eid)
        if not (ev.get("claim") or "").strip():
            err(f"{eid}: claim 为空")
        rid = ev.get("ref_id")
        if rid not in pids:
            err(f"{eid}: ref_id {rid!r} 不存在")
            continue
        used_refs.add(rid)
        anc = ev.get("anchor")
        if not anc:
            warn(f"{eid}: 未指定 anchor，本地链接只能定位到文献页顶部")
        elif anc not in block_ids[rid]:
            err(f"{eid}: anchor {anc} 不在 {rid} 的 blocks 中")
        if ev.get("source_url") and not re.match(r"^https?://", ev["source_url"]):
            err(f"{eid}: source_url 不是 http(s)")
    for pid in pids - used_refs:
        if mode == "question":
            warn(f"{pid} 没有被任何论据引用")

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
