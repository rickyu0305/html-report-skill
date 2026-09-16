---
name: html-research-report
description: Generates a portable HTML research-report folder from a brief (研究问题, 研究目的, 核心要求): academic main report plus per-paper three-column pages (原文 / 翻译 / figures) with dual source links. Use when producing HTML research reports, 文献调研 / literature reviews, journal-based evidence reports, or bilingual paper-reading HTML.
---

# HTML Research Report

输入三项内容：**研究问题**、**研究目的**、**核心要求**。输出一个自包含的报告文件夹：

```
<报告名>/
├── index.html            # 主报告
├── refs/ref-01.html …    # 每篇参考文献一页（三栏阅读页）
├── images/               # 文献图片（本地副本）
└── data/
    ├── report.json       # 主报告数据（由 Agent 编写）
    └── papers/ref-01.json…  # 每篇文献数据（脚本抓取 + Agent 翻译）
```

HTML 一律由 `scripts/build_report.py` 从 `data/` 生成，**不要手写 HTML**。Agent 的工作是：检索文献 → 填写 JSON → 翻译 → 构建 → 校验。

所有脚本仅依赖 Python 3 标准库（Windows 上若 `python` 不可用则用 `py`）。脚本路径相对本 SKILL.md 所在目录，下文记为 `$SKILL`。检索结果等中间文件放在工作区 `_catch/`。

## 工作流

```
- [ ] 1. 解析输入，判定模式（question / review）
- [ ] 2. 检索文献（scripts/search_papers.py），只选学术期刊
- [ ] 3. 抓取全文（scripts/fetch_europepmc.py），得到 data/papers/ref-XX.json
- [ ] 4. 翻译：为非中文文献逐块填写 translation（与 original 一一对应）
- [ ] 5. 编写 data/report.json（每条结论内含逻辑推理与来源；另写统一研究手段）
- [ ] 6. 构建：python $SKILL/scripts/build_report.py <报告目录>
- [ ] 7. 校验：python $SKILL/scripts/validate_report.py <报告目录>，修到 OK 为止
```

### 1. 判定模式

- **question**（默认）：主报告只有“结论”主体。每条结论下直接写出得出本条结论的逻辑推理，并附文献题名、期刊及两个来源链接；不单独设置“逻辑推理”或“论据”section。结论列表后统一说明得出这些结论的手段。
- **review**：当核心要求属于"文献调研 / 综述 / 梳理 / 盘点"类时启用。在“结论”之前增加**按核心要求分类的完整文献目录**。目录必须覆盖 `data/papers/` 中全部文献；每条完整列出作者、题目、期刊、年份、卷页、DOI/PMID/PMCID（有则列出）及两个链接。目录下先显示“分类说明”，且该 section **只能**说明“文献如何分类”与“为什么这样分类”，不得写研究结论、证据总结、推荐或局限性。其余部分不变。

在 `report.json` 的 `mode` 字段写 `"question"` 或 `"review"`。

### 2. 检索文献

```bash
python $SKILL/scripts/search_papers.py "query terms" --limit 25 --year-from 2015 --out _catch/search-1.json
python $SKILL/scripts/search_papers.py "query terms" --sort cited --out _catch/search-2.json   # 高引经典
```

脚本合并 Europe PMC（PubMed + PMC + 预印本）和 Crossref 结果，标出 `is_journal`、`is_open_access`、`pmcid`。选择规则：

1. 只选 `is_journal=true` 的同行评议期刊论文；预印本、会议、书籍、网页默认不选。
2. 优先 `pmcid` 非空（可抓全文）的论文；无全文时可先用摘要，但 paper JSON 中 `"fulltext": false`。
3. 至少查 2–3 组不同关键词（含一次 `--sort cited`），避免漏检；中文问题也要用英文关键词检索。
4. **只有当学术期刊确实没有相关信息时**才允许引用其他来源（官方指南、权威数据库、政府统计等）。此类来源同样要建 paper JSON（可只含相关段落），并设 `source_type: "other"` + `other_reason`（说明检索了哪些关键词、为何期刊无此信息）。

### 3. 抓取全文

```bash
python $SKILL/scripts/fetch_europepmc.py PMC1234567 --id ref-01 --out <报告目录>
# 也接受 DOI / PMID：  --doi 10.xxxx/yyy   或   --pmid 12345678
```

输出 `data/papers/ref-01.json` 并把图片下载到 `images/`。只保留 **摘要、正文、方法、讨论** 四类章节（脚本按标题自动归类，其余章节如致谢、参考文献、利益冲突会被丢弃）。抓取后打开 JSON 检查章节归类是否正确，错误的手动改 `section` 字段。

无 PMCID 的论文：用 WebFetch 打开出版社页面（OA 优先），按 `reference.md` 的 paper JSON 结构手工填写 `blocks` 和 `figures`；图片用 `curl`/`urllib` 存到 `images/`。仍拿不到全文则只填摘要并设 `"fulltext": false`。

### 4. 翻译

`lang` 不是 `zh` 的文献必须逐块翻译：在同一个 block 内把 `original` 译入 `translation`，**不得合并、拆分或跳过块**，标题翻标题、段落翻段落，表格（`type: pre`）保持行列结构。翻译要求：学术语体、术语统一、保留数字/单位/统计量/文献编号原样。抓取器会把引用文献角标保存为 `<cite-ref href="原路径">角标文字</cite-ref>`；翻译时必须在对应位置**逐字原样保留完整标记**，不得翻译、删除、重排或修改 `href`。构建后原文与译文都把该标记显示为上标；若原路径是页内片段（如 `#CR1`），会接到该文 PMC/原始来源页的同一片段，避免本地因不收录参考文献列表而点击无效。`figures[].caption` **不翻译**。`lang == "zh"` 的文献不填 translation，阅读页自动隐藏翻译栏。

