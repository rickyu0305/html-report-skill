# reference.md — 数据结构与规则细节

## 1. 报告目录约定

```
<报告目录>/
  data/report.json          Agent 编写
  data/papers/<ref-id>.json 每篇来源一个文件，文件名 = id
  images/<ref-id>-<fig-id>.<ext>
  index.html  refs/<ref-id>.html   由 build_report.py 生成，勿手改
```

`ref-id` 用 `ref-01`、`ref-02`… 两位补零，便于排序。参考文献编号 [1][2]… 按 id 排序自动分配。

## 2. paper JSON（`data/papers/ref-XX.json`）

```json
{
  "id": "ref-01",
  "title": "Original title",
  "authors": "Smith J, Lee K, Wang L",
  "journal": "The Lancet",
  "year": "2022",
  "volume_pages": "399(10325):629-655",
  "doi": "10.1016/S0140-6736(21)02724-0",
  "pmid": "35065702",
  "pmcid": "PMC8841637",
  "source_url": "https://doi.org/10.1016/S0140-6736(21)02724-0",
  "lang": "en",
  "fulltext": true,
  "source_type": "journal",
  "other_reason": "",
  "blocks": [
    {"id": "p-1", "section": "abstract", "type": "h", "original": "Abstract", "translation": "摘要"},
    {"id": "p-2", "section": "abstract", "type": "p", "original": "Background ...", "translation": "背景 ……"},
    {"id": "p-3", "section": "body", "type": "h", "original": "Introduction", "translation": "引言"}
  ],
  "figures": [
    {"id": "fig-1", "label": "Figure 1", "image": "images/ref-01-fig-1.jpg",
     "caption": "Figure 1. Study flow diagram. ..."}
  ]
}
```

字段说明：

| 字段 | 说明 |
|------|------|
| `source_url` | 第一个超链接（原始数据网站）。优先 `https://doi.org/<doi>`；无 DOI 用 PMC / 出版社 / 官方页面 URL。必填。 |
| `lang` | 原文语言 ISO 码。`zh` 时阅读页隐藏翻译栏，`translation` 可省略。 |
| `fulltext` | `false` 表示只拿到摘要；主报告参考文献条目会标"仅摘要"。 |
| `source_type` | `journal`（同行评议期刊）或 `other`。`other` 必须填写 `other_reason`。 |
| `blocks[].id` | 全文唯一，格式 `p-N`，N 从 1 递增，按原文顺序。论据 `anchor` 引用它。 |
| `blocks[].section` | `abstract` / `body` / `methods` / `discussion` 四选一，其它章节不收录。 |
| `blocks[].type` | `h` 标题、`p` 段落。表格可转成纯文本段落，或用 `type: "pre"` 保留等宽排版。 |
| `blocks[].translation` | 非 `zh` 文献必填、不可为空字符串。 |
| `figures[].image` | 相对报告目录的路径。下载失败时可填远程 URL，但校验会给 WARN。 |
| `figures[].caption` | 原文图注，不翻译。 |

### 章节归类规则（fetch 脚本自动执行，人工抓取时照此办）

按章节标题（不分大小写）匹配：

- `methods`：methods, materials, experimental, procedure, study design, participants, statistical analysis, patients and methods, 方法, 材料
- `discussion`：discussion, conclusion(s), limitations, perspectives, implications, 讨论, 结论
- `abstract`：`<abstract>` 元素内容；结构化摘要的小标题作 `type:"h"` 块
- `body`：其余正文（introduction, background, results, 引言, 结果 …）
- 丢弃：acknowledg*, references, funding, conflict, competing, author contributions, supplementary, data availability, ethics, abbreviations, 致谢, 参考文献, 利益冲突

只对**顶层章节**按标题归类；子章节一律继承父章节（例如 Results 下的 "Sensitivity analysis" 仍是 body），但子章节命中致谢/参考文献/补充材料等丢弃词时仍会被丢弃。抓取后如发现归类错误，手动改 `section`。

