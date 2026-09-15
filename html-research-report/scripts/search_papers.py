#!/usr/bin/env python3
"""Search peer-reviewed literature via Europe PMC and Crossref; merge and rank.

Usage:
    python search_papers.py "query terms" [--limit 25] [--year-from 2015] [--out candidates.json]
                            [--no-crossref] [--oa-only] [--sort relevance|cited|date]

Output columns: #  FT  OA  J  year  cited  PMCID  journal  title
  FT = full text fetchable via fetch_europepmc.py (has PMCID)
  OA = open access,  J = peer-reviewed journal article (preprints/books/etc. = '-')
Standard library only. Set HTTPS_PROXY if needed.
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

UA = "html-research-report-skill/1.0 (mailto:research-report@example.org)"
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
CROSSREF = "https://api.crossref.org/works"


def get_json(url, timeout=40, retries=3):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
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


def search_epmc(q, limit, year_from, oa_only, sort="relevance"):
    query = q
    if year_from:
        query += f" AND PUB_YEAR:[{year_from} TO 2100]"
    if oa_only:
        query += " AND OPEN_ACCESS:y"
    params = {"query": query, "format": "json", "pageSize": min(limit, 100), "resultType": "lite"}
    if sort == "cited":
        params["sort"] = "CITED desc"
    elif sort == "date":
        params["sort"] = "P_PDATE_D desc"
    url = EPMC + "?" + urllib.parse.urlencode(params)
    out = []
    try:
        data = get_json(url)
    except Exception as e:  # noqa: BLE001
        print(f"WARN Europe PMC 请求失败: {e}", file=sys.stderr)
        return out
    if "resultList" not in data:
        print(f"WARN Europe PMC 返回异常: {str(data)[:200]}", file=sys.stderr)
    for r in data.get("resultList", {}).get("result", []):
        src = r.get("source", "")
        pubtype = (r.get("pubType") or "").lower()
        is_journal = src in ("MED", "PMC", "AGR", "CBA", "HIR") and bool(r.get("journalTitle")) and "preprint" not in pubtype
        doi = (r.get("doi") or "").lower()
        out.append({
            "title": r.get("title", "").rstrip("."),
            "authors": r.get("authorString", ""),
            "journal": r.get("journalTitle", "") or ("preprint" if src == "PPR" else ""),
            "year": r.get("pubYear", ""),
            "doi": doi,
            "pmid": r.get("pmid", ""),
            "pmcid": r.get("pmcid", ""),
            "is_journal": is_journal,
            "is_open_access": r.get("isOpenAccess") == "Y",
            "has_fulltext": bool(r.get("pmcid")) or r.get("inEPMC") == "Y",
            "cited_by": int(r.get("citedByCount") or 0),
            "pub_type": pubtype,
            "source_url": f"https://doi.org/{doi}" if doi else (f"https://europepmc.org/article/{src}/{r.get('id')}"),
            "from": ["europepmc"],
        })
    return out


def search_crossref(q, limit, year_from):
    params = {"query": q, "rows": min(limit, 50), "select": "DOI,title,author,container-title,issued,is-referenced-by-count,URL,type", "mailto": "research-report@example.org"}
    flt = ["type:journal-article"]
    if year_from:
        flt.append(f"from-pub-date:{year_from}")
    params["filter"] = ",".join(flt)
    url = CROSSREF + "?" + urllib.parse.urlencode(params)
    out = []
    try:
        data = get_json(url)
    except Exception as e:  # noqa: BLE001
        print(f"WARN Crossref 请求失败: {e}", file=sys.stderr)
        return out
    for it in data.get("message", {}).get("items", []):
        doi = (it.get("DOI") or "").lower()
        authors = ", ".join(f"{a.get('family', '')} {a.get('given', '')[:1]}".strip() for a in it.get("author", [])[:6])
        if len(it.get("author", [])) > 6:
            authors += ", et al."
        year = ""
        parts = (it.get("issued") or {}).get("date-parts") or [[]]
        if parts and parts[0]:
            year = str(parts[0][0])
        out.append({
            "title": (it.get("title") or [""])[0],
            "authors": authors,
            "journal": (it.get("container-title") or [""])[0],
            "year": year,
            "doi": doi,
            "pmid": "",
            "pmcid": "",
            "is_journal": True,
            "is_open_access": False,
            "has_fulltext": False,
            "cited_by": int(it.get("is-referenced-by-count") or 0),
            "pub_type": "journal-article",
            "source_url": f"https://doi.org/{doi}" if doi else it.get("URL", ""),
            "from": ["crossref"],
        })
    return out


def merge(a, b):
    by_doi = {r["doi"]: r for r in a if r["doi"]}
    merged = list(a)
    for r in b:
        if r["doi"] and r["doi"] in by_doi:
            m = by_doi[r["doi"]]
            m["cited_by"] = max(m["cited_by"], r["cited_by"])
            m["from"] = sorted(set(m["from"]) | set(r["from"]))
            for k in ("authors", "journal", "year", "title"):
                if not m.get(k):
                    m[k] = r.get(k, "")
        else:
            merged.append(r)
    return merged


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("query")
    ap.add_argument("--limit", type=int, default=25)
    ap.add_argument("--year-from", type=int, default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--no-crossref", action="store_true")
    ap.add_argument("--oa-only", action="store_true")
    ap.add_argument("--sort", choices=["relevance", "cited", "date"], default="relevance", help="Europe PMC ordering; 'cited' surfaces landmark papers")
    args = ap.parse_args()

    res = search_epmc(args.query, args.limit, args.year_from, args.oa_only, args.sort)
    if not args.no_crossref:
        time.sleep(0.5)
        res = merge(res, search_crossref(args.query, args.limit, args.year_from))
    res.sort(key=lambda r: (r["is_journal"], r["has_fulltext"], r["cited_by"]), reverse=True)
    res = res[: args.limit]

    print(f"{'#':>3} FT OA J  {'year':4} {'cited':>5}  {'PMCID':12} {'journal':28} title")
    for i, r in enumerate(res, 1):
        print(f"{i:>3} {'Y' if r['has_fulltext'] else '-':2} {'Y' if r['is_open_access'] else '-':2} {'Y' if r['is_journal'] else '-':2} "
              f"{r['year']:4} {r['cited_by']:>5}  {r['pmcid'][:12]:12} {r['journal'][:28]:28} {r['title'][:90]}")
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=2)
        print(f"\nsaved {len(res)} candidates -> {args.out}")


if __name__ == "__main__":
    main()
