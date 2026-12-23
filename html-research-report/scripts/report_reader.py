"""Optional bibliographic metadata and a self-contained, rebuild-safe report notebook."""
from pathlib import Path
from html import escape
from urllib.parse import urlsplit
import json, os, re, tempfile, uuid

ASSETS = Path(__file__).resolve().parent.parent / "templates"
ID = re.compile(r'<meta name="reader-id" content="([a-f0-9]{32})">')
NOTES = re.compile(r'<script type="application/json" id="report-notes-v1">([^<]*)</script>')
PAPER = re.compile(r'ref-[A-Za-z0-9_-]+')
KINDS = {'raw':'原始视频','part':'原始样例','frames':'其他帧序列','login':'原片链接待核',
         'data':'处理数据','level':'数据层级待核','ask':'向作者申请','none':'未核实公开数据'}
METHOD = ('2p','both','1p','calcium','ephys','other','model')
LABEL = ('双光子钙成像','双光子与单光子钙成像','单光子钙成像','钙成像（光子类型待核实）','电生理','其他实验','计算模型')


def check(ok, message):
    if not ok:
        raise ValueError(message)


def url(s):
    check(isinstance(s,str) and urlsplit(s).scheme in ('https','http') and urlsplit(s).netloc,
          '需要 http(s) 来源链接')
    return escape(s, quote=True)


def metric(p):
    j = p.get('journal_if')
    if j is None:
        return ''
    check(isinstance(j,dict),'journal_if 应为对象')
    y, v = j.get('year'), j.get('value')
    check(re.fullmatch(r'(19|20)\d{2}',str(y)), 'journal_if.year 必须为指标年份')
    if v is not None:
        check(re.fullmatch(r'\d+(\.\d+)?',str(v)) and p.get('source_type','journal')=='journal',
              '只有期刊才可标注非负数值 IF')
        status = 'IF '+str(v)
    else:
        status = j.get('status')
        check(isinstance(status,str) and status.strip(), '缺少 IF 时须注明原因')
    text = escape(status)+' · '+str(y)
    if not j.get('source') and v is None and '未核实' in status:
        return '<span class="journal-if">'+text+'</span>'
    return f'<a class="journal-if" title="期刊影响因子 · 查看来源" href="{url(j.get("source"))}" target="_blank" rel="noopener noreferrer">{text}</a>'


def coverage(p):
    value = p.get('coverage') or ('仅摘要' if p.get('fulltext') is False else '全文' if p.get('fulltext') else '范围未标注')
    return f'<span class="badge abs" title="{escape(p.get("translation_note") or "")}">{escape(value)}</span>'


def study_label(p):
    s = p.get('study') or {}
    if not s:
        return ''
    method = s.get('method','other')
    check(method in METHOD and s.get('strong',False) in (True,False), 'study 方法或实验控制强度无效')
    return '<span class="study-label">'+escape(' · '.join(str(x) for x in
        (LABEL[METHOD.index(method)],p.get('year'),s.get('species')) if x))+'</span> '


def arrange(report,papers):
    by_id = {p['id']:p for p in papers}
    access = {}
    def register(pid,value):
        if value is not None:
            check(pid not in access or access[pid]==value, f'{pid} 有冲突的数据说明')
            access[pid]=value
    for p in papers:
        register(p['id'],p.get('imaging_data'))
    groups = [g['items'] for g in report.get('catalog',[])]
    for group in groups:
        for it in group:
            register(it['ref_id'],it.get('imaging_data'))
    for pid,value in access.items():
        data_html(value)
        by_id[pid]['imaging_data']=value
    if report.get('reference_order') != 'ca1':
        return
    def priority(item):
        p = by_id[item['ref_id']]
        s = p.get('study') or {}
        check('method' in s and str(p.get('year','')).isdigit(), p['id']+' 缺少 study.method 或年份')
        study_label(p)
        species = {'小鼠':0,'大鼠':1}.get(s.get('species'),2)
        return (METHOD.index(s['method']),-int(p['year']),species,not s.get('strong',False))
    for rows in groups+[i['sources'] for i in report['conclusion']['items']]:
        rows.sort(key=priority)


