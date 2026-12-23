<!doctype html>
<html lang="{{PAGE_LANG}}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{TITLE}} · 参考文献阅读页</title>
<style>
:root{
  --bg:#f6f7f9;--panel:#fff;--line:#e3e6ea;--ink:#1f2328;--muted:#6a737d;
  --accent:#1f6feb;--hl:#fff3bf;--sec:#eaf2ff;
  --c1:1fr;--c2:1fr;--c3:1fr;--r1:58%;
}
*{box-sizing:border-box}
html,body{height:100%;margin:0}
body{font:16px/1.7 system-ui,"Segoe UI","PingFang SC","Microsoft YaHei",Georgia,serif;color:var(--ink);background:var(--bg);display:flex;flex-direction:column;overflow:hidden}
a{color:var(--accent)}
.bar{display:flex;align-items:center;gap:16px;padding:10px 16px;background:var(--panel);border-bottom:1px solid var(--line);flex:0 0 auto}
.bar .back,.bar .src{white-space:nowrap;text-decoration:none;font-size:14px;padding:6px 10px;border:1px solid var(--line);border-radius:6px;background:#fafbfc}
.bar .src{border-color:#b6d0ff;background:#eaf2ff}
.bar .meta{flex:1;min-width:0}
.bar h1{font-size:16px;margin:0;line-height:1.35;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.bar .sub{font-size:13px;color:var(--muted);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.bar .flag{font-size:12px;color:#8a6d00;background:#fff8dc;border:1px solid #f0dc82;border-radius:4px;padding:0 6px;margin-left:6px}

.grid{flex:1 1 auto;min-height:0;display:grid;grid-template-columns:var(--c1) 6px var(--c2) 6px var(--c3);gap:0;padding:8px;height:100%}
body.no-trans .grid{grid-template-columns:var(--c1) 6px var(--c3)}
body.no-trans #pane-trans,body.no-trans #div-2{display:none}

.pane{background:var(--panel);border:1px solid var(--line);border-radius:8px;display:flex;flex-direction:column;min-height:0;min-width:0;overflow:hidden}
.pane-title{margin:0;padding:8px 14px;font-size:13px;font-weight:600;letter-spacing:.06em;color:var(--muted);border-bottom:1px solid var(--line);background:#fafbfc;flex:0 0 auto;display:flex;justify-content:space-between;align-items:center}
.pane-title .hint{font-weight:400;font-size:12px}
.scroll{flex:1 1 auto;min-height:0;overflow:auto;padding:14px 18px 40vh 18px;scroll-behavior:smooth}

.divider{background:transparent;position:relative}
.divider.v{cursor:col-resize}
.divider.h{cursor:row-resize;height:6px}
.divider::after{content:"";position:absolute;inset:0;margin:auto;background:var(--line);border-radius:3px;transition:background .15s}
.divider.v::after{width:2px}
.divider.h::after{height:2px}
.divider:hover::after,.divider.active::after{background:var(--accent)}

.sec-tag{display:inline-block;font-size:12px;font-weight:600;color:#0b4aa2;background:var(--sec);border-radius:4px;padding:1px 8px;margin:18px 0 6px}
.sec-tag:first-child{margin-top:0}
.blk{position:relative;padding:4px 8px;margin:0 -8px 8px;border-radius:6px;transition:background .25s;cursor:pointer;scroll-margin-top:12px;overflow-wrap:anywhere}
.blk.h{font-weight:700;font-size:17px;margin-top:14px}
.blk.pre{white-space:pre-wrap;font-family:ui-monospace,Consolas,monospace;font-size:13.5px;background:#fafbfc}
.blk:hover{background:#f3f5f8}
.blk:target,.blk.hl{background:var(--hl)}
.blk .n{position:absolute;left:-30px;top:6px;font-size:11px;color:#b0b7c0;user-select:none}
.cite-ref{font-size:11px;line-height:1;vertical-align:super;position:relative;top:-0.15em;margin:0 .12em;font-weight:600}
.cite-ref a{color:var(--accent);text-decoration:none;pointer-events:auto}
.cite-ref a:hover{text-decoration:underline}
.scroll{padding-left:40px}

.right{display:grid;grid-template-rows:var(--r1) 6px minmax(0,1fr);overflow:hidden}
.figpane{position:relative;min-height:0;display:flex;flex-direction:column;overflow:hidden}
.figscroll{flex:1 1 auto;min-height:0;overflow:hidden;padding:0;background:#fafbfc;cursor:grab;position:relative;display:flex;align-items:center;justify-content:center;touch-action:none}
.figscroll.dragging{cursor:grabbing}
.figscroll img{display:block;max-width:100%;max-height:100%;width:auto;height:auto;user-select:none;-webkit-user-drag:none;transform-origin:center center;will-change:transform;pointer-events:none}
.figscroll .empty{padding:40px 20px;color:var(--muted);text-align:center;pointer-events:none}
.figbtns{position:absolute;top:8px;left:8px;display:flex;align-items:flex-start;gap:6px;padding:6px;border-radius:8px;background:rgba(0,0,0,.35);backdrop-filter:blur(4px);-webkit-backdrop-filter:blur(4px);max-width:calc(100% - 16px);z-index:2}
.figbtns:not(:has(#figbtnlist button)){display:none}
.figbtns.folded{padding:4px}
.figbtn-list{display:flex;flex-wrap:wrap;gap:6px;min-width:0}
.figbtns.folded .figbtn-list{display:none}
.figbtns button{font:12px system-ui,"Segoe UI","Microsoft YaHei";padding:3px 9px;border-radius:5px;border:1px solid rgba(255,255,255,.35);background:rgba(255,255,255,.18);color:#fff;cursor:pointer}
.figbtns button:hover{background:rgba(255,255,255,.35)}
.figbtn-list button.on{background:rgba(255,255,255,.9);color:#111;border-color:#fff}
.figfold{flex:0 0 auto;width:24px;min-width:24px;height:24px;padding:0;line-height:1;font-size:13px}
.figtools{position:absolute;right:8px;bottom:8px;font-size:11px;color:#fff;background:rgba(0,0,0,.35);padding:2px 8px;border-radius:5px;z-index:2;pointer-events:none}
.caption{padding:12px 16px 30px;font-size:14.5px;line-height:1.65;color:#333;overflow-wrap:anywhere}
.caption .lab{font-weight:700;margin-right:6px}
.caption p{margin:0 0 8px}
.katex-display{margin:.55em 0;overflow-x:auto;overflow-y:hidden;padding:.15em 0}
.blk .katex{font-size:1.05em}
</style>
<link rel="stylesheet" href="{{KATEX_HREF_CSS}}">
<script defer src="{{KATEX_HREF_JS}}"></script>
<script defer src="{{KATEX_HREF_AUTO}}"></script>
</head>
<body class="{{BODY_CLASS}}">
<header class="bar">
  <a class="back" href="../index.html">← 返回主报告</a>
  <div class="meta">
    <h1 title="{{TITLE_ATTR}}">{{TITLE}}</h1>
    <div class="sub">{{AUTHORS}} · <i>{{JOURNAL}}</i> · {{YEAR}} {{VOLPAGES}}{{FLAGS}}</div>
  </div>
  <a class="src" href="{{SOURCE_URL}}" target="_blank" rel="noopener">原始来源 ↗</a>
</header>

<main class="grid" id="grid">
  <section class="pane" id="pane-orig">
    <h2 class="pane-title">原文 <span class="hint">{{LANG_NAME}} · 点击段落可高亮对应译文</span></h2>
    <div class="scroll" id="orig">{{ORIG_BLOCKS}}</div>
  </section>
  <div class="divider v" id="div-1" data-col="1"></div>
  <section class="pane" id="pane-trans">
    <h2 class="pane-title">翻译 <span class="hint">中文 · 与左栏逐块对应</span></h2>
    <div class="scroll" id="trans">{{TRANS_BLOCKS}}</div>
  </section>
  <div class="divider v" id="div-2" data-col="2"></div>
  <section class="pane right" id="pane-right">
    <div class="figpane" id="figpane">
      <div class="figbtns" id="figbtns">
        <button type="button" class="figfold" id="figfold" aria-expanded="true" aria-controls="figbtnlist" title="折叠切换按钮">▾</button>
        <span class="figbtn-list" id="figbtnlist">{{FIG_BUTTONS}}</span>
      </div>
      <div class="figscroll" id="figscroll">{{FIG_INITIAL}}</div>
      <div class="figtools">滚轮缩放 · 拖动平移 · 双击复位</div>
    </div>
    <div class="divider h" id="div-3"></div>
    <div class="scroll caption" id="caption" style="padding-left:16px">{{CAPTION_INITIAL}}</div>
  </section>
</main>

<script>
(function(){
  var FIGURES = {{FIGURES_JSON}};
  var hasTrans = !document.body.classList.contains('no-trans');
  var orig = document.getElementById('orig'), trans = document.getElementById('trans');

  /* ---- paragraph pairing / highlight ---- */
  function clearHl(){ document.querySelectorAll('.blk.hl').forEach(function(e){e.classList.remove('hl');}); }
  function hlPair(n, scrollOther, instant){
    clearHl();
    var a = document.getElementById('p-'+n), b = document.getElementById('t-'+n);
    if(a) a.classList.add('hl');
    if(b) b.classList.add('hl');
    if(scrollOther){
      var opt = {block:'center', behavior: instant ? 'instant' : 'smooth'};
      if(a) a.scrollIntoView(opt);
      if(b) b.scrollIntoView(opt);
    }
  }
  document.querySelectorAll('.blk').forEach(function(el){
    el.addEventListener('click', function(e){
      if(e.target.closest('a')) return;
      hlPair(el.dataset.n, true, false);
    });
  });
  function onHash(){
    var m = /^#(?:p|t)-(\d+)$/.exec(location.hash);
    if(m) hlPair(m[1], true, true);
  }
  window.addEventListener('hashchange', onHash); onHash();

  /* ---- column / row resizing ---- */
  var grid = document.getElementById('grid'), root = document.documentElement;
  function panes(){ return hasTrans ? ['pane-orig','pane-trans','pane-right'] : ['pane-orig','pane-right']; }
  function startColDrag(div, idx){
    return function(e){
      e.preventDefault(); div.classList.add('active');
      var ids = panes(), left = document.getElementById(ids[idx-1]), right = document.getElementById(ids[idx]);
      var w = ids.map(function(id){ return document.getElementById(id).getBoundingClientRect().width; });
      var x0 = e.clientX, lw = w[idx-1], rw = w[idx];
      function mv(ev){
        var dx = ev.clientX - x0, nl = Math.max(160, lw+dx), nr = Math.max(160, rw-dx);
        if(nl+nr !== lw+rw){ nl = Math.min(nl, lw+rw-160); nr = lw+rw-nl; }
        w[idx-1]=nl; w[idx]=nr;
        var vars = hasTrans ? ['--c1','--c2','--c3'] : ['--c1','--c3'];
        vars.forEach(function(v,i){ root.style.setProperty(v, w[i]+'px'); });
      }
      function up(){ div.classList.remove('active'); window.removeEventListener('mousemove',mv); window.removeEventListener('mouseup',up); }
      window.addEventListener('mousemove',mv); window.addEventListener('mouseup',up);
    };
  }
  var d1 = document.getElementById('div-1'), d2 = document.getElementById('div-2');
  d1.addEventListener('mousedown', startColDrag(d1,1));
  if(hasTrans) d2.addEventListener('mousedown', startColDrag(d2,2));
  var d3 = document.getElementById('div-3'), rightPane = document.getElementById('pane-right');
  d3.addEventListener('mousedown', function(e){
    e.preventDefault(); d3.classList.add('active');
    var rect = rightPane.getBoundingClientRect(), y0 = e.clientY, h0 = document.getElementById('figpane').getBoundingClientRect().height;
    function mv(ev){ var h = Math.min(rect.height-80, Math.max(80, h0 + ev.clientY - y0)); root.style.setProperty('--r1', h+'px'); }
    function up(){ d3.classList.remove('active'); window.removeEventListener('mousemove',mv); window.removeEventListener('mouseup',up); }
    window.addEventListener('mousemove',mv); window.addEventListener('mouseup',up);
  });
  window.addEventListener('resize', function(){ ['--c1','--c2','--c3'].forEach(function(v){ root.style.removeProperty(v); }); });

  /* ---- figure viewer: transform pan in all 4 directions; collapsible switcher ---- */
  var fs = document.getElementById('figscroll'), cap = document.getElementById('caption'), btns = document.getElementById('figbtns');
  var fold = document.getElementById('figfold'), list = document.getElementById('figbtnlist');
  var cur = -1, zoom = 1, panX = 0, panY = 0, img = null, drag = null;
  function typeset(el){
    if(!window.renderMathInElement || !el) return;
    renderMathInElement(el, {
      delimiters: [
        {left: '$$', right: '$$', display: true},
        {left: '\\[', right: '\\]', display: true},
        {left: '$', right: '$', display: false},
        {left: '\\(', right: '\\)', display: false}
      ],
      throwOnError: false,
      ignoredTags: ['script','noscript','style','textarea']
    });
  }
  function esc(s){ return String(s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function applyTx(){
    if(!img) return;
    img.style.transform = 'translate('+panX+'px,'+panY+'px) scale('+zoom+')';
  }
  function fit(){
    zoom = 1; panX = 0; panY = 0;
    if(img) applyTx();
  }
  function show(i){
    if(!FIGURES.length) return;
    cur = i; var f = FIGURES[i];
    fs.innerHTML = '';
    img = document.createElement('img'); img.src = f.image; img.alt = f.label || ('Figure '+(i+1));
    img.addEventListener('error', function(){ fs.innerHTML = '<div class="empty">图片加载失败：'+esc(f.image)+'</div>'; img=null; });
    fs.appendChild(img); fit();
    cap.innerHTML = '<p><span class="lab">'+esc(f.label||'')+'</span>'+esc(f.caption||'').replace(/\n+/g,'</p><p>')+'</p>';
    cap.scrollTop = 0;
    list.querySelectorAll('button').forEach(function(b,j){ b.classList.toggle('on', j===i); });
    typeset(cap);
  }
  list.querySelectorAll('button').forEach(function(b,j){ b.addEventListener('click', function(){ show(j); }); });
  fold.addEventListener('click', function(){
    var folded = btns.classList.toggle('folded');
    fold.setAttribute('aria-expanded', folded ? 'false' : 'true');
    fold.title = folded ? '展开切换按钮' : '折叠切换按钮';
    fold.textContent = folded ? '▸' : '▾';
  });
  fs.addEventListener('wheel', function(e){
    if(!img) return; e.preventDefault();
    var r = fs.getBoundingClientRect();
    var ox = e.clientX - r.left - r.width/2;
    var oy = e.clientY - r.top - r.height/2;
    var old = zoom; zoom = Math.min(8, Math.max(0.2, zoom * (e.deltaY < 0 ? 1.15 : 1/1.15)));
    var k = zoom/old;
    panX = ox - k * (ox - panX);
    panY = oy - k * (oy - panY);
    applyTx();
  }, {passive:false});
  fs.addEventListener('dblclick', function(){ fit(); });
  fs.addEventListener('pointerdown', function(e){
    if(e.button!==0 || !img) return;
    drag = {x:e.clientX, y:e.clientY, px:panX, py:panY};
    fs.classList.add('dragging');
    try{ fs.setPointerCapture(e.pointerId); }catch(err){}
    e.preventDefault();
  });
  fs.addEventListener('pointermove', function(e){
    if(!drag) return;
    panX = drag.px + (e.clientX - drag.x);
    panY = drag.py + (e.clientY - drag.y);
    applyTx();
  });
  function endDrag(){ drag = null; fs.classList.remove('dragging'); }
  fs.addEventListener('pointerup', endDrag);
  fs.addEventListener('pointercancel', endDrag);
  if(FIGURES.length) show(0);
  document.addEventListener('DOMContentLoaded', function(){
    typeset(orig); typeset(trans); typeset(cap);
  });
})();
</script>
</body>
</html>
