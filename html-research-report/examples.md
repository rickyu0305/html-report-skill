# examples.md — 最小完整示例

## 输入

```
研究问题：间歇性禁食（IF）对成人减重及心血管代谢指标的效果是否随年龄不同？
研究目的：为不同年龄段人群制定饮食干预建议提供证据基础。
核心要求：只引用同行评议期刊的 RCT / 荟萃分析；标明证据强度；给出 LDL-C 风险提示。
```

→ 模式 `question`（不是"调研/综述"类要求）。

## 命令序列（PowerShell，`$SKILL` 为本目录）

```powershell
$R = "reports\IF-age-2026-09"          # 报告目录
python $SKILL/scripts/search_papers.py "intermittent fasting age body weight LDL randomized" --year-from 2018 --limit 25 --out _catch/s1.json
python $SKILL/scripts/search_papers.py "intermittent fasting meta-analysis cardiometabolic" --sort cited --limit 25 --out _catch/s2.json
python $SKILL/scripts/fetch_europepmc.py PMC13259446 --id ref-01 --out $R
python $SKILL/scripts/fetch_europepmc.py --doi 10.1056/NEJMoa2114833 --id ref-02 --out $R
# ... 逐篇翻译 data/papers/*.json 的 translation 字段，编写 data/report.json ...
python $SKILL/scripts/build_report.py $R
python $SKILL/scripts/validate_report.py $R
```

## data/report.json（节选）

```json
{
  "title": "间歇性禁食对不同年龄成人体重与心血管代谢指标的影响",
  "question": "间歇性禁食（IF）对成人减重及心血管代谢指标的效果是否随年龄不同？",
  "purpose": "为不同年龄段人群制定饮食干预建议提供证据基础。",
  "requirements": "只引用同行评议期刊的 RCT / 荟萃分析；标明证据强度；给出 LDL-C 风险提示。",
  "mode": "question",
  "date": "2026-09-15",
  "conclusion": {
    "summary": "IF 在所有年龄段均可显著降低体重与 BMI，但脂质与血糖获益具有年龄依赖性；年轻成人 LDL-C 升高值得警惕 [E1][E2]。",
    "points": ["体重/BMI：各年龄组一致下降 [E1]。", "LDL-C：年轻成人显著升高 [E2]。", "证据确定性低至极低（GRADE）[E3]。"]
  },
  "how": {
    "summary": "在 Europe PMC 与 Crossref 检索 2018 年以来的 RCT 与荟萃分析，仅纳入同行评议期刊文献，按 GRADE 评价证据确定性。",
    "steps": ["检索词：intermittent fasting AND (weight loss OR cardiometabolic) AND randomized", "纳入：成人、RCT 或 RCT 荟萃分析；排除动物、非随机研究", "证据加权：荟萃分析 > 单个 RCT > 综述", "综合形成结论，标注证据等级 [ref-01]"]
  },
  "evidence": [
    {"id": "E1", "claim": "荟萃分析（28 项 RCT，n=1833）显示 IF 在所有年龄组均显著降低体重与 BMI。", "ref_id": "ref-01", "anchor": "p-39",
     "quote": "IF significantly reduced body weight and BMI across all age groups"},
    {"id": "E2", "claim": "年轻成人（<30 岁）IF 后 LDL-C 一致且显著升高（荟萃分析）。", "ref_id": "ref-01", "anchor": "p-69",
     "note": "作者推测为反弹性脂质动员，需前瞻研究验证。"},
    {"id": "E3", "claim": "按 GRADE 标准，现有证据确定性为低至极低。", "ref_id": "ref-01", "anchor": "p-78"}
  ],
  "notes": ["纳入研究多为短期（≤12 周）干预，长期效应未知。"]
}
```

## data/papers/ref-01.json（fetch 脚本输出 + 翻译后节选）

```json
{
  "id": "ref-01",
  "title": "Age-Specific Analysis of the Effects of Intermittent Fasting on Body Composition and Cardiometabolic Markers ...",
  "authors": "Xing K, Liu R, Peng S, Zi X, Lian L, Yang B, Cen Y, Li Y, Zhao Y, Zhang Y.",
  "journal": "Nutrients", "year": "2026", "volume_pages": "18(11):1799",
  "doi": "10.3390/nu18111799", "pmid": "", "pmcid": "PMC13259446",
  "source_url": "https://doi.org/10.3390/nu18111799",
  "lang": "en", "fulltext": true, "source_type": "journal", "other_reason": "",
  "blocks": [
    {"id": "p-1", "section": "abstract", "type": "h", "original": "Abstract", "translation": "摘要"},
    {"id": "p-2", "section": "abstract", "type": "p",
     "original": "Background: Intermittent fasting (IF) is a popular dietary strategy ...",
     "translation": "背景：间歇性禁食（IF）是一种流行的饮食策略……"},
    {"id": "p-3", "section": "body", "type": "h", "original": "1. Introduction", "translation": "1. 引言"}
  ],
  "figures": [
    {"id": "fig-1", "label": "Figure 1", "image": "images/ref-01-fig-1.jpg",
     "caption": "PRISMA flow diagram for the selection process and inclusion of the human randomized controlled trials. ..."}
  ]
}
```

## review 模式的 catalog 示例

核心要求："按研究类型（RCT / 队列 / 机制研究）梳理 2020 年以来 IF 与心血管风险的文献"

```json
"mode": "review",
"catalog": [
  {"category": "RCT", "items": [{"ref_id": "ref-02", "note": "12 周 TRE vs 对照，n=116，体重差异无统计学意义"}]},
  {"category": "队列研究", "items": [{"ref_id": "ref-05", "note": "NHANES 8 小时进食窗与心血管死亡风险 HR 1.91"}]},
  {"category": "机制研究", "items": [{"ref_id": "ref-07", "note": "小鼠模型：禁食诱导肝脏 PPARα 通路"}]}
]
```

review 模式仍需 `evidence`：每个分类至少给出 1–2 条代表性论据，便于读者核验目录中的概括。
