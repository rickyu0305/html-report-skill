# reference.md — 数据结构与规则细节

## 1. 报告目录约定

```
<报告目录>/
  data/report.json          Agent 编写
  data/papers/<ref-id>.json 每篇来源一个文件，文件名 = id
  images/<ref-id>-<fig-id>.<ext>
  index.html  refs/<ref-id>.html   由 build_report.py 生成，勿手改
```

`ref-id` 用 `ref-01`、`ref-02`… 两位补零，便于排序。参考文献编号 [1][2]… 按 id 排序自动分配。构建时把 `$SKILL/vendor/katex/` 复制为报告目录下的 `vendor/katex/`（`katex.min.css`、`katex.min.js`、`contrib/auto-render.min.js`、fonts）。页面只用相对路径，禁止 jsDelivr / cdnjs。

只翻译、不写报告时：`reports/translated_refs/` 不建 `report.json`。`id` 与 JSON/HTML/图片文件名一律用文献标题（去掉 `<>:"/\\|?*`），不要用 `ref-01`。研究报告文件夹仍用 `ref-XX`，不得改名。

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
    {"id": "p-2", "section": "abstract", "type": "p", "original": "Background ...<cite-ref href=\"#R1\">1</cite-ref> The dynamics were $$\\dot{y}_t = W x_t - M y_t.\\tag{2}$$", "translation": "背景……<cite-ref href=\"#R1\">1</cite-ref> 动力学为 $$\\dot{y}_t = W x_t - M y_t.\\tag{2}$$"},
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
| `fulltext` | `false` 表示只拿到摘要；review 模式的文献分类目录条目会标“仅摘要”。 |
| `source_type` | `journal`（同行评议期刊）或 `other`。`other` 必须填写 `other_reason`。 |
| `blocks[].id` | 全文唯一，格式 `p-N`，N 从 1 递增，按原文顺序。结论来源的 `anchor` 引用它。 |
| `blocks[].section` | `abstract` / `body` / `methods` / `discussion` 四选一，其它章节不收录。 |
| `blocks[].type` | `h` 标题、`p` 段落。表格可转成纯文本段落，或用 `type: "pre"` 保留等宽排版。 |
| `blocks[].translation` | 非 `zh` 文献必填、不可为空字符串；必须原样保留 `original` 中所有 `<cite-ref href="…">…</cite-ref>` 标记。 |
| `figures[].image` | 相对报告目录的路径。下载失败时可填远程 URL，但校验会给 WARN。 |
| `figures[].caption` | 原文图注，不翻译。图注里的公式同样用 `$...$` / `$$...$$`。 |

### 数学公式

