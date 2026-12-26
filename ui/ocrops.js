function batchFields(){
 const t=tools.ocr,prev=w
 let markup
 try{
  w={id:'ocr',op:scanHub.config,files:[],adv:true}
  markup=options(t).replaceAll('data-param','data-scanfield').replace('id="advanced"','id="scanAdvanced"')
 }finally{w=prev}
 return markup
}
function batchSettings(){
 const h=scanHub,files=h.batch
 const content=files?`<div class="quiet"><b>${files.length} 份文件</b><p class="cut">${e(files.map(f=>f.name).join('、'))}</p></div>`:'<div class="quiet">截图和粘贴使用下方的引擎、语言及阅读顺序。其他选项用于后续加入的文件。已识别内容保持不变。</div>'
 popup(files?'添加批量任务':'识别选项',content+`<div id="scanPrefs">${batchFields()}</div><div class="between"><b>保存位置</b>${ox('chooseOut','更改','folder-open')}</div><p class="dirline" id="scanOut">${e(h.dest||'原文件旁的「PDF工具结果」文件夹')}</p>`,'medium',
 btn('close','','取消')+ox(files?'batchPlan':'takeSettings',files?'预览并处理':'应用',files?'arrow-right':'check','primary'))
 $('#scanPrefs').oninput=ev=>{
  const f=ev.target,k=f.dataset.scanfield;if(!k)return
  h.config[k]=f.type==='checkbox'?f.checked:f.type==='number'&&f.value!==''?Number(f.value):f.value
  if(k==='engine')$('#scanPrefs').innerHTML=batchFields()
 }
}
async function addBatchView(files){
 if(!scanHub||!files.length)return
 if(scanHub.job&&isBusy(scanHub.job))return note('本批识别还在进行，完成后可追加文件。截图和粘贴仍可用。')
 let r=await ask('meta',{files,id:'ocr'})
 if(!r.files.length)return warn('请选择 PDF、图片或包含这些文件的文件夹。')
 scanHub.batch=r.files;scanHub.config={...scanHub.op,password:'',pages:''};scanHub.dest=scanHub.out
 batchSettings()
}
async function prepareBatch(){
 const h=scanHub
 if(!h.batch?.length)return
 let p=await ask('plan',{id:'ocr',files:h.batch.map(t=>t.path),options:h.config,out:h.dest})
 popup('确认批量识别',`<p>${p.paths.length} 份文件 · ${e(h.config.format)} · ${e(h.config.engine)}</p>
 <div class="previews">${p.units.map((u,i)=>`<div class="prerow"><small>${i+1}</small><div><b>${e(u.name)}</b><p>${e(u.source)}</p></div></div>`).join('')}</div><div class="quiet dirline">${e(p.dir)}</div>`,'medium',ox('batchBack','返回设置')+ox('batchGo','开始识别','play','primary'))
 h.planned=p.key
}
function exportDialog(all=false,kind='txt'){
 const h=scanHub,t=activeEntry(),n=h.list.filter(x=>x.state==='done').length
 if(kind!=='png'&&!n)return note('暂无识别完成的内容。')
 h.exportFolder=h.out;h.exportKind=kind
 const main=kind==='png'?'<p>将当前临时图片另存为 PNG。</p>':`<label class="param"><span>保存范围</span><select id="scanScope">${t.state==='done'?'<option value="one">当前文件，包含全部识别页</option>':''}<option value="all" ${all?'selected':''}>全部已完成的 ${n} 份，分别另存</option></select></label><label class="param"><span>校对稿格式</span><select id="scanFormat"><option value="txt">纯文本 TXT</option><option value="md">Markdown · 标注原页码</option>${t.indexed?'<option value="pdf">可搜索 PDF · 当前文件</option>':''}</select></label>
 <p class="small" id="saveNote">包含所有已修改的文字。原文件和首次识别结果均保留。</p>`
 popup(kind==='png'?'保存原图':'另存校对稿',main+`<div class="quiet"><div class="between"><b>保存位置</b>${ox('target','更改','folder-open')}</div><p class="dirline" id="ocrDestination"></p></div>`,'medium',btn('close','','取消')+ox('saveNow','确认保存','save','primary'))
 const sync=()=>{
  const all=$('#scanScope')?.value==='all'
  const x=all?h.list.find(t=>t.state==='done'):t
  const opt=$('#scanFormat [value="pdf"]')
  if(opt)opt.disabled=all
  if(all&&$('#scanFormat')?.value==='pdf')$('#scanFormat').value='txt'
  if($('#saveNote'))$('#saveNote').textContent=$('#scanFormat').value==='pdf'?'保留页面图像，使用校对后的文字重新建立搜索层。表单、链接和书签不会带入此副本，画面上的原字不变。':'保留原件与首次识别结果，重名自动编号。'
  const folder=h.exportFolder||(x?.output?x.output.split(/[\\/]/).slice(0,-1).join('\\'):root+'\\PDF工具结果')
  const target=$('#ocrDestination')
  target.title=folder
  target.textContent=(h.exportFolder?folder:folder.split(/[\\/]/).slice(-2).join(' / '))+(all&&n>1?' / 校对稿_时间':'')
 }
 if($('#scanScope')){$('#scanScope').onchange=sync;$('#scanFormat').onchange=sync}
 sync()
}
async function submitCorrections(copy=false,all=false){
 const h=scanHub,t=activeEntry(),kind=copy?'copy':$('#scanFormat')?.value||h.exportKind
 const list=all?h.list.filter(x=>x.state==='done'):[t]
 if(!list.length)return
 const entries=list.map(x=>({...scanData(x),changes:kind==='png'?{}:x.changes}))
 let info=await ask('ocrSave',{kind,entries,out:h.exportFolder||''})
 while(info?.writing){
  await new Promise(r=>setTimeout(r,300))
  info=await ask('ocrWritten')
 }
 if(copy)return note('已复制 '+list.length+' 份识别文字。')
 dismiss()
 if(kind!=='png')for(const x of list)x.persisted=JSON.stringify(x.changes)
 setScanDirty();h.saved=info;scanList()
 note('已另存 '+info.count+' 份'+(kind==='png'?'图片':'校对稿')+'。')
}
async function findMatch(low=false){
 const t=activeEntry(),s=$('#scanFind')?.value||''
 if(!t?.pages||(!low&&!s))return
 const matches=[]
 t.pages.forEach((p,n)=>p.rows.forEach((r,i)=>{
  if(low?uncertain(r):corrected(t,n,i).includes(s))matches.push([n,i])
 }))
 if(!matches.length)return note('当前文件中没有匹配项。')
 const h=scanHub
 if(h.matchKey!==(low?null:s))h.searchPos=-1
 h.matchKey=low?null:s
 const next=(h.searchPos+1)%matches.length,[p,i]=matches[next]
 if(t.pg!==p){t.pg=p;await drawScan()}
 if(t!==activeEntry())return
 h.searchPos=next;focusScanRow(i)
 if(!low){
  const f=$('#proofLines textarea[data-row="'+i+'"]'),start=f.value.indexOf(s)
  f.setSelectionRange(start,start+s.length)
 }
}
function replaceInFile(){
 const h=scanHub,t=activeEntry(),s=$('#scanFind').value,v=$('#scanReplace').value
 if(!s)return note('请输入要查找的文字。')
 if(s===v)return
 let n=0
 const before=JSON.parse(JSON.stringify(t.changes))
 t.pages.forEach((page,k)=>page.rows.forEach((r,i)=>{
  const text=corrected(t,k,i),parts=text.split(s)
  if(parts.length>1){n+=parts.length-1;setCorrection(t,k,i,parts.join(v))}
 }))
 if(!n)return note('当前文件没有匹配项。')
 t.undoReplace=before;setScanDirty();renderScanText();scanList()
 $('#proofStats').innerHTML=`<span>本份已替换 ${n} 处</span>${ox('undoReplace','撤销替换','undo-2')}`
}
function exitScan(){
 const h=scanHub,shots=h.list.some(t=>t.shot)
 if(h.dirty||shots){
  return popup('结束本次校对？',`<p>${h.dirty?'有修改尚未另存。':''}${shots?'临时截图和粘贴图片将在退出时清除。':''}已保存的文件仍保留。${h.job&&isBusy(h.job)?'批量任务将在后台继续。':''}</p>`,'',ox('leave','结束校对')+btn('close','','继续校对','','primary'))
 }
 return leaveScan()
}
async function leaveScan(){
 const h=scanHub;if(!h)return
 dismiss();clearInterval(h.timer);h.resize.disconnect();h.token++
 $('#ocrHub').remove();$('#canvas').inert=false;$('aside').inert=false;document.body.classList.remove('inDesk')
 scanHub=null;await ask('editorState',{active:false});await ask('ocrLeave');await ask('forget')
 if(h.initialJob)return job(h.initialJob)
 if(view==='work')refreshPlan()
 await refresh()
}
async function scanAction(v,el){
 if(v==='capture')return startShot()
 if(v==='paste')return pasteOCR()
 if(!scanHub)return
 const [cmd,n]=v.split('-'),h=scanHub,t=activeEntry()
 switch(cmd){
 case 'help':return showBook('ocr')
 case 'exit':return exitScan()
 case 'leave':return leaveScan()
 case 'select':return selectScan(+n)
 case 'fileAgain':return addBatchView([t.path])
 case 'files':return addBatchView(await ask('files',{id:'ocr'}))
 case 'folder':return addBatchView([await ask('folder')].filter(Boolean))
 case 'settings':h.batch=null;h.config={...h.op,password:''};h.dest=h.out;return batchSettings()
 case 'takeSettings':h.op={...h.config};h.out=h.dest;dismiss();note('已更新后续识别设置。');return
 case 'chooseOut':{const path=await ask('folder',{dir:h.dest});if(path){h.dest=path;$('#scanOut').textContent=path}return}
 case 'batchPlan':return prepareBatch()
 case 'batchBack':return batchSettings()
 case 'batchGo':{
   el.disabled=true
   try{let key=await ask('start',{key:h.planned});const password=h.config.password
    h.op={...h.config,password:''};h.out=h.dest;h.batch=null;h.config=null;dismiss();await openReview(key,0,'',password)}
   finally{el.disabled=false}return}
 case 'pause':case 'resume':case 'stop':
  await ask('control',{key:h.key,cmd});if(cmd==='stop')note('将在当前步骤完成后停止。');return
 case 'prevPage':case 'nextPage':
  if(!t.pages)return
  t.pg=bound(t.pg+(cmd==='nextPage'?1:-1),0,t.pages.length-1);return drawScan()
 case 'zoomIn':case 'zoomOut':case 'fit':
  h.zoom=cmd==='fit'?1:bound(h.zoom*(cmd==='zoomIn'?1.28:1/1.28),.5,6);sizeSource();centerSource();return
 case 'line':return focusScanRow(+n)
 case 'markNext':t.checked=true;listFlags()
  if(h.active<h.list.length-1)return selectScan(h.active+1)
  el.textContent='已核对';return
 case 'resetPage':
  if(!t.changes[t.pg])return note('本页没有修改。')
  return popup('重置本页文字？','<p>将恢复本页首次识别的文字，其他页面的修改保留。</p>','',btn('close','','取消')+ox('resetYes','重置本页','rotate-ccw','primary'))
 case 'resetYes':dismiss();delete t.changes[t.pg];setScanDirty();renderScanText();listFlags();return
 case 'copy':await ask('copy',{text:pageText(t,t.pg)});return note('已复制本页文字。')
 case 'copyFile':case 'copyAll':return submitCorrections(true,cmd==='copyAll')
 case 'copyImage':await ask('ocrImage',{shot:t.shot});return note('已复制原图。')
 case 'saveImage':return exportDialog(false,'png')
 case 'save':case 'exportAll':return exportDialog(cmd==='exportAll')
 case 'target':{let path=await ask('folder',{dir:h.exportFolder});if(path){h.exportFolder=path;if($('#scanScope'))$('#scanScope').onchange();else{$('#ocrDestination').textContent=path;$('#ocrDestination').title=path}}return}
 case 'saveNow':{
  const block=e=>e.preventDefault()
  const controls=$$('#dialog button,#dialog select')
  el.textContent='保存中…';controls.forEach(x=>x.disabled=true);modal.addEventListener('cancel',block)
  try{await submitCorrections(false,$('#scanScope')?.value==='all')}
  finally{modal.removeEventListener('cancel',block);controls.forEach(x=>x.disabled=false);el.textContent='确认保存'}
  return
 }
 case 'savedFolder':return ask('ocrFolder',{folder:h.saved.folder})
 case 'results':return ask('open',{key:t.key})
 case 'find':$('#scanSearch').hidden=false;$('#scanFind').focus();return
 case 'hideSearch':$('#scanSearch').hidden=true;return
 case 'low':case 'nextMatch':return findMatch(cmd==='low')
 case 'replace':return replaceInFile()
 case 'undoReplace':t.changes=t.undoReplace||{};setScanDirty();renderScanText();listFlags();return
 case 'reScan':if(hasEdits(t))return popup('重新识别这张图？','<p>新结果会替换当前识别文字和手动修改。</p>','',btn('close','','取消')+ox('retry','重新识别','refresh-cw','primary'))
 case 'retry':dismiss()
  if(!t.shot)return
  t.pages=null;t.state='waiting';t.changes={};t.persisted='';t.error='';t.checked=false;t.readError='';setScanDirty()
  await ask('ocrRetry',{shot:t.shot,options:ownOptions()});return selectScan(h.active)
 case 'password':return popup('预览加密原件','<label class="param">打开密码<input id="scanPassword" type="password" autocomplete="off"></label>','',btn('close','','取消')+ox('tryPassword','查看原件','eye','primary'))
 case 'tryPassword':t.password=$('#scanPassword').value;dismiss();return drawScan()
 }
}
async function ocrKeys(ev){
 if(ev.isComposing||modal.open)return
 const k=ev.key.toLowerCase(),writing=ev.target.closest('textarea,input,select')
 let v=''
 if(k==='escape')v=!$('#scanSearch').hidden?'hideSearch':'exit'
 if(k==='f1')v='help'
 if(ev.ctrlKey&&k==='v'&&!writing)v='paste'
 if(ev.ctrlKey&&k==='f')v='find'
 if(ev.ctrlKey&&k==='s')v=ev.shiftKey?'capture':'save'
 if(k==='pagedown'||k==='pageup')v=k==='pagedown'?'nextPage':'prevPage'
 if(v){ev.preventDefault();if(!$('#ocrHub [data-v="'+v+'"]')?.disabled)await scanAction(v)}
}
