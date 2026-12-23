<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{TITLE}}</title>
<style>
:root{--bg:#f6f7f9;--panel:#fff;--line:#e3e6ea;--ink:#1f2328;--muted:#6a737d;--accent:#1f6feb;--accent2:#0b4aa2;--hl:#fff3bf}
*{box-sizing:border-box}
body{margin:0;font:16px/1.75 system-ui,"Segoe UI","PingFang SC","Microsoft YaHei",Georgia,serif;color:var(--ink);background:var(--bg)}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
.wrap{max-width:960px;margin:0 auto;padding:32px 24px 80px}
.hero{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:28px 32px;margin-bottom:20px}
.hero h1{margin:0 0 6px;font-size:28px;line-height:1.3}
.hero .date{color:var(--muted);font-size:13px;margin-bottom:18px}
.hero .mode{display:inline-block;font-size:12px;padding:1px 8px;border-radius:4px;background:#eaf2ff;color:var(--accent2);margin-left:8px;vertical-align:middle}
.brief{display:grid;grid-template-columns:96px 1fr;gap:8px 16px;margin:0}
.brief dt{color:var(--muted);font-size:14px;font-weight:600;padding-top:2px}
.brief dd{margin:0;white-space:pre-wrap}
nav.toc{position:sticky;top:0;z-index:5;background:rgba(246,247,249,.92);backdrop-filter:blur(6px);padding:10px 0;margin-bottom:8px;border-bottom:1px solid var(--line);font-size:14px}
nav.toc a{margin-right:18px;color:var(--ink)}
nav.toc a:hover{color:var(--accent)}
section{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:24px 32px;margin:20px 0;scroll-margin-top:56px}
section h2{margin:0 0 16px;font-size:21px;padding-bottom:10px;border-bottom:2px solid #eaf2ff}
section h3{font-size:17px;margin:22px 0 8px;color:var(--accent2)}
.summary{font-size:17px;background:#f8fbff;border-left:4px solid var(--accent);padding:12px 18px;border-radius:0 8px 8px 0;margin:0 0 16px}
ol.points,ol.steps{padding-left:22px;margin:0}
ol.points li,ol.steps li{margin:6px 0}
.cat{margin:18px 0 6px}
.cat-desc{color:var(--muted);font-size:14.5px;margin:0 0 8px}
table.catalog{width:100%;border-collapse:collapse;font-size:15px}
table.catalog th,table.catalog td{border-bottom:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}
table.catalog th{background:#fafbfc;font-weight:600;font-size:13.5px;color:var(--muted)}
table.catalog td.links{white-space:nowrap;width:120px}
table.catalog td.num{white-space:nowrap;width:36px}
table.catalog td.au{width:22%}
table.catalog td.jn{width:18%}
table.catalog td.ti{overflow-wrap:anywhere}
.brief dd,.summary{overflow-wrap:anywhere}
.conclusion-list{display:flex;flex-direction:column;gap:14px}
.conclusion-item{border:1px solid var(--line);border-radius:8px;padding:14px 16px;background:#fcfdff}
.conclusion-text{font-size:16.5px;margin:0 0 10px}
.conclusion-reasoning{margin:0 0 10px;padding:9px 12px;background:#f6f8fa;border-radius:6px;font-size:14.5px;color:#444}
.conclusion-reasoning b{color:var(--accent2)}
.conclusion-reasoning ol{margin:4px 0 0;padding-left:22px}
.conclusion-source{display:grid;grid-template-columns:1fr 252px;gap:12px;align-items:center;padding:8px 0;border-top:1px solid var(--line)}
.source-title{font-size:14px;color:var(--muted);overflow-wrap:anywhere}
.source-links{display:grid;grid-template-columns:1fr 1fr;gap:6px}
.cite{font-size:14px;color:var(--muted)}
.note{font-size:14px;color:#555}
.badge{display:inline-block;font-size:12px;padding:0 7px;border-radius:4px;margin-left:6px;vertical-align:middle}
.badge.other{background:#fff8dc;color:#8a6d00;border:1px solid #f0dc82}
.badge.abs{background:#f3f4f6;color:#555;border:1px solid #d0d7de}
.badge.type{background:#eaf2ff;color:var(--accent2)}
.ev-links{display:flex;flex-direction:column;gap:8px;align-items:stretch}
.btn{display:block;text-align:center;font-size:13.5px;padding:6px 10px;border-radius:6px;border:1px solid var(--line);background:#fafbfc;color:var(--ink);white-space:nowrap}
.btn:hover{text-decoration:none;border-color:var(--accent);color:var(--accent)}
.btn.ext{border-color:#b6d0ff;background:#eaf2ff;color:var(--accent2)}
.btn.loc{border-color:#c8e6c9;background:#f1f8f1;color:#1b5e20}
ul.notes{padding-left:20px;margin:0;color:#444;font-size:15px}
footer{color:var(--muted);font-size:13px;text-align:center;margin-top:30px}
.katex-display{margin:.55em 0;overflow-x:auto;overflow-y:hidden;padding:.15em 0}
@media (max-width:720px){.conclusion-source{grid-template-columns:1fr}.brief{grid-template-columns:1fr}}
</style>
<link rel="stylesheet" href="{{KATEX_HREF_CSS}}">
<script defer src="{{KATEX_HREF_JS}}"></script>
<script defer src="{{KATEX_HREF_AUTO}}"></script>
</head>
<body>
<div class="wrap">
  <header class="hero">
    <h1>{{TITLE}}<span class="mode">{{MODE_LABEL}}</span></h1>
    <div class="date">生成日期 {{DATE}} · 结论 {{N_CONCLUSIONS}} 条 · 参考文献 {{N_REFS}} 篇（期刊 {{N_JOURNAL}} 篇）</div>
    <dl class="brief">
      <dt>研究问题</dt><dd>{{QUESTION}}</dd>
      <dt>研究目的</dt><dd>{{PURPOSE}}</dd>
      <dt>核心要求</dt><dd>{{REQUIREMENTS}}</dd>
    </dl>
  </header>

  <nav class="toc">
    {{CATALOG_TOC}}
    <a href="#conclusion">结论</a>
    {{NOTES_TOC}}
  </nav>

  {{CATALOG_SECTION}}

  <section id="conclusion">
    <h2>结论</h2>
    <h3>1. 结论</h3>
    {{FINAL_CONCLUSION_HTML}}
    <h3>2. 得出这些结论的手段</h3>
    {{METHODS_HTML}}
  </section>

  {{NOTES_HTML}}

  <footer>本报告为静态 HTML，可整体拷贝；所有本地链接为相对路径。公式由本地 KaTeX 渲染，不依赖外网。</footer>
</div>
<script>
document.addEventListener('DOMContentLoaded', function(){
  if(!window.renderMathInElement) return;
  renderMathInElement(document.body, {
    delimiters: [
      {left: '$$', right: '$$', display: true},
      {left: '\\[', right: '\\]', display: true},
      {left: '$', right: '$', display: false},
      {left: '\\(', right: '\\)', display: false}
    ],
    throwOnError: false,
    ignoredTags: ['script','noscript','style','textarea']
  });
});
</script>
</body>
</html>