- JSON 只存 **KaTeX 能渲染的 LaTeX**：行内 `$...$`，独立公式 `$$...$$`（编号用 `\tag{n}`）。也识别 `\(...\)` / `\[...\]`。
- `fetch_europepmc.py` 优先 `<tex-math>`，否则 MathML `annotation encoding="*tex*"` / `alttext`，再否则把 MathML 转成近似 LaTeX。Europe PMC XML 失败时改 NCBI `efetch db=pmc`。
- 出版社常把公式写成一整份 mini-document（`\documentclass{minimal}...\begin{document}...\end{document}`）。必须剥到内核；残留 `\documentclass` 时校验失败。
- 翻译只动公式外的句子；定界符和命令原样复制到 `translation`。不要用字符级替换把 `$` 插进汉字（例如不要把 CA1 弄成 `阿蒙角$$区`）。
- 无 JATS、只能从 PDF 抄公式时，把破碎的 `xt ∈Rn`、`∆W = η(ytxt -W)` 改写成 `$x_t \in \mathbb{R}^n$`、`$\Delta W = \eta(y_t x_t^\top - W)$`。
- 构建：`build_report.py` 复制本地 KaTeX；markdown 表形式的 `type: pre` 公式改成 `$$...$$` 段落（否则 auto-render 会跳过 `<pre>`）。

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
  "abbreviations": {
    "RCT": "随机对照试验 / randomized controlled trial",
    "CI": "置信区间 / confidence interval"
  },
  "abbreviation_exclusions": ["TP53"],

  "conclusion": {
    "items": [
      {
        "text": "一条直接回答研究问题的简洁结论",
        "reasoning": [
          "最直接的来源事实支持一个中间判断",
          "该中间判断在适用范围内推出本条结论"
        ],
        "sources": [
          {"ref_id": "ref-01", "anchor": "p-12", "source_url": ""}
        ]
      }
    ],
    "methods": ["2. 手段 1：检索数据库、关键词与纳入排除", "手段 2：实验、统计或证据分级方法"]
  },

  "catalog_explanation": {
    "method": "如何分类：说明分类维度、边界及一篇文献可否跨类",
    "rationale": "为什么这样分类：说明该维度与研究目的/核心要求的关系"
  },

  "catalog": [
    {"category": "分类名（来自核心要求）",
     "description": "该类一句话说明（可选）",
     "items": [{"ref_id": "ref-01", "note": "该文在此分类下的一句话概括"}]}
  ],

  "notes": ["可选：全局局限性、利益冲突声明等"]
}
```

规则：

- 两种模式都必须填写 `conclusion`：顶层只含 `items` 与 `methods`。每个 `items[]` 内含本条结论及其逻辑推理和来源。旧字段 `how`、`summary`、顶层 `conclusion.reasoning` 和顶层 `evidence` 均已废弃。
- `conclusion.items[]` 应当且只应当包含非空 `text`、非空字符串数组 `reasoning` 与非空 `sources`。`reasoning` 逐步说明对应来源如何推出当前这条结论，不得集中写成独立部分。每项来源包含 `ref_id`、必填 `anchor` 和可选 `source_url`；页面显示文献题名、期刊、可核实的指标、数据入口及原文和本地阅读两个主链接，不显示作者、摘要、引文或详细论据。
- `mode: "question"` 在每条结论下直接显示其逻辑推理和来源；结论列表后显示统一手段，不生成独立逻辑推理或论据 section。
- `mode: "review"` 在“结论”前显示 `catalog`，并必须提供 `catalog_explanation`。该对象应当且只应当包含 `method`（文献如何分类）与 `rationale`（为什么这样分类）两个非空字段；不得包含研究结论、证据总结、推荐或局限性。研究结论统一写入 `conclusion.items`。
- `catalog` 必须覆盖 `data/papers/` 中全部文献；生成页面会在每条目录项中完整显示作者、题目、期刊、年份、卷页、DOI/PMID/PMCID（有则显示）及两个链接。
- 主报告一律不生成单独的“参考文献”章节。
- `abbreviations` 是主报告缩写到全称的映射。构建器按标题 → 问题/目的/要求 → 分类说明/目录（review）→ 各条结论及其逻辑推理 → 手段 → 说明的阅读顺序，将每个缩写首次出现自动展开为 `全称（缩写）`。值建议写作 `中文全称 / English full name`。
- `abbreviation_exclusions` 仅用于基因符号、产品名、数据集标识等不是缩写的全大写词。校验器会把未声明且未排除的全大写词视为错误。
- Agent 撰写的每篇非中文文献译文也必须在该文献内首次出现缩写时给出全称；原文保持不改。
- JATS 中指向参考文献的 `xref` 会被抓取器保存为 `<cite-ref href="原路径">角标文字</cite-ref>`。翻译时将完整标记放在对应语义位置，标记文字与 `href` 均不得改变。构建器在两栏中把它渲染为上标；JSON 里的片段路径保持原样，生成 HTML 时把 `#CR1` 这类本地无效片段接到该文 PMC/原始来源页。校验器会：比较原文/译文标记序列；核对阅读页 `<sup class="cite-ref">` 数量；拒绝 `href="#CR1"` 空锚点、`line-height:0` 和拦截角标点击的段落脚本。
- `conclusion.items[].sources[].source_url` 为空时脚本取对应 paper 的 `source_url`。只有当来源指向同一文献的特殊外部页面（如补充材料）时才单独填写。
- `conclusion.items[].sources[].anchor` 必须是该 paper `blocks` 中存在的 id，并指向最直接支持该结论的段落。
- 文本字段支持 `[ref-01]` 内联标记，构建时自动转成文献页链接。

## 4. 生成页面的样式约定

- 纯静态、无外部依赖，CSS/JS 内联在每个 HTML 中；所有链接为相对路径。
- 字体：`system-ui, "Segoe UI", "PingFang SC", "Microsoft YaHei", serif fallback`；正文 16px，行高 1.7。
- 主报告最大宽 960px 居中；每条结论下方的来源行只显示题名、期刊，以及固定文案按钮 `原始来源 ↗`、`本地文献 →`。
- 文献页：`grid-template-columns: 1fr 6px 1fr 6px 1fr`（zh 文献为 `1fr 6px 1fr`），分隔条 `cursor: col-resize`；右栏内部再以横向分隔条分成图片 / 图注。
- 四个窗格 `min-height: 0`，互不影响。图片窗格 `overflow: hidden`，用 `transform` 平移/缩放：鼠标按住可向上下左右任意方向拖动，不依赖滚动条溢出；滚轮缩放，双击复位。
- 图片切换按钮浮层：`position:absolute; top:8px; left:8px; background: rgba(0,0,0,.35); backdrop-filter: blur(4px)`，当前图高亮；左上角折叠钮可收起切图按钮，避免挡住图片。
- 角标：`.cite-ref` 必须是可见上标（`vertical-align:super`，禁止 `line-height:0`）；链接为原文网站 http(s)，禁止只写本地 `#CR1`。段落点击需忽略 `<a>`，以免角标点不开。
- 公式：每个 HTML 用相对路径加载 `vendor/katex/`，`DOMContentLoaded` 后对正文/译文/图注调用 `renderMathInElement`；`throwOnError: false`。不要外链 KaTeX。

