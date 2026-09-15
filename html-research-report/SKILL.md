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
- [ ] 5. 编写 data/report.json（结论 / 推理 / 论据，每条论据绑定 ref_id + anchor）
- [ ] 6. 构建：python $SKILL/scripts/build_report.py <报告目录>
- [ ] 7. 校验：python $SKILL/scripts/validate_report.py <报告目录>，修到 OK 为止
```

### 1. 判定模式

- **question**（默认）：主报告顺序为 *结论 → 如何得出结论 → 论据 → 参考文献*。
- **review**：当核心要求属于"文献调研 / 综述 / 梳理 / 盘点"类时启用。结论部分改为**按核心要求分类的目录**，每条目录项含作者、期刊、年份，并链接到本地文献页。其余部分不变。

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

`lang` 不是 `zh` 的文献必须逐块翻译：在同一个 block 内把 `original` 译入 `translation`，**不得合并、拆分或跳过块**，标题翻标题、段落翻段落，表格（`type: pre`）保持行列结构。翻译要求：学术语体、术语统一、保留数字/单位/统计量/文献编号原样。`figures[].caption` **不翻译**。`lang == "zh"` 的文献不填 translation，阅读页自动隐藏翻译栏。

大篇幅文献可分批翻译：多次读取 JSON、每次填一段范围的 `translation`，最后由校验脚本确认无空缺。

### 5. 编写 report.json

结构见 `reference.md`。关键约束：

- 每条 `evidence` 必须有 `ref_id`（某个 `data/papers/<id>.json` 的 id）和 `anchor`（该文献 `blocks` 中的块 id，如 `p-12`；脚本据此生成第二个超链接并定位到该段）。`source_url` 留空时脚本自动用该文献的 DOI/PMC 链接作为第一个超链接。
- 论据用**自己的话**归纳一条可核验的事实（含数字、样本量、效应量），不要整段抄原文。
- `claim` 中标明证据强度：RCT / 队列 / 荟萃分析 / 综述 / 体外 等。
- `how`（如何得出结论）写明检索策略、纳入排除、证据权重与推理链，让读者能复现。
- review 模式：`catalog[].category` 直接采用核心要求里的分类维度；一篇文献可出现在多个分类。

### 6–7. 构建与校验

```bash
python $SKILL/scripts/build_report.py  <报告目录>
python $SKILL/scripts/validate_report.py <报告目录>
```

校验项：每条论据恰有两个超链接且本地链接/锚点可达；非中文文献每个 block 都有非空 translation；图片文件存在；`source_type=other` 的文献必须有 `other_reason`；四个滚动窗格结构完整。**校验不通过不要交付。**

## 页面规格（由模板保证，Agent 需知晓）

**主报告 `index.html`**：头部展示研究问题 / 研究目的 / 核心要求 → 结论（或分类目录）→ 如何得出结论 → 论据列表（每条右侧两个按钮：`原始来源 ↗` 外链，`本地文献 →` 指向 `refs/ref-XX.html#p-N`）→ 参考文献。

**文献阅读页 `refs/ref-XX.html`**：三栏，四个独立滚动窗格，栏间分隔条可拖动改变宽度：

| 栏 | 内容 |
|----|------|
| 左 | 原文（摘要 / 正文 / 方法 / 讨论，未加工原文） |
| 中 | 翻译，块级一一对应，点击任一块高亮对侧同号块；`lang=zh` 时隐藏 |
| 右上 | 图片查看器，半透明按钮浮层切换图片，可滚轮缩放、拖动平移 |
| 右下 | 当前图片的图注（原文，不翻译） |

## 交付前自查

- 结论直接回答研究问题；review 模式的分类与核心要求一致。
- 每条论据均来自期刊；`other` 来源都有理由说明。
- 用浏览器打开 `index.html` 点击 2–3 条论据的两个链接确认可达。
- 报告文件夹可整体拷贝到其他电脑打开（无绝对路径、无外部 CSS/JS 依赖）。

## 更多资料

- JSON 结构、章节归类规则、样式约定：[reference.md](reference.md)
- 一个最小完整示例（report.json + paper json）：[examples.md](examples.md)
