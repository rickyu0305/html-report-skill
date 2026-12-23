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
  "question": "IF 对成人减重及心血管代谢指标的效果是否随年龄不同？",
  "purpose": "为不同年龄段人群制定饮食干预建议提供证据基础。",
  "requirements": "只引用同行评议期刊的 RCT / 荟萃分析；标明证据强度；给出 LDL-C 风险提示。",
  "mode": "question",
  "date": "2026-09-15",
  "abbreviations": {
    "IF": "间歇性禁食 / intermittent fasting",
    "RCT": "随机对照试验 / randomized controlled trial",
    "LDL-C": "低密度脂蛋白胆固醇 / low-density lipoprotein cholesterol",
    "BMI": "体重指数 / body mass index",
    "GRADE": "推荐分级的评估、制定与评价 / Grading of Recommendations Assessment, Development and Evaluation"
  },
  "abbreviation_exclusions": [],
  "conclusion": {
    "items": [
      {
        "text": "IF 在各年龄段均可降低体重与 BMI。",
        "reasoning": ["各年龄组体重/BMI 均下降，因此 IF 的减重效应不局限于某一年龄段。"],
        "sources": [{"ref_id": "ref-01", "anchor": "p-39", "source_url": ""}]
      },
      {
        "text": "年轻成人采用 IF 时需警惕 LDL-C 升高，且当前证据确定性有限。",
        "reasoning": ["年轻成人 LDL-C 升高且证据确定性较低，因此本条结论同时保留风险提示与不确定性。"],
        "sources": [
          {"ref_id": "ref-01", "anchor": "p-69", "source_url": ""},
          {"ref_id": "ref-01", "anchor": "p-78", "source_url": ""}
        ]
      }
    ],
    "methods": ["在 Europe PMC 与 Crossref 检索 2018 年以来的 RCT 与荟萃分析。", "纳入成人 RCT 或 RCT 荟萃分析，排除动物与非随机研究。", "按 GRADE 评价证据确定性，并以荟萃分析 > 单个 RCT > 综述加权。"]
  },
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
    {"id": "p-3", "section": "body", "type": "h", "original": "1. Introduction", "translation": "1. 引言"},
    {"id": "p-4", "section": "body", "type": "p",
     "original": "The dynamics were $$\\dot{y}_t = W x_t - M y_t.\\tag{2}$$ with $x_t \\in \\mathbb{R}^n$.",
     "translation": "动力学为 $$\\dot{y}_t = W x_t - M y_t.\\tag{2}$$，其中 $x_t \\in \\mathbb{R}^n$。"}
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
"catalog_explanation": {
  "method": "按研究设计分为 RCT、队列研究和机制研究；一篇同时包含临床与机制实验的文献可跨类。",
  "rationale": "研究设计直接决定因果推断强度，这一分类最适合比较 IF 对心血管风险的证据等级。"
},
"conclusion": {
  "items": [
    {
      "text": "现有证据支持 IF 可短期减重，但心血管获益尚不一致。",
      "reasoning": ["RCT 支持短期体重下降，但队列研究的长期风险方向不一致，且机制研究不能单独证明临床获益。"],
      "sources": [
        {"ref_id": "ref-02", "anchor": "p-20", "source_url": ""},
        {"ref_id": "ref-05", "anchor": "p-11", "source_url": ""}
      ]
    }
  ],
  "methods": ["系统检索并按研究设计分类。", "比较效应量、偏倚风险与证据等级后综合判断。"]
},
"catalog": [
  {"category": "RCT", "items": [{"ref_id": "ref-02", "note": "12 周 TRE vs 对照，n=116，体重差异无统计学意义"}]},
  {"category": "队列研究", "items": [{"ref_id": "ref-05", "note": "NHANES 8 小时进食窗与心血管死亡风险 HR 1.91"}]},
  {"category": "机制研究", "items": [{"ref_id": "ref-07", "note": "小鼠模型：禁食诱导肝脏 PPARα 通路"}]}
]
```

review 模式同样把论据来源整合到 `conclusion.items[].sources`；页面只显示结论、文献题名、期刊和双链接，不展开论据内容。`catalog_explanation` 只说明如何分类与为何这样分类；不要放结论。`catalog` 必须至少一次列出 `data/papers/` 中的每篇文献；主报告不另设“论据”或“参考文献”章节。
