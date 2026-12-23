;(()=>{
// Client for double-clicked reports. Keep pending edits separate from the last verified disk version.
function localBook(initial,main,baseURL,fileMode){
 const uid=document.querySelector('meta[name="reader-id"]').content
 const prefix='literature.v1:'+uid+':'+baseURL+':',cache=prefix+'snapshot',pending=prefix+'edits'
 const rw={mode:'readwrite'}
 let handle=null,authorized=false,warning='',conflict='',storage=true,db=null
 const read=k=>JSON.parse(localStorage.getItem(k)||'{}')
 let disk=initial
 try{
  if(main)localStorage.setItem(cache,JSON.stringify(initial))
  else disk=read(cache)
 }catch{storage=false}
 function edits(){return storage?read(pending):{}}
 function visible(){
  const view={...(storage?read(cache):disk)}
  for(const [id,t]of Object.entries(edits())){
   if(t.value)view[id]=t.value;else delete view[id]
  }
  return view
 }
 function snapshot(data){
  disk=data
  if(storage)try{localStorage.setItem(cache,JSON.stringify(data))}catch{warning='浏览器存储空间不足。'}
 }
 function setPending(changes){
  if(!Object.keys(changes).length)localStorage.removeItem(pending)
  else localStorage.setItem(pending,JSON.stringify(changes))
 }
 function stage(id,text,previous){
  if(!storage)return
  const changes=edits(),saved=read(cache)
  const current=changes[id]?.value??saved[id]??''
  if(current!==previous&&current!==text)throw Error('另一页改过这条笔记。请复制当前文字，刷新后再合并。')
  const old=changes[id]?.old??saved[id]??''
  changes[id]={old,value:text}
  setPending(changes)
 }
 function info(){
  const n=Object.keys(edits()).length
  const button=handle?'恢复写入授权':'连接原报告'
  let status=authorized?'已连接 index.html · 停笔后自动写入原文件':'笔记自动保存在此浏览器'
  if(!storage&&!authorized)status='当前浏览器无法保存本地草稿，请先连接原报告。'
  if(n)status='已存到此浏览器 · '+n+' 条待写入 index.html'
  if(!authorized&&fileMode)status+=handle?'。点击恢复授权即可继续写回。':'。选择本报告的 index.html 后可自动写回。'
  if(!fileMode)status+='。请用桌面版 Edge 或 Chrome 打开以连接原文件。'
  return {status:warning?warning+' '+status:status,button,linked:authorized,canEdit:storage||authorized,warning,conflict,n}
 }
 function openDB(){
  return new Promise(resolve=>{
   try{
    const req=indexedDB.open('literature-report-handles',1)
    req.onupgradeneeded=()=>req.result.createObjectStore('files')
    req.onerror=req.onblocked=()=>resolve(null)
    req.onsuccess=()=>{
     db=req.result
     const q=db.transaction('files').objectStore('files').get(baseURL)
     q.onsuccess=()=>resolve(q.result);q.onerror=()=>resolve(null)
    }
   }catch{resolve(null)}
  })
 }
 async function source(h){
  const raw=await (await h.getFile()).text()
  const slot=/<script type="application\/json" id="report-notes-v1">([^<]*)<\/script>/
  const m=raw.match(slot)
  if(h.name.toLowerCase()!=='index.html'||!m||!raw.includes('<meta name="reader-id" content="'+uid+'">')||!raw.includes('<script data-note-target="overview">'))throw Error('文件不匹配，请选择这份报告的 index.html。')
  return {raw,slot,data:JSON.parse(m[1])}
 }
 async function commit(fallback){
  if(!authorized)return visible()
  const h=handle
  const {raw,slot,data}=await source(h)
  const queue=storage?edits():fallback||{},done=[]
  conflict='';warning=''
  for(const [id,{value,old}] of Object.entries(queue)){
   if(!/^(overview|ref-[A-Za-z0-9_-]+)$/.test(id)||typeof value!=='string')throw Error('笔记格式有误，未写入。')
   const v=data[id]||''
   if(v!==old&&v!==value){
    if(!conflict)conflict=id
    continue
   }
   if(value)data[id]=value;else delete data[id]
   done.push(id)
  }
  if(conflict)warning='原文件中有另一版本，未覆盖。'
  if(done.length){
   const text=raw.replace(slot,()=>'<script type="application/json" id="report-notes-v1">'+JSON.stringify(data).replace(/</g,'\\u003c')+'<\/script>')
   if(text!==raw){
    const out=await h.createWritable()
    try{
     if(await (await h.getFile()).text()!==raw)throw Error('文件发生变化，稍后再试。')
     await out.write(text)
     await out.close()
    }catch(e){await out.abort().catch(()=>{});throw e}
    if(await (await h.getFile()).text()!==text)throw Error('未能确认写入，请重试。')
   }
  }
  snapshot(data)
  if(storage&&done.length){
   const now=edits()
   for(const id of done){
    if(!now[id])continue
    if(now[id].value===queue[id].value)delete now[id]
    else now[id].old=queue[id].value
   }
   setPending(now)
  }
  if(!storage&&conflict)throw Error(warning)
  return visible()
 }
 const locked=fn=>navigator.locks?navigator.locks.request(prefix,fn):fn()
 async function sync(fallback){
  try{return await locked(()=>commit(fallback))}
  catch(e){
   if(e.name==='NotFoundError')handle=null
   if(e.name==='NotAllowedError'||e.name==='NotFoundError'||e.name==='SecurityError')authorized=false
   warning=e.name==='Error'?e.message:'暂时未写入原文件。'
   if(!storage)throw e
   return visible()
  }
 }
 async function start(){
  if(!fileMode)return visible()
  handle=await openDB()
  if(handle)try{
   authorized=await handle.queryPermission(rw)==='granted'
   if(authorized)return await sync()
  }catch{handle=null;authorized=false}
  return visible()
 }
 async function connect(reselect=false){
  try{
   let h=handle
   if(!h||reselect)[h]=await window.showOpenFilePicker({multiple:false,types:[{description:'选择本报告 index.html',accept:{'text/html':['.html']}}]})
   if(h.name.toLowerCase()!=='index.html')throw Error('请选择原报告 index.html。')
   if(await h.requestPermission(rw)!=='granted')throw Error('尚未获得写入权限。')
   await source(h)
   handle=h;authorized=true;warning=''
   if(db)try{db.transaction('files','readwrite').objectStore('files').put(h,baseURL)}catch{}
   return await sync()
  }catch(e){
   warning=e.name==='AbortError'?'已取消选择。':e.name==='Error'?e.message:'未能连接文件，请检查浏览器写入权限。'
   return visible()
  }
 }
 async function merge(){
  const id=conflict,queue=edits()
  if(!id||!queue[id])return visible()
  const saved=read(cache)[id]||''
  queue[id]={old:saved,value:[saved,queue[id].value].filter(Boolean).join('\n\n')}
  setPending(queue)
  return sync()
 }
 return {stage,info,visible,connect,sync,merge,start,cache,pending}
}

const target=document.currentScript.dataset.noteTarget,main=target==='overview'
const $=s=>document.querySelector(s),all=s=>Array.from(document.querySelectorAll(s))
const elem=(tag,cls,text='')=>{const e=document.createElement(tag);e.className=cls;e.textContent=text;return e}
const button=(text,fn)=>{const b=elem('button','note-btn',text);b.type='button';b.onclick=fn;return b}

const fileMode=location.protocol==='file:'&&!!window.showOpenFilePicker
const baseURL=new URL(main?'index.html':'../index.html',location.href).href
const titles={overview:'总体阅读结论'},triggers=new Map(),previews=new Map()
let notes=JSON.parse($('#report-notes-v1')?.textContent||'{}')
const book=localBook(notes,main,baseURL,fileMode)
if(book)notes=book.visible()
let hint,connectMain,mergeMain,activeValue='',ready
let key=target,timer,job,dirty=false,loadState=0,renderList=()=>{}
const pane=elem('aside','reader-pad')
pane.hidden=true;pane.setAttribute('aria-label','我的阅读笔记')
const head=elem('div','pad-head'),title=elem('strong','pad-title'),area=elem('textarea','pad-area')
const status=elem('div','pad-status'),action=elem('div','pad-action')
status.setAttribute('role','status')
const message=(s,error=false)=>{status.textContent=s;status.classList.toggle('error',error)}
const close=button('×',async()=>{if(await flush()){pane.hidden=true}})
close.setAttribute('aria-label','关闭笔记')
head.append(elem('b','','阅读笔记'),close)
area.placeholder='写下自己的结论、证据或疑问…'
area.setAttribute('aria-label','阅读笔记内容');area.maxLength=100000
pane.append(head,title,area,action,status);document.body.append(pane)
async function connect(reselect=false,merge=false){
 if(dirty&&!(await flush()))return
 const revision=++loadState
 const data=merge?await book.merge():await book.connect(reselect)
 if(revision!==loadState||dirty)return
 notes=data;refresh()
 if(!pane.hidden)editor()
}
const picker=button('连接原报告',()=>connect())
const retry=button('重试写入',()=>dirty?flush():sync())
const mergeBtn=button('合并两版',()=>connect(false,true))
action.append(picker,retry,mergeBtn)
function fileStatus(){
 
 const i=book.info()
 picker.hidden=!fileMode||i.linked;picker.textContent=i.button
 retry.hidden=!i.linked||!i.warning||!!i.conflict
 mergeBtn.hidden=!i.conflict
 mergeBtn.textContent='合并两版 '+i.conflict
 if(hint){
  hint.textContent=i.status+' 写入后分享报告也会包含笔记。'
  connectMain.hidden=picker.hidden;connectMain.textContent=i.button
  mergeMain.hidden=mergeBtn.hidden;mergeMain.textContent=mergeBtn.textContent
 }
}
async function storeNote(k,value,old){
 return book.sync({[k]:{value,old}})
}
function editor(){
 activeValue=area.value=notes[key]||''
 title.textContent=titles[key]||key;title.title=title.textContent
 area.readOnly=!book.info().canEdit
 retry.hidden=true
 fileStatus()
 message(book?book.info().status:'请在本地打开报告。',!!book?.info().warning)
}
function refresh(){
 fileStatus()
 for(const [id,btns] of triggers)for(const b of btns){
  b.textContent=notes[id]?'笔记 ●':'笔记'
  b.classList.toggle('has-note',!!notes[id]);b.title=notes[id]||'写阅读笔记'
 }
 for(const [p,id]of previews){p.textContent=notes[id]||'';p.hidden=!notes[id]}
 renderList()
}
async function sync(){
 if(dirty||job)return
 const tick=++loadState
 try{
  if(ready)await ready
  const data=await book.sync()
  if(data&&tick===loadState&&!dirty&&!job){
   const changed=(data[key]||'')!==(notes[key]||'')
   notes=data;refresh()
   if(!pane.hidden&&(changed||area.readOnly||book))editor()
  }
 }catch{if(!pane.hidden)message('暂时无法连接原报告。',true)}
}
async function flush(){
 clearTimeout(timer)
 if(job)return job
 if(!dirty)return true
 job=(async()=>{
  try{
   while(dirty){
    const value=area.value,old=notes[key]||''
    if(book&&value!==activeValue){book.stage(key,value,activeValue);activeValue=value}
    message('正在写入…')
    notes=await storeNote(key,value,old)
    dirty=value!==area.value;refresh()
   }
   if(book&&(!book.info().linked||book.info().n||book.info().warning))message(book.info().status,!!book.info().warning)
   else {message('已自动保存到 index.html');retry.hidden=true}
   return true
  }catch(e){
   message('未保存。'+(e.name==='Error'?e.message:'请复制当前笔记并检查浏览器存储权限。'),true)
   retry.hidden=false
   return false
  }finally{job=null}
 })()
 return job
}
area.addEventListener('input',()=>{
 ++loadState;dirty=true;message('等待自动保存…')
 if(book)try{book.stage(key,area.value,activeValue);activeValue=area.value}catch{message('暂未保存，正在重试。',true)}
 clearTimeout(timer);timer=setTimeout(flush,400)
})
area.addEventListener('blur',flush)
window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue=''}})
document.addEventListener('visibilitychange',()=>{if(document.hidden)flush();else sync()})
async function show(id){
 if(key!==id&&!(await flush()))return
 if(key!==id||pane.hidden){key=id;editor()}
 pane.hidden=false;clamp();area.focus({preventScroll:true})
 if(!dirty)sync()
}
function trigger(id,host){
 const b=button('笔记',()=>pane.hidden||key!==id?show(id):close.click())
 b.dataset.paper=id
 if(!triggers.has(id))triggers.set(id,[])
 triggers.get(id).push(b);host.append(b);return b
}
function clamp(){
 if(pane.hidden)return
 const r=pane.getBoundingClientRect()
 pane.style.left=Math.max(6,Math.min(r.left,innerWidth-r.width-6))+'px'
 pane.style.top=Math.max(6,Math.min(r.top,innerHeight-r.height-6))+'px'
 pane.style.right='auto'
}
let drag
head.onpointerdown=e=>{
 if(e.target.closest('button'))return
 const r=pane.getBoundingClientRect();drag=[e.clientX-r.left,e.clientY-r.top]
 head.setPointerCapture(e.pointerId)
}
head.onpointermove=e=>{
 if(!drag)return
 pane.style.left=(e.clientX-drag[0])+'px';pane.style.top=(e.clientY-drag[1])+'px';clamp()
}
head.onlostpointercapture=()=>{drag=null}
window.addEventListener('resize',clamp)
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!pane.hidden&&!e.isComposing)close.click()})
const idOf=a=>a.getAttribute('href').match(/ref-[A-Za-z0-9_-]+/)?.[0]
function initMain(){
 Object.assign(titles,JSON.parse($('#reader-titles').textContent))
 const box=elem('details','notebook'),summary=elem('summary',''),list=elem('div','note-list'),bar=elem('div','note-bar')
 const find=elem('input','note-find')
 find.type='search';find.placeholder='搜索笔记、作者或题名';find.setAttribute('aria-label',find.placeholder)
 bar.append(button('写总体结论',()=>show('overview')),find)
 hint=elem('small','reader-info','笔记自动写入原 index.html。分享时会包含笔记。')
 connectMain=button('连接原报告',()=>connect());mergeMain=button('合并两版',()=>connect(false,true))
 connectMain.hidden=mergeMain.hidden=true
 const info=elem('div','note-storage')
 info.append(hint,connectMain,mergeMain)
 box.id='notebook';box.append(summary,info,bar,list);$('nav.toc').after(box)
 const nav=elem('a','','我的笔记');nav.href='#notebook';nav.onclick=()=>{box.open=true}
 $('nav.toc select').before(nav)
 for(const row of all('table.catalog tbody tr')){
  const id=idOf(row.querySelector('a.loc'))
  titles[id]=row.querySelector('.au').textContent.split(',')[0]+' · '+row.querySelector('.ti b').textContent
  trigger(id,row.querySelector('.links'))
  const preview=elem('div','note-preview');previews.set(preview,id)
  preview.onclick=()=>show(id);row.querySelector('.ti').append(preview)
 }
 for(const row of all('.conclusion-source'))trigger(idOf(row.querySelector('a.loc')),row.querySelector('.source-links'))
 renderList=()=>{
  const keys=Object.keys(titles).filter(k=>notes[k])
  summary.textContent='我的阅读笔记 · '+keys.length+' 条'
  const q=find.value.trim().toLowerCase()
  list.replaceChildren()
  for(const id of keys){
   if(!(titles[id]+' '+notes[id]).toLowerCase().includes(q))continue
   const item=elem('div','entry'),edit=button('编辑',()=>show(id))
   item.append(edit,elem('strong','',titles[id]),elem('div','note-content',notes[id]))
   if(id!=='overview'&&!titles[id].endsWith('（已移出目录）')){
    const link=elem('a','loc','打开文献 →');link.href='refs/'+id+'.html';item.append(link)
   }
   list.append(item)
  }
  if(!list.children.length)list.append(elem('small','',q?'没有匹配的笔记。':'点文献旁的“笔记”记录单篇结论，也可以写总体结论。'))
 }
 find.oninput=renderList
 const navSearch=$('nav input'),coverage=$('nav select[aria-label="按译文范围筛选"]'),access=$('#access-select')
 function restore(){
  const state=history.state?.reader
  if(!state)return
  navSearch.value=state.search;coverage.value=state.coverage;access.value=state.access
  box.open=state.open;find.value=state.q;renderList();window.applyCatalogFilter()
  if(state.pad)show(state.pad)
  const place=()=>{
   const link=all('a[href^="refs/"]').filter(a=>a.getAttribute('href')===state.href&&a.closest(state.zone))[state.ordinal]
   const y=link&&link.getClientRects().length?scrollY+link.getBoundingClientRect().top-state.offset:state.y
   window.scrollTo(0,y)
  }
  place();requestAnimationFrame(()=>{place();requestAnimationFrame(place)})
 }
 window.addEventListener('pageshow',async()=>{await sync();restore()})
 document.addEventListener('click',async e=>{
  const a=e.target.closest('a[href^="refs/"]')
  if(!a||e.button||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey||e.defaultPrevented)return
  e.preventDefault()
  const href=a.getAttribute('href'),zone=a.closest('.notebook')?'.notebook':a.closest('.conclusion-source')?'.conclusion-source':a.closest('table.catalog')?'table.catalog':'body'
  const ordinal=all('a[href^="refs/"]').filter(l=>l.getAttribute('href')===href&&l.closest(zone)).indexOf(a)
  const state={search:navSearch.value,coverage:coverage.value,access:access.value,open:box.open,q:find.value,
   y:scrollY,href,zone,ordinal,offset:a.getBoundingClientRect().top,pad:pane.hidden?null:key}
  if(!(await flush()))return
  history.replaceState({...history.state,reader:state},'')
  const to=new URL(href,location.href);to.searchParams.set('from','review')
  location.assign(to)
 })
}
function initPaper(){
 titles[target]=$('.bar h1').textContent
 const b=trigger(target,$('.bar'));b.id='paper-note'
 $('.bar .back').addEventListener('click',async e=>{
  if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return
  e.preventDefault()
  if(!(await flush()))return
  if(new URLSearchParams(location.search).get('from')==='review'&&history.length>1)history.back()
  else location.assign('../index.html')
 })
}
document.addEventListener('DOMContentLoaded',async()=>{
 if(main)initMain();else initPaper()
 refresh()
 if(book){
  ready=book.start()
  await sync()
  window.addEventListener('storage',e=>{
   if(e.key===book.pending||e.key===book.cache)sync()
  })
 }
})
})()