大篇幅文献可分批翻译：多次读取 JSON、每次填一段范围的 `translation`，最后由校验脚本确认无空缺。

### 5. 编写 report.json

结构见 `reference.md`。关键约束：

- `conclusion.items` 是非空数组。每项应当且只应当包含简洁结论 `text`、本条结论的非空逻辑推理数组 `reasoning` 与非空来源数组 `sources`。不得加入原文摘录、证据卡片或长篇论据。
- `conclusion.items[].reasoning` 必须逐步说明本条来源信息如何推出本条结论；逻辑只能服务当前结论，不得把多条结论的推理集中到某一项，也不得使用顶层 `conclusion.reasoning`。
- 每个 `sources` 项必须有 `ref_id` 和 `anchor`（对应文献 `blocks` 中的块 id，如 `p-12`）。可选 `source_url`；留空时构建器使用该文献的 DOI/PMC/出版社链接。生成页面只展示文献题名、期刊和两个按钮：`原始来源 ↗`、`本地文献 →`。
- 同一结论可列多个来源；每个来源各自显示上述题名、期刊和两条链接。不要在结论来源行显示作者、摘要、引文或详细论据内容。
- `conclusion.methods` 写得出全部结论所采用的统一手段（检索、纳入排除、实验/统计方法、证据分级等），为非空数组。
- review 模式：`catalog[].category` 直接采用核心要求里的分类维度；一篇文献可出现在多个分类，但 `data/papers/` 中的每篇文献至少出现一次。主报告不另设“参考文献”章节，因此分类目录必须完整。
- review 模式必须填写 `catalog_explanation.method`（如何分类）与 `catalog_explanation.rationale`（为什么这样分类）。该对象应当且只应当有这两个字段；研究结论写入 `conclusion.items`，不要塞入分类说明。
- 主报告所有由 Agent 撰写的正文中，缩写第一次出现时必须标注全称。在 `abbreviations` 中声明 `{缩写: 全称}`，构建器会按页面阅读顺序把首次出现自动写成 `全称（缩写）`。基因符号、产品名等确实不是缩写的全大写词写入 `abbreviation_exclusions`，不得用排除项逃避应展开的缩写。

### 6–7. 构建与校验

```bash
python $SKILL/scripts/build_report.py  <报告目录>
python $SKILL/scripts/validate_report.py <报告目录>
```

校验项：每条结论下均有本条逻辑推理与至少一个来源；页面不存在独立逻辑推理或论据 section；每项来源恰有两个超链接且本地链接/锚点可达；统一手段完整；review 模式分类目录覆盖全部文献；分类说明只含 `method` / `rationale`；主报告不存在单独的参考文献章节；所有检测到的缩写均已声明全称或明确排除；非中文文献每个 block 都有非空 translation，且译文逐项原样保留原文中的引用角标及路径；阅读页角标必须渲染为 `<sup class="cite-ref">`，链接必须是 http(s) 原文页（禁止只写 `#CR1` 这类本地空锚点），CSS 不得 `line-height:0`，段落点击不得拦截角标；图片文件存在；有图的阅读页必须有可折叠切图控件 `figfold`；`source_type=other` 的文献必须有 `other_reason`；四个滚动窗格结构完整。**校验不通过不要交付。**

## 页面规格（由模板保证，Agent 需知晓）

**主报告 `index.html`**：头部展示研究问题 / 研究目的 / 核心要求 →（review 模式：分类说明 + 完整文献分类目录）→ **结论**。“结论”内先展示结论列表；每条卡片依次包含简洁结论、本条结论的逻辑推理、文献题名与期刊，以及两个按钮：`原始来源 ↗` 外链，`本地文献 →` 指向 `refs/ref-XX.html#p-N`。列表后展示 **2. 得出这些结论的手段**。**不设独立逻辑推理、论据或参考文献章节。**

**文献阅读页 `refs/ref-XX.html`**：三栏，四个独立滚动窗格，栏间分隔条可拖动改变宽度：

| 栏 | 内容 |
|----|------|
| 左 | 原文（摘要 / 正文 / 方法 / 讨论，未加工原文） |
| 中 | 翻译，块级一一对应，点击任一块高亮对侧同号块；`lang=zh` 时隐藏。引用角标显示为上标，点击打开原文页同一路径 |
| 右上 | 图片查看器：鼠标可向任意方向拖动平移，滚轮缩放，双击复位；左上角切图按钮可折叠 |
| 右下 | 当前图片的图注（原文，不翻译） |

## 交付前自查

- 每条结论都直接回答研究问题，并在同一条结论下写明来源怎样推出该结论；不得将逻辑推理集中到独立 section。
- review 模式的分类与核心要求一致，且完整列出全部文献及书目信息；分类说明无结论、推荐或局限性内容。
- 逐项检查主报告中缩写第一次出现是否已展开全称；不要检查论文原文引用 `quote`，但 Agent 撰写的译文也应在每篇文献内首次出现时标全称。
- 每条结论来源均来自期刊；`other` 来源都有理由说明。
- 用浏览器打开 `index.html` 点击 2–3 条结论来源的两个链接确认可达，并确认页面无独立“论据”section。
- 打开任意含引用的 `refs/ref-XX.html`：角标必须是上标；点击后打开原文网站对应参考文献，而不是本页空锚点。
- 报告文件夹可整体拷贝到其他电脑打开（无绝对路径、无外部 CSS/JS 依赖）。

## 更多资料

- JSON 结构、章节归类规则、样式约定：[reference.md](reference.md)
- 一个最小完整示例（report.json + paper json）：[examples.md](examples.md)
