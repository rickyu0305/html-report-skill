document.addEventListener('DOMContentLoaded',()=>{
 const toc=document.querySelector('nav.toc')
 const rows=[...document.querySelectorAll('table.catalog tbody tr')]
 const menu=(label,items)=>{
  const el=document.createElement('select')
  el.setAttribute('aria-label',label)
  for(const [v,t]of items)el.add(new Option(t,v))
  return el
 }
 const jump=menu('章节与结论跳转',[['','跳转到章节或结论']])
 const chapters=[...document.querySelectorAll('h3.cat')]
 chapters.forEach((h,i)=>{h.id='section-'+i;jump.add(new Option(h.textContent,h.id))})
 for(const art of document.querySelectorAll('article.conclusion-item'))jump.add(new Option(art.querySelector('.conclusion-text').textContent,art.id))
 const find=document.createElement('input'),clear=document.createElement('button'),count=document.createElement('small')
 find.type='search';find.placeholder='检索作者、年份、主题或算法';find.setAttribute('aria-label',find.placeholder)
 const scope=row=>row.querySelector('.badge.abs')?.textContent||''
 const coverage=menu('按译文范围筛选',[['','所有译文范围'],...[...new Set(rows.map(scope).filter(Boolean))].map(t=>[t,t])])
 const data=menu('按数据可用性筛选',[['','所有数据状态'],['ca','已核查数据'],['original','原始视频及样例'],['pixels','全部逐帧影像'],['frames','其他帧序列'],['data','处理数据'],['login','原片链接待核'],['ask','可向作者申请'],['level','数据层级待核'],['none','未核实公开数据']])
 data.id='access-select'
 clear.textContent='重置'
 toc.append(jump,find,coverage,data,count,clear)
 if(!rows.length)for(const e of [find,coverage,count,clear])e.hidden=true
 data.hidden=!rows.some(r=>r.querySelector('.access-info'))
 const entries=rows.map(r=>[r,r.textContent.toLowerCase().replace(/\s/g,''),r.querySelector('.access-info')?.dataset])
 function filter(){
  const terms=find.value.toLowerCase().trim().split(/\s+/),v=data.value
  let n=0
  for(const [r,t,d]of entries){
   const match=!v||d&&(v==='ca'||(v==='pixels'?['raw','part','frames'].includes(d.level):v==='original'?['raw','part'].includes(d.level):v==='ask'?d.request==='1':d.level===v))
   r.hidden=!(match&&terms.every(w=>t.includes(w))&&(!coverage.value||scope(r)===coverage.value))
   if(!r.hidden)n++
  }
  for(const h of chapters){
   const desc=h.nextElementSibling.matches('.cat-desc')?h.nextElementSibling:null
   const table=(desc||h).nextElementSibling
   h.hidden=table.hidden=!table.querySelector('tbody tr:not([hidden])')
   if(desc)desc.hidden=h.hidden
  }
  count.textContent=n+' / '+rows.length+' 条'
 }
 const reset=()=>{find.value=coverage.value=data.value='';filter()}
 for(const e of [find,coverage,data])e.oninput=()=>{filter();document.getElementById('catalog')?.scrollIntoView()}
 clear.onclick=reset
 jump.onchange=()=>{if(jump.value){reset();location.hash=jump.value;document.getElementById(jump.value).scrollIntoView();jump.selectedIndex=0}}
 window.applyCatalogFilter=filter
 filter()
})
