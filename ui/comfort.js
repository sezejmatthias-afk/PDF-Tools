const families5=[
 ['editpdf','signpdf','read','form','link','crop','redact'],
 ['mark','unmark'],['officepdf','offimg'],['trans','audio'],['dedup','visualdup'],['snap','chalk'],['record','mic']
]
const byFamily=id=>families5.find(group=>group.includes(id))||[id]
const subNames={editpdf:'综合编辑',signpdf:'签名',read:'批注',form:'表单',link:'书签与链接',crop:'裁剪',redact:'脱敏',unmark:'移除水印',mark:'添加水印',officepdf:'转 PDF',offimg:'转图片',trans:'格式转换',audio:'提取音频',dedup:'文件和音频',visualdup:'相似图片',snap:'截图标注',chalk:'白板与导图',record:'录屏',mic:'录音'}
const familyTitles={editpdf:'编辑与签名',mark:'PDF 水印',officepdf:'Office 导出',trans:'音视频转换',dedup:'重复文件检查',snap:'截图与画板',record:'录屏与录音'}
let localFilter5='',lastCat5='',catMemory5=null,sort5='given',topList5=0
function drawTools5(){
 const groups=vals(cats),g=cats[view]
 if(lastCat5!==view){lastCat5=view;localFilter5=''}
 main.innerHTML=`<div class="between wrap pageHead quickHead"><div><h1>${g?g.n:'全部工具'} <small id="taskCount"></small></h1><p>${g?e(g.d):'按用途查找，也可以输入以前用过的功能名称。'}</p></div>${btn('origin','CleverPDF','按原工具查找','layers')}</div>
 <div class="between wrap toolFilter5">${switcher([['all','全部'],['pin','常用'],['batch','批量处理'],['desktop','桌面操作']],filter,'filter')}<label class="inlineSearch5 flex">${svg('search',18)}<input type="search" id="search5" placeholder="搜索名称、格式或操作" value="${e(localFilter5)}" aria-label="查找当前分类中的工具"></label></div><div class="catlist" id="toolList5"></div>`
 const find=$('#search5')
 function show(){
  localFilter5=find.value
  const q=localFilter5.trim(),matches=q?lookupOrigin(q):vals(tools)
  let items=matches.filter(t=>(!g||t.cat===g.id)&&(filter==='all'||filter==='pin'&&pins.includes(t.id)||filter==='batch'&&!t.desktop&&!t.max||filter==='desktop'&&t.desktop))
  const entries=items.map(t=>t.id),paired=new Set(),organized=[]
  for(const id of entries){
   if(paired.has(id))continue
   const variants=q||filter==='pin'?[id]:byFamily(id).filter(k=>entries.includes(k))
   variants.forEach(k=>paired.add(k))
   organized.push(variants)
  }
  const card=ids=>{
   const id=ids[0],t=tools[id],multi=ids.length>1,alias=q&&exactAlias(q,id)
   const text=multi?familyTitles[id]||t.n:t.n
   if(multi&&id==='editpdf'&&ids.length>2)return `<div class="tool editStack5"><button class="flex eTitle5" ${act('tool',id)}>${fileMark(id,38)}<span><b>编辑 PDF</b><small>文字、图片、画笔和形状</small></span></button><div class="flex wrap">${ids.slice(1).map(k=>`<button class="combo5" ${act('tool',k)} title="${e(tools[k].tag)}">${svg(tools[k].ic,16)}${subNames[k]}</button>`).join('')}</div>${pinButton(id)}</div>`
   return `<div class="tool ${multi?'pair5':''}"><${multi?'div':'button'} class="toolMain" ${multi?'':autoHit(t,q)}><div class="flex">${fileMark(id,36)}<b>${e(text)}</b></div>${multi?'':`<p>${e(alias?alias.n+' · '+(alias.desc||Object.values(alias.op).join(' ')||t.tag):t.tag)}</p>`}</${multi?'div':'button'}>${multi?`<div class="multi5 flex">${ids.map(k=>`<button ${act('tool',k)} title="${e(tools[k].tag)}">${e(subNames[k]||tools[k].n)}</button>`).join('')}</div>`:''}${pinButton(id)}</div>`
  }
  $('#taskCount').textContent=items.length+' 项'+(items.length>organized.length?' · '+organized.length+' 个入口':'')
  $('#toolList5').innerHTML=groups.map(c=>{
   const here=organized.filter(x=>tools[x[0]].cat===c.id)
   if(!here.length)return ''
   const long=here.filter(x=>x.length>2&&x[0]==='editpdf'),norm=here.filter(x=>x.length<=2||x[0]!=='editpdf')
   return `<section>${g?'':sectionHead(c.n,jump('go',c.id,'进入分类','chevron-right'))}${long.map(card).join('')}<div class="toolgrid">${norm.map(card).join('')}</div></section>`
  }).join('')||empty('没有符合条件的工具',btn('clear5','','显示全部','rotate-ccw'))
 }
 find.oninput=show
 find.onkeydown=ev=>{if(!ev.isComposing&&ev.key==='Enter')$('#toolList5 button.toolMain,#toolList5 .multi5 button,#toolList5 .eTitle5')?.click()}
 show()
}
function enterFromList5(){
 if(!$('#toolList5'))return
 catMemory5={view,filter,q:localFilter5,y:window.scrollY}
}
function back5(){
 if(catMemory5&&catMemory5.view===prev){
  const m=catMemory5;catMemory5=null;filter=m.filter;lastCat5=m.view;localFilter5=m.q;go(m.view,true);window.scrollTo(0,m.y)
 }else go(prev==='work'?'home':prev)
}
function keepWork5(){
 if(view!=='work'||!w||desk||scanHub||keptWork||!w.files?.length)return
 keptWork={...w,op:{...w.op},familyOps:{}}
 for(const f of tools[w.id].opts)if(f.t==='password')keptWork.op[f.k]=''
 keepPrev=prev
}
function armStudio5(t){
 const group=byFamily(t.id)
 if(group.length>1){
  const tray=document.createElement('div');tray.className='subTools5 flex wrap'
  tray.innerHTML=group.map(k=>`<button class="${k===t.id?'chosen':''}" ${act('relative5',k)} aria-pressed="${k===t.id}" title="${e(tools[k].tag)}">${svg(tools[k].ic,15)}${e(subNames[k])}</button>`).join('')
  $('.pageHead').after(tray)
 }
 const pane=$('.setting'),status=$('#hint'),start=$('.setting [data-a=preview]')
 if(pane&&status&&start){
  const run=document.createElement('div');run.className='doRow5'
  start.before(run);run.append(status,start);start.title='Ctrl + Enter'
 }
 if(w.files.length===1&&imageKind(w.files[0])&&!['ocr','invoice','editpdf','signpdf'].includes(t.id)&&$('.fList')){
  const owner=w,f=owner.files[0],place=document.createElement('div');place.className='quickPreview5'
  $('.fList').after(place)
  const previewPage=async page=>{
   let r
   try{r=await ask('image',{path:f.path,page,password:owner.op.password||'',small:false})}catch{place.remove();return}
   if(w!==owner||!place.isConnected)return
   place.innerHTML=`<button class="quickImg5" ${act('see','0,'+page)} title="放大预览"><img src="${r.url}" alt="选中文件的内容"></button><div class="between"><div class="flex">${r.pages>1?ib('qPrev5','','chevron-left','上一页',page<=0)+`<span>${page+1} / ${r.pages} 页</span>`+ib('qNext5','','chevron-right','下一页',page>=r.pages-1):'原图预览'}</div>${jump('see','0,'+page,'放大查看','zoom-in')}</div>`
   const left=$('[data-a=qPrev5]'),right=$('[data-a=qNext5]')
   if(left)left.onclick=()=>previewPage(page-1)
   if(right)right.onclick=()=>previewPage(page+1)
  }
  previewPage(0)
 }
}
function relativeTool5(id){
 if(id===w.id)return
 const incoming=tools[id],files=w.files
 if(files.length&&!relevant(incoming,files)){note('文件数量或格式不兼容。先移除多余文件，再切换。');return}
 const memo=w.familyOps||{},op={...w.op}
 for(const f of tools[w.id].opts)if(f.t==='password')delete op[f.k]
 memo[w.id]=op
 const shared={...memo[id]}
 if(incoming.opts.some(f=>f.k==='password')&&w.op.password)shared.password=w.op.password
 startTool(id,files.slice(),shared,w.out)
 w.familyOps=memo
}
function historySearch5(){

 const line=document.createElement('label');line.className='inlineSearch5 flex'
 line.innerHTML=svg('search',17)+'<input type="search" aria-label="查找历史" id="past5" placeholder="搜索任务或文件名">'
 const tabs=$('.tabs'),shell=document.createElement('div');shell.className='between wrap historyTools5'
 tabs.before(shell);shell.append(tabs,line)
 $('#past5').value=historyText5;$('#past5').oninput=()=>{historyText5=$('#past5').value;showJobs()}
}
let historyText5=''
const historyMatch5=j=>{
 const q=$('#past5')?.value.trim().toLowerCase()
 return !q||[j.title,j.first,j.at,j.source,j.matches].join(' ').toLowerCase().includes(q)
}