## 3. report JSON（`data/report.json`）

```json
{
  "title": "报告标题",
  "question": "研究问题原文",
  "purpose": "研究目的原文",
  "requirements": "核心要求原文",
  "mode": "question",
  "date": "2026-09-15",

  "conclusion": {
    "summary": "一段直接回答研究问题的话（question 模式必填）",
    "points": ["要点 1（可引用 [E1]）", "要点 2"]
  },

  "catalog": [
    {"category": "分类名（来自核心要求）",
     "description": "该类一句话说明（可选）",
     "items": [{"ref_id": "ref-01", "note": "该文在此分类下的一句话概括"}]}
  ],

  "how": {
    "summary": "总体方法一段话",
    "steps": ["检索：数据库 + 关键词 + 时间范围", "纳入/排除标准", "证据分级与权重", "推理链"]
  },

  "evidence": [
    {"id": "E1",
     "claim": "用自己的话写的可核验事实（含数字、样本量、效应量、研究类型）",
     "ref_id": "ref-01",
     "anchor": "p-12",
     "quote": "可选：原文关键句摘录",
     "source_url": "",
     "note": "可选：对该证据的限制/说明"}
  ],

  "notes": ["可选：全局局限性、利益冲突声明等"]
}
```

规则：

- `mode: "question"` 用 `conclusion`；`mode: "review"` 用 `catalog`（`conclusion.summary` 可选，作为目录前的总述）。
- `evidence[].source_url` 为空时脚本取对应 paper 的 `source_url`。只有当论据来自同一文献的不同外部页面（如补充材料）时才单独填写。
- `evidence[].anchor` 必须是该 paper `blocks` 中存在的 id。若论据综合了多个段落，anchor 指向最关键的一段，其余在 `note` 中说明。
- 文本字段支持 `[E1]`、`[ref-01]` 内联标记，构建时自动转成跳转链接。

## 4. 生成页面的样式约定

- 纯静态、无外部依赖，CSS/JS 内联在每个 HTML 中；所有链接为相对路径。
- 字体：`system-ui, "Segoe UI", "PingFang SC", "Microsoft YaHei", serif fallback`；正文 16px，行高 1.7。
- 主报告最大宽 960px 居中；论据卡片右侧两个按钮固定文案：`原始来源 ↗`、`本地文献 →`。
- 文献页：`grid-template-columns: 1fr 6px 1fr 6px 1fr`（zh 文献为 `1fr 6px 1fr`），分隔条 `cursor: col-resize`；右栏内部再以横向分隔条分成图片 / 图注。
- 四个窗格 `overflow: auto; min-height: 0`，互不影响。图片窗格支持滚轮缩放、按住拖动平移、双击复位。
- 图片切换按钮浮层：`position:absolute; top:8px; left:8px; background: rgba(0,0,0,.35); backdrop-filter: blur(4px)`，当前图高亮。
- 锚点高亮：`:target` 与被点击块使用 `background:#fff3bf` 并平滑滚动，对侧栏同号块同步高亮。

## 5. 脚本一览

| 脚本 | 作用 | 用法 |
|------|------|------|
| `search_papers.py` | Europe PMC + Crossref 检索，输出候选 JSON | `python scripts/search_papers.py "query" [--limit 25] [--year-from 2015] [--out file.json]` |
| `fetch_europepmc.py` | 抓取 PMC 全文（JATS XML）→ paper JSON + 图片 | `python scripts/fetch_europepmc.py PMC123 --id ref-01 --out <报告目录>`；或 `--doi` / `--pmid` |
| `build_report.py` | `data/` → `index.html` + `refs/*.html` | `python scripts/build_report.py <报告目录>` |
| `validate_report.py` | 交付前校验 | `python scripts/validate_report.py <报告目录>` 退出码 0 表示通过 |

网络脚本使用 `urllib`，如需代理请设置 `HTTPS_PROXY` 环境变量。Europe PMC 有速率限制，批量抓取时脚本已内置 1 秒间隔。