## 5. 脚本一览

| 脚本 | 作用 | 用法 |
|------|------|------|
| `search_papers.py` | Europe PMC + Crossref 检索，输出候选 JSON | `python scripts/search_papers.py "query" [--limit 25] [--year-from 2015] [--out file.json]` |
| `fetch_europepmc.py` | 抓取 PMC 全文（JATS XML）→ paper JSON + 图片；公式写成 `$...$` / `$$...$$` | `python scripts/fetch_europepmc.py PMC123 --id ref-01 --out <报告目录>`；或 `--doi` / `--pmid` |
| `build_report.py` | `data/` → `index.html` + `refs/*.html`，并复制本地 KaTeX | `python scripts/build_report.py <报告目录>` |
| `validate_report.py` | 交付前校验（含本地 KaTeX 与无 `\documentclass` 外壳） | `python scripts/validate_report.py <报告目录>` 退出码 0 表示通过 |

网络脚本使用 `urllib`，如需代理请设置 `HTTPS_PROXY` 环境变量。Europe PMC 有速率限制，批量抓取时脚本已内置 1 秒间隔。

## 阅读功能与证据元数据

### 期刊、版本与研究条件

下列可选字段写在 paper JSON 顶层。示例仅展示格式，年份和数值须逐次核查。脚本不自动查询外部数据库。

```json
{
  "coverage": "全文",
  "translation_note": "已核对摘要、正文、方法和讨论。",
  "journal_if": {
    "year": 2025,
    "value": "20.3",
    "source": "https://www.nature.com/neuro/journal-impact"
  },
  "study": {"method": "2p", "species": "小鼠", "strong": true}
}
```

- `journal_if.year` 为指标年。默认采用最新可核实的同一年度两年期刊影响因子。以期刊或出版商指标页、JCR 等为准，排除五年指标和 CiteScore。无数值时填 `value: null` 及 `status`，例如“无当年 IF”“预印本 · IF 不适用”“IF 未核实”。除未核实外均保留来源。IF 只用于期刊信息展示。
- `coverage` 可写全文、作者稿全译、预印本全译、摘要与选段或仅摘要。与 `fulltext` 保持一致。论文已发表但译文使用早期版本时说明依据，IF 仍对应正式刊物。
- 仅在 report JSON 顶层设 `"reference_order": "ca1"` 时自动对各目录和每条结论的来源稳定排序。每篇都填 `study.method` 与四位发表年。方法顺序为 `2p`、`both`、`1p`、`calcium`（光子类型未核实）、`ephys`、`other`、`model`。只看支持该结果的记录方式，手术定位、光刺激和其他实验的成像方式不能代替在体采集方式。各组从新到旧，同年小鼠先于大鼠，再列其他物种。同条件下有明确干预、严格对照或独立验证的研究可记为 `strong: true`。相同优先级沿用输入顺序。在 JSON 中先按直接支持程度排序，保留同一论文的多个证据锚点。

### 数据可用性

优先填在 paper JSON 的 `imaging_data`，也兼容目录条目的同名字段。同一论文的多处标注应一致。

```json
{
  "imaging_data": {
    "kind": "raw",
    "description": "数据说明明确列出 H5 原始视频，下载可能要求登录。",
    "links": [{"label": "Dryad", "url": "https://doi.org/10.5061/dryad.crjdfn3ck"}],
    "request": false
  }
}
```

| kind | 判断依据 |
|---|---|
| raw | 仓库或原始说明明确提供未处理的实测视频，说明覆盖范围 |
| part | 只核实到原始采集样例 |
| frames | 已配准、降采样或未确认处理程度的逐帧影像 |
| login | 作者标明有原片，但权限或链接阻碍核实 |
| data | 处理后数据、活动矩阵、空间足迹、投影图等 |
| level | 有数据存档，不能确认数据层级 |
| ask | 作者说明需申请 |
| none | 未核实到公开数据，不能据此断言没有数据 |

除 ask 和 none 外都填可核查的入口。公开部分和申请部分并存时用公开部分分类，另记 `request: true` 并说明哪些数据需要申请。区分仅查声明、已查文件清单和实际下载验证。

### 笔记和重建

- 主报告使用稳定的 ref- 编号，禁止重新分配旧编号。直接双击 index.html 时，浏览器按路径和报告标识保存草稿。点击“连接原报告”并授权后才会写入原文件。实际授权有效期由浏览器决定，未同步草稿不会跟随文件复制或移动。
- 目录、结论和单篇阅读页共用同一条文献笔记。点“返回主报告”恢复原入口的位置和筛选条件。纯翻译模式仍按论文标题命名，独立阅读不依赖 index.html。
- 重建会保留主页的 reader-id 和 report-notes-v1。若用临时目录预览，应先复制旧主页供构建器合并，正式更新时还须核对期间新增的笔记。不要把个人笔记写进研究结论或用于文献排序。
