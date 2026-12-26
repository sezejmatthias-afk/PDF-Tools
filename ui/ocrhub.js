let scanHub=null,captureWaiting=false
const ox=(cmd,label,icon='',css='min')=>btn('scanOp',cmd,label,icon,css)
const oi=(cmd,icon,title,off=false)=>ib('scanOp',cmd,icon,title,off)
const shotOptions=()=>scanHub?.op||(w?.id==='ocr'&&view==='work'?w.op:Object.fromEntries(tools.ocr.opts.map(f=>[f.k,f.d])))
const ownOptions=()=>{const o=shotOptions();return {engine:o.engine,languages:o.languages,reading:o.reading}}
const activeEntry=()=>scanHub?.list[scanHub.active]
const oPage=()=>{const t=activeEntry();return t?.pages?.[t.pg||0]}
const scanData=(t)=>t.shot?{shot:t.shot}:{key:t.key,i:t.i,password:t.password||''}
function quickPanel(){
 return `<div class="quickCapture"><div class="flex">${iconCol('scan-text','#0b9281',38)}<div class="lineTxt"><b>快速取字</b><small>截图或粘贴，识别后直接校对</small></div></div><div class="flex wrap">${ox('capture','截图识别','scan-line','primary')}${ox('paste','粘贴图片','clipboard-paste')}</div></div>`
}
function quickExtras(){
 return `<details class="outside"><summary>更多选项</summary><div class="flex wrap">${btn('native','snap','系统截图与标注','external-link','min')}${comp.umi?btn('native','umi','Umi-OCR 原生窗口','external-link','min'):''}</div></details>`
}
async function startShot(){
 if(captureWaiting||desk||$('#manualHost[open]'))return
 if(modal.open)dismiss()
 menu(false);captureWaiting=true
 try{await ask('ocrGrab',{options:ownOptions()})}catch(ex){captureWaiting=false;throw ex}
}
async function pasteOCR(){
 const res=await ask('ocrPaste',{options:ownOptions()})
 if(res.files?.length){
  if(scanHub)await addBatchView(res.files)
  else if(view==='work'&&w?.id==='ocr')await add(res.files)
  else{const r=await ask('meta',{files:res.files,id:'ocr'});if(r.files.length)startTool('ocr',r.files);else note('请粘贴图片或 PDF。')}
 }
}
async function receiveOCR(m){
 if(m.action==='ocrHotkey'){
  if(!modal.open&&!desk&&!$('#manualHost[open]'))await startShot()
  return
 }
 captureWaiting=false
 if(m.action==='ocrCancel')return
 if(m.action==='ocrError')return warn(m.text)
 if(m.action==='ocrAdded'){
  if(!scanHub)makeHub()
  const h=scanHub
  let entry={name:m.name,shot:m.id,state:'waiting',pg:0,changes:{}}
  h.list.push(entry);await selectScan(h.list.length-1);return
 }
 if(m.action==='ocrUpdate'&&scanHub){
  const t=scanHub.list.find(x=>x.shot===m.id);if(!t)return
  Object.assign(t,{state:m.state,engine:m.engine,error:m.error})
  scanList()
  if(t===activeEntry())await selectScan(scanHub.active)
 }
}
function makeHub(jobKey=''){
 if(scanHub)return
 const options={...shotOptions()}
 dismiss();menu(false)
 scanHub={list:[],active:-1,token:0,initialJob:jobKey,op:options,out:(view==='work'&&w?.id==='ocr'?w.out:opts.out)||'',zoom:1,job:null,dirty:false,polling:false,epoch:0}
 clearTimeout(refreshHandle);rev++
 let el=document.createElement('section');el.id='ocrHub';el.setAttribute('aria-label','文字识别与校对')
 el.innerHTML=`<div class="hubHead between">
 <div class="flex">${ox('exit','返回','arrow-left')}<span class="deskdivider"></span><div class="lineTxt"><b class="cut">文字识别与校对</b><small class="cut" id="hubEngine">本机识别</small></div></div>
 <div class="flex hubActions">${ox('capture','截图识别','scan-line','min soft')}${ox('paste','粘贴','clipboard-paste')}${ox('files','添加文件','plus')}${oi('folder','folder-open','添加文件夹')}${oi('settings','settings-2','识别选项')}${oi('help','circle-help','使用教程 · F1')}${ox('save','另存校对稿','save','primary')}</div></div>
 <div id="ocrWork"><div id="ocrQueue"><div class="between queueTop"><b>识别列表</b><span id="queueN"></span></div><div id="inputRows"></div><div id="queueEnd"></div></div>
 <section class="scanSource"><div class="between panelHead"><b id="ocrName" class="cut"></b><div class="flex" id="sourceActions"></div></div>
 <div id="ocrStage"><div id="photoSurface"><img id="sourcePic" alt="识别原图" draggable="false" hidden><div id="scanMap"></div></div><div id="sourceNotice"></div></div>
 <div class="scanNav flex" id="sourceTabs"></div></section>
 <section class="scanText"><div class="between panelHead"><div class="flex"><b>识别文字</b><span id="charN"></span></div><div class="flex">${oi('find','search','查找和替换 · Ctrl + F')}${oi('resetPage','rotate-ccw','重置本页修改')}${ox('copy','复制本页','copy','min soft')}</div></div>
 <div id="scanSearch" hidden><div class="flex"><input placeholder="查找当前文件" aria-label="查找" id="scanFind">${oi('nextMatch','arrow-down','下一个匹配')}${oi('hideSearch','x','关闭查找')}</div>
 <div class="flex"><input id="scanReplace" placeholder="替换为" aria-label="替换为">${ox('replace','替换全部')}</div></div>
 <div class="between" id="proofStats"></div><div id="proofLines"></div>
 <div class="scanNav between" id="scanFooter"></div></section></div>
 <div class="hubBottom between"><div id="hubStatus" class="flex"></div><div class="flex">${ox('copyAll','复制全部','copy')}${ox('exportAll','批量另存','files')}</div></div>`
 document.body.appendChild(el);$('#canvas').inert=true;$('aside').inert=true;document.body.classList.add('inDesk')
 el.addEventListener('input',ev=>{
  const f=ev.target
  if(f.dataset.row!=null){
   const t=activeEntry(),i=Number(f.dataset.row);setCorrection(t,t.pg,i,f.value)
   fitOCRLine(f);setScanDirty();updateCount();listFlags()
  }
  if(f.id==='scanFind')scanHub.searchPos=-1
 })
 el.addEventListener('focusin',ev=>{if(ev.target.dataset.row!=null)focusScanRow(+ev.target.dataset.row,false)})
 el.addEventListener('keydown',ev=>{
  if(ev.key==='Enter'&&ev.target.id==='scanFind'){ev.preventDefault();findMatch()}
 })
 $('#sourcePic').onload=()=>{sizeSource();centerSource()}
 scanHub.resize=new ResizeObserver(()=>requestAnimationFrame(()=>{sizeSource();$$('#proofLines textarea').forEach(fitOCRLine)}))
 scanHub.resize.observe($('#ocrStage'))
 scanHub.timer=setInterval(()=>refreshScan().catch(err=>warn(err.message)),950)
}
async function openReview(key,i=0,origin='',password=''){
 if(!scanHub)makeHub(origin)
 const h=scanHub;h.key=key;h.job=null
 const target=h.list.length+Math.max(0,i)
 const j=await ask('status',{key})
 if(scanHub!==h)return
 h.job=j;h.op={...h.op,...j.opt,password:''}
 j.units.forEach((u,n)=>h.list.push({i:n,key,path:j.paths[u.indices[0]],name:u.source,state:u.state,pg:0,password,engine:u.engine,error:u.error,changes:{},output:u.output}))
 await selectScan(Math.min(target,h.list.length-1))
}
async function refreshScan(){
 const h=scanHub
 if(!h||!h.job||!isBusy(h.job)||h.polling)return
 h.polling=true
 try{
  const j=await ask('status',{key:h.key})
  if(h!==scanHub||h.key!==j.key)return
  const current=activeEntry();let change=false
  for(const t of h.list.filter(t=>t.key===j.key)){
   let u=j.units[t.i]
   if(t===current&&t.state!==u.state)change=true
   Object.assign(t,{state:u.state,error:u.error,output:u.output,engine:u.engine})
  }
  h.job=j;scanList()
  if(change)await selectScan(h.active)
 }finally{h.polling=false}
}
function scanList(){
 if(!scanHub)return
 const h=scanHub,job=h.job,active=activeEntry(),done=h.list.filter(x=>x.state==='done').length
 $('#queueN').textContent=done+' / '+h.list.length
 $('#hubEngine').textContent=active?.engine||((h.op.engine==='自动选择'?'自动选择 · 本机':h.op.engine))
 $('#inputRows').innerHTML=h.list.map((t,i)=>`<button class="scanEntry ${i===h.active?'selected':''}" ${act('scanOp','select-'+i)} title="${e(t.name)}"><span>${String(i+1).padStart(2,'0')}</span><div class="lineTxt"><b class="cut">${e(t.name)}</b><small class="cut">${e(t.state==='done'?(t.pages?t.pages.length+' 页':'可校对'):names[t.state]||'识别中')}<em></em></small></div>${svg(t.state==='done'?'check':t.state==='failed'?'circle-alert':'clock-3',15)}</button>`).join('')
 listFlags()
 const busy=job&&isBusy(job)
 $('#queueEnd').innerHTML=busy?`<div class="between"><b>${e(names[job.state])}</b><small>${job.done} / ${job.units.length}</small></div><div class="meter"><div style="width:${100*job.done/job.units.length}%"></div></div><p>${e(job.msg)}</p><div class="flex">${ox(job.state==='paused'?'resume':'pause',job.state==='paused'?'继续':'暂停',job.state==='paused'?'play':'pause')}${ox('stop','停止','square')}</div>`:
 `<div id="dropMore">${svg('folder-plus',20)}<span>拖入 PDF 或图片<br>继续添加识别任务</span></div>`
 const output=active?.key&&active?.output
 $('#sourceActions').innerHTML=active?.shot?oi('copyImage','copy','复制原图')+oi('saveImage','download','保存截图为 PNG')+(active.state!=='running'&&active.state!=='waiting'?oi('reScan','refresh-cw','按当前引擎重新识别'):''):active?.key?(output?oi('results','folder-open','打开结果文件夹'):'')+oi('fileAgain','refresh-cw','按新设置重新识别此文件',!!busy):''
 $('#ocrName').textContent=active?.name||''
 $('#hubStatus').innerHTML=h.saved?`<span class="cut" title="${e(h.saved.path)}">${svg('check',15)} 已保存 ${h.saved.count} 份 · ${e(h.saved.path.split(/[\\/]/).at(-1))}</span>${ox('savedFolder','打开目录','folder-open')}`:
 active?.shot?`${svg('shield-check',16)}<span class="cut">临时截图仅在本次校对可用。要保留图片，请点原图右上角的下载按钮。</span>`:`${svg('shield-check',16)}<span class="cut">原件与识别输出均保留，修改请另存校对稿。${job?.state==='partial'?'部分文件未完成，可点选查看原因。':''}</span>`
 for(const cmd of ['save','copy','resetPage','find'])$('#ocrHub [data-v="'+cmd+'"]').disabled=!active?.pages
 for(const cmd of ['exportAll','copyAll'])$('#ocrHub [data-v="'+cmd+'"]').hidden=done<=1&&(!active?.error||!done)
 $('#ocrHub [data-v="copy"]').lastChild.textContent=active?.pages?.length>1?'复制本页':'复制文字'
}
function listFlags(){
 if(!scanHub)return
 $$('.scanEntry em').forEach((b,i)=>{const t=scanHub.list[i];b.textContent=hasEdits(t)?' · 已修改':t?.checked?' · 已核对':''})
}
function hasEdits(t){return !!t&&Object.keys(t.changes).length>0}
function setScanDirty(){
 const h=scanHub
 h.saved=null
 const dirty=h.list.some(t=>hasEdits(t)&&JSON.stringify(t.changes)!==t.persisted)
 if(dirty!==h.dirty){h.dirty=dirty;ask('editorState',{active:dirty})}
 if($('#hubStatus [data-v=savedFolder]'))scanList()
}
async function selectScan(i){
 const h=scanHub,t=h.list[i];if(!t)return
 h.active=i;h.zoom=1;h.searchPos=-1
 const id=++h.token
 scanList();$('.scanEntry.selected')?.scrollIntoView({block:'nearest'})
 if(!t.pages&&t.state==='done'){
  try{let r=await ask('ocrText',scanData(t));Object.assign(t,r)}
  catch(e){t.readError=e.message}
 }
 if(h!==scanHub||id!==h.token)return
 scanList();await drawScan()
}
async function drawScan(){
 const h=scanHub,t=activeEntry(),page=oPage(),id=++h.token
 const im=$('#sourcePic');im.hidden=true;im.removeAttribute('src');$('#scanMap').innerHTML=''
 $('#photoSurface').style.width='0px';$('#photoSurface').style.height='0px'
 $('#sourceNotice').textContent='正在加载原件…';$('#sourceNotice').hidden=false
 const wait=t.readError||t.error||((t.state==='waiting'||t.state==='running')?'正在识别，请稍候…':names[t.state])
 $('#sourceTabs').innerHTML='';$('#proofStats').innerHTML='';$('#scanFooter').innerHTML=''
 if(!page){
  $('#proofLines').innerHTML=empty(wait||'暂时无法读取',t.state==='failed'?ox(t.shot?'reScan':'fileAgain','调整后重试','refresh-cw'):'')
  $('#charN').textContent=''
 }else{
  renderScanText()
  const idx=t.pg,q=t.pages.length
  $('#sourceTabs').innerHTML=oi('prevPage','chevron-left','上一个识别页',idx<1)+`<span class="scanPage">${t.whole?'原件首页':'原第 '+page.no+' 页'}${q>1?'　'+(idx+1)+' / '+q:''}</span>`+oi('nextPage','chevron-right','下一个识别页',idx+1>=q)+`<span class="deskdivider"></span>`+oi('zoomOut','minus','缩小')+ox('fit','适应')+oi('zoomIn','plus','放大')
 }
 try{
  const src=t.shot||page?await ask('ocrFrame',{...scanData(t),angle:page?.angle||0,no:page?.no||1}):null
  if(scanHub!==h||h.token!==id)return
  if(src){im.src=src;im.hidden=false;$('#sourceNotice').hidden=true;sourceMap()}
  else $('#sourceNotice').textContent=wait||'等待文件'
 }catch(error){
  if(scanHub===h&&h.token===id)$('#sourceNotice').innerHTML=e(error.message)+(error.message.includes('加密')?ox('password','输入原密码','file-pen-line'):'')
 }
}
function sizeSource(){
 if(!scanHub)return
 const im=$('#sourcePic'),el=$('#photoSurface'),s=$('#ocrStage')
 if(im.hidden||!im.naturalWidth)return
 const ratio=Math.min((s.offsetWidth-44)/im.naturalWidth,(s.offsetHeight-44)/im.naturalHeight,1.7)*scanHub.zoom
 el.style.width=Math.max(1,im.naturalWidth*ratio)+'px';el.style.height=Math.max(1,im.naturalHeight*ratio)+'px'
}
function centerSource(){
 if(!scanHub)return
 const s=$('#ocrStage');s.scrollLeft=(s.scrollWidth-s.clientWidth)/2;s.scrollTop=(s.scrollHeight-s.clientHeight)/2
}
function sourceMap(){
 const p=oPage()
 $('#scanMap').innerHTML=p?p.rows.map((r,i)=>{
  if(!r.box)return ''
  const [x,y,a,b]=r.box
  return `<button ${act('scanOp','line-'+i)} data-box="${i}" class="${uncertain(r)?'low':''}" style="left:${100*x}%;top:${100*y}%;width:${100*(a-x)}%;height:${100*(b-y)}%" aria-label="定位第 ${i+1} 行"></button>`
 }).join(''):''
}
function uncertain(r){return r.score!=null&&r.score<.87}
function corrected(t,p,i){return t.changes[p]?.[i]??t.pages[p].rows[i].s}
function pageText(t,n){return t.pages[n].rows.map((r,i)=>corrected(t,n,i)).join('\n')}
function setCorrection(t,p,i,v){
 if(v===t.pages[p].rows[i].s){
  if(t.changes[p]){delete t.changes[p][i];if(!Object.keys(t.changes[p]).length)delete t.changes[p]}
 }else{t.changes[p]??={};t.changes[p][i]=v}
 t.checked=false
}
function updateCount(){
 const t=activeEntry()
 $('#charN').textContent=t?.pages?pageText(t,t.pg).length+' 字':''
}
function fitOCRLine(f){f.style.height='auto';f.style.height=Math.max(35,f.scrollHeight+2)+'px'}
function renderScanText(){
 const t=activeEntry(),p=oPage(),unc=t.pages.reduce((n,p)=>n+p.rows.filter(uncertain).length,0)
 updateCount()
 $('#proofStats').innerHTML=t.legacy?'<span>旧版结果，未记录位置和置信度</span>':`<span>${p.rows.length} 个文本块 · 点击原图定位</span>${unc?ox('low',unc+' 处待复核','circle-alert','min lowBtn'):'<span>无低分项</span>'}`
 $('#proofLines').innerHTML=p.rows.map((r,i)=>`<div class="ocrRow ${uncertain(r)?'flag':''}" data-ln="${i}"><span>${i+1}</span><textarea spellcheck="false" rows="1" data-row="${i}" aria-label="第 ${i+1} 段文字">${e(corrected(t,t.pg,i))}</textarea><button ${act('scanOp','line-'+i)} title="${p.native?'原文件包含的文字':r.score!=null?'识别置信度':'旧版文字'}">${p.native?'原文':r.score==null?'':(r.score>.99&&r.score<1?'>99':Math.round(r.score*100))+'%'}</button></div>`).join('')||empty('本页没有检测到文字。')
 $('#proofLines').scrollTop=0
 $('#scanFooter').innerHTML=(t.pages.length>1?ox('copyFile','复制本份','files'):'<span></span>')+ox('markNext',scanHub.active+1<scanHub.list.length?'已核对，下一份':t.checked?'已核对':'标为已核对','check','min soft')
 $$('#proofLines textarea').forEach(fitOCRLine)
 scanHub.searchPos=-1
}
function focusScanRow(i,focus=true){
 $$('#proofLines .active,#scanMap .active').forEach(el=>el.classList.remove('active'))
 const f=$('#proofLines textarea[data-row="'+i+'"]'),b=$('#scanMap [data-box="'+i+'"]')
 if(!f)return
 f.parentElement.classList.add('active');b?.classList.add('active')
 if(focus){f.focus({preventScroll:true});f.scrollIntoView({block:'nearest'})}
 if(b&&scanHub.zoom>1)b.scrollIntoView({block:'nearest',inline:'nearest'})
}