def data_html(info,short=False):
    if info is None:
        return ''
    check(isinstance(info,dict) and info.get('kind') in KINDS,'imaging_data.kind 无效')
    kind=info['kind']
    desc=info.get('description')
    check(isinstance(desc,str) and desc.strip(),'imaging_data 缺说明')
    links=info.get('links',[])
    check(isinstance(links,list) and (links or kind in ('ask','none')),'数据下载或待核入口缺少来源')
    anchors=[]
    for link in links:
        check(isinstance(link,dict) and link.get('label'),'仓库链接缺标签')
        anchors.append(f'<a href="{url(link.get("url"))}" target="_blank" rel="noopener noreferrer">{escape(link["label"])} ↗</a>')
    ask=int(kind=='ask' or bool(info.get('request')))
    label=f'<span class="access-tag {kind}">{KINDS[kind]}</span>'
    return (f'<div class="{"access-line" if short else "access-info"}" data-level="{kind}" data-request="{ask}">'
            +label+('' if short else escape(desc)+' ')+''.join(anchors)+'</div>')


def script_data(value):
    return json.dumps(value,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')


def read_notes(raw):
    ids=ID.findall(raw)
    slots=NOTES.findall(raw)
    if not ids and not slots and 'id="report-notes-v1"' not in raw:
        check('id="ca1-notes-v1"' not in raw,'检测到定制报告，请使用原报告的专用构建流程')
        return uuid.uuid4().hex,{}
    check(len(ids)==len(slots)==1,'原笔记区损坏，停止覆盖')
    notes=json.loads(slots[0])
    check(isinstance(notes,dict) and all((k=='overview' or PAPER.fullmatch(k)) and isinstance(v,str)
          for k,v in notes.items()),'笔记结构无效，停止覆盖')
    return ids[0],notes


class Reader:
    def __init__(self,root,papers):
        self.index=root/'index.html'
        self.old=self.index.read_bytes() if self.index.is_file() else b''
        self.uid,self.notes=read_notes(self.old.decode('utf-8-sig'))
        self.names={}
        self.keys={}
        for p in papers:
            pid=p['id']
            check(PAPER.fullmatch(pid),f'报告文献须使用稳定的 ref- 编号，收到 {pid}')
            self.names[pid]=p.get('authors','').split(',')[0]+' · '+p['title']
            self.keys[pid]=str(p.get('doi') or p.get('pmid') or p['title']).strip().lower()
        old=re.search(r'<script type="application/json" id="paper-keys">([^<]*)</script>',self.old.decode('utf-8-sig'))
        previous=json.loads(old[1]) if old else {}
        for pid,key in previous.items():
            check(pid not in self.keys or self.keys[pid]==key,f'{pid} 对应文献发生变化，请为新文献分配新编号')
        self.keys={**previous,**self.keys}
        for pid in self.notes.keys()-self.names.keys()-{'overview'}:
            self.names[pid]=pid+'（已移出目录）'
        self.css=(ASSETS/'reader.css').read_text('utf8')
        self.js=(ASSETS/'reader.js').read_text('utf8')
        self.nav=(ASSETS/'catalog.js').read_text('utf8')

    def page(self,text,pid='overview'):
        meta=f'<meta name="reader-id" content="{self.uid}">'
        js=self.js
        if pid=='overview':
            for name,value in [('report-notes-v1',self.notes),('reader-titles',self.names),('paper-keys',self.keys)]:
                meta+=f'<script type="application/json" id="{name}">{script_data(value)}</script>\n'
            js=self.nav+'\n'+js
        text=text.replace('</head>',meta+'<style>'+self.css+'</style>\n</head>',1)
        return text.replace('</body>',f'<script data-note-target="{pid}">\n'+js+'\n</script>\n</body>',1)

    def write(self,text):
        content=self.page(text)
        check(read_notes(content)==(self.uid,self.notes),'重建后笔记不一致')
        with tempfile.NamedTemporaryFile(dir=self.index.parent,delete=False) as f:
            f.write(content.encode('utf8'))
        try:
            check((self.index.read_bytes() if self.index.exists() else b'')==self.old,'构建期间原文件已更新，请重新构建')
            os.replace(f.name,self.index)
        finally:
            Path(f.name).unlink(missing_ok=True)

