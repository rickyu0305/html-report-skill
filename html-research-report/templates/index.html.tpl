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
.ev{display:grid;grid-template-columns:52px 1fr 128px;gap:14px;padding:16px 0;border-bottom:1px solid var(--line);scroll-margin-top:60px}
.ev:last-child{border-bottom:0}
.ev:target{background:var(--hl);margin:0 -16px;padding:16px;border-radius:8px}
.ev-num{font-weight:700;color:var(--accent2);font-size:15px;padding-top:2px}
.ev-body p{margin:0 0 6px}
.ev-body,.brief dd,ol.refs li,.summary{overflow-wrap:anywhere}
.claim{font-size:16.5px}
.quote{margin:6px 0 8px;padding:6px 12px;border-left:3px solid #d0d7de;color:#444;font-size:14.5px;background:#fafbfc}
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
ol.refs{padding-left:0;list-style:none;margin:0;counter-reset:r}
ol.refs li{display:grid;grid-template-columns:44px 1fr;gap:10px;padding:10px 0;border-bottom:1px solid var(--line);font-size:15px}
ol.refs li:last-child{border-bottom:0}
ol.refs .num{font-weight:700;color:var(--accent2)}
ol.refs .rlinks{margin-top:4px;font-size:13.5px}
ol.refs .rlinks a{margin-right:14px}
ul.notes{padding-left:20px;margin:0;color:#444;font-size:15px}
footer{color:var(--muted);font-size:13px;text-align:center;margin-top:30px}
@media (max-width:720px){.ev{grid-template-columns:40px 1fr}.ev-links{grid-column:1/-1;flex-direction:row}.brief{grid-template-columns:1fr}}
</style>
</head>
<body>
<div class="wrap">
  <header class="hero">
    <h1>{{TITLE}}<span class="mode">{{MODE_LABEL}}</span></h1>
    <div class="date">生成日期 {{DATE}} · 论据 {{N_EVIDENCE}} 条 · 参考文献 {{N_REFS}} 篇（期刊 {{N_JOURNAL}} 篇）</div>
    <dl class="brief">
      <dt>研究问题</dt><dd>{{QUESTION}}</dd>
      <dt>研究目的</dt><dd>{{PURPOSE}}</dd>
      <dt>核心要求</dt><dd>{{REQUIREMENTS}}</dd>
    </dl>
  </header>

  <nav class="toc">
    <a href="#conclusion">{{CONCLUSION_HEADING}}</a>
    <a href="#how">如何得出这一结论</a>
    <a href="#evidence">论据</a>
    <a href="#references">参考文献</a>
    {{NOTES_TOC}}
  </nav>

  <section id="conclusion">
    <h2>{{CONCLUSION_HEADING}}</h2>
    {{CONCLUSION_HTML}}
  </section>

  <section id="how">
    <h2>如何得出这一结论</h2>
    {{HOW_HTML}}
  </section>

  <section id="evidence">
    <h2>支持结论的论据</h2>
    <p class="cite" style="margin:-6px 0 10px">每条论据附两个链接：<b>原始来源</b> 指向文献的原始数据网站；<b>本地文献</b> 指向本报告中已处理的三栏阅读页并定位到对应段落。</p>
    {{EVIDENCE_HTML}}
  </section>

  <section id="references">
    <h2>参考文献</h2>
    {{REFS_HTML}}
  </section>

  {{NOTES_HTML}}

  <footer>本报告为静态 HTML，可整体拷贝；所有本地链接为相对路径。</footer>
</div>
</body>
</html>
