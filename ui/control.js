async function action(a,v,el){
 const i=Number(v)
 switch(a){
 case 'close':dismiss();break;
 case 'scanOp':await scanAction(v,el);break
 case 'dispatch':await runDesk(v,el);break
 case 'newFolder':{const path=await ask('folder',{dir:w.out});if(path){w.out=path;$('#deskPath').textContent=path;$('#deskPath').title=path;await submitDesk()}break}
 case 'finishDesk':dismiss();removeDesk();w=null;go('home');await refresh();break
 case 'discardDesk':dismiss();removeDesk();studio();break
 case 'billcheck':{const files=await ask('files',{id:'invoice'});if(files.length)await add(files);break}
 case 'inline':await openDesk();break
 case 'resultPage':await insideResult(...v.split(',').map(Number));break
 case 'go':keepWork5();go(v);break;
 case 'clearHistory5':historyText5='';jobFilter='all';jobView();$('#past5').focus();break
 case 'clear5':filter='all';localFilter5='';catalogue();break
 case 'relative5':relativeTool5(v);break
 case 'forgetDraft':keptWork=null;$('#resumeDraft')?.remove();break
 case 'back':keepWork5();back5();break;
 case 'menu':menu(!document.body.classList.contains('drawer'));break;
 case 'origin':drawOrigin(v);break
 case 'alias':await originGo(v);break
 case 'marks':await chooseEmbedded();break
 case 'useMark':w.op.fingerprint=v;dismiss();studio();break
 case 'clear4':w.op[v]='';studio();break
 case 'asset':{const files=await ask('files',{id:v==='external'?'word':'shrink'});if(files.length){w.op[v]=files[0];studio()}break}
 case 'five':await fiveAction(v);break
 case 'desk4':await desk4Action(v,el);break
 case 'tool':await startTool(v);break;
 case 'fromfiles':startTool(v,pendingFiles);pendingFiles=[];break;
 case 'recipe':{let r=recipes[v];startTool(r.id,[],r.op,opts.out,r.n);break;}
 case 'filter':filter=v;catalogue();break;
 case 'jobfilter':jobFilter=v;jobView();break;
 case 'pin':case 'favourite':togglePin(v);if(view==='work')studio();await save();break;
 case 'resetPins':pins=bootPins.slice();render();await save();break;
 case 'editPins':editing=!editing;home();break;
 case 'earlier':case 'later':{let n=pins.indexOf(v);pins.splice(n,1);pins.splice(n+(a==='earlier'?-1:1),0,v);home();await save();break}
 case 'pick':case 'folder':{
 let kind=view==='work'?w.id:'';
 let files=a==='pick'?await ask('files',{id:kind}):[await ask('folder')].filter(Boolean);
 await add(files);break}
 case 'paste':await add(await ask('clipboard'));break;
 case 'clearInput':w.files=[];studio();break
 case 'sortFiles':w.files.sort((x,y)=>x.name.localeCompare(y.name,'zh-CN',{numeric:true}));studio();break;
 case 'remove':w.files.splice(i,1);studio();break;
 case 'up':case 'down':{let f=w.files.splice(i,1)[0];w.files.splice(i+(a==='up'?-1:1),0,f);studio();break}
 case 'out':{let path=await ask('folder',{dir:w.out});if(path){w.out=path;studio()}break}
 case 'outreset':w.out='';studio();break
 case 'resetOpts':if(w.id==='invoice'&&w.files.length){w.held=w.files;w.files=[]}w.op=Object.fromEntries(tools[w.id].opts.map(f=>[f.k,f.d]));studio();break
 case 'see':{let parts=v.split(',').map(Number);await see(...parts);break}
 case 'zoom':$('.reader').classList.toggle('fullsize');break
 case 'arrange':await arrangePages();break
 case 'arrEdit':editPages(...v.split(','));break
 case 'preview':await plan();break;
 case 'start':{
 el.disabled=true;
 try{
 let key=await ask('start',{key:v})
 if(w?.id==='ocr'){
  let password=w.op.password||'';w.op.password=''
  if($('[data-param=password]'))$('[data-param=password]').value=''
  dismiss();await openReview(key,0,'',password)
 }else if(desk){
  desk.jobKey=key;desk.justSaved=true
  await job(key);await refresh()
 }else{
  tools[w.id].opts.filter(f=>f.t==='password').forEach(f=>w.op[f.k]='');
  dismiss();w=null;go('home');await job(key);await refresh()
 }
 }catch(err){dismiss();warn(err.message);if(w)refreshPlan()}
 break}
 case 'job':await job(v);break
 case 'again':{let r=await ask('retry',{key:selectedJob,all:v==='all'});await fromReq(r);break}
 case 'next':{
 const outs=lastJob.units.filter(u=>u.output).map(u=>u.output)
 const r=await ask('meta',{files:outs});if(!r.files.length)return warn('结果中没有可处理的文件。');dismiss();go('home');recommend(r.files);break}
 case 'control':await ask('control',{key:selectedJob,cmd:v});if(v=='stop'){el.disabled=true;el.textContent='正在取消…'}break
 case 'open':await ask('open',{key:selectedJob,index:v===''?null:i});break
 case 'proof':await openReview(selectedJob,i,selectedJob);break
 case 'clearAsk':popup('清理任务记录','<p>将移除本机已结束的任务记录及其 OCR 校对索引。正在进行的任务、输入原件、粘贴图片和已保存的结果都会保留。</p>','',btn('close','','取消')+btn('clear','','清理记录','trash-2','primary'));break;
 case 'clear':jobs=await ask('clear');dismiss();side();showJobs();note('已清理完成的记录');break
 case 'settings':settings();break;
 case 'shortcut':await ask('shortcut');el.textContent='已在桌面创建';el.disabled=true;break
 case 'choosePath':{let p=await ask('folder',{dir:$('#'+v).textContent});if(p)$('#'+v).textContent=p;break}
 case 'defaultPath':$('#preferred').textContent='';break;
 case 'savePrefs':{
 const preferences={...opts,out:$('#preferred').textContent,zoom:Number($('#zoom').value),history:$('#histCheck').checked,captureKey:$('#captureKey').value}
 await ask('prefs',{prefs:{...preferences,pins},explicit:true});opts=preferences;dismiss();if(view==='home')home();note('已保存设置');break}
 case 'help':showBook(view==='work'?w?.id:view==='jobs'?'results':view==='flow'?'flows':null);break
 case 'resumeDraft':restoreWork();break
 case 'how':showBook(v);break
 case 'guide24':dismiss();showBook('pdf24');break
 case 'choose24':choose24();break
 case 'send24':case 'pdfapp':{
  const id=a==='send24'?w.id:'native',files=a==='send24'?w.files.map(x=>x.path):[]
  el.disabled=true;try{await ask('handoff',{id,verb:v,files});dismiss();note('已请求打开 PDF24，请在新窗口继续。')}finally{el.disabled=false}break
 }
 case 'components':components();break
 case 'skill':skill();break
 case 'copySkill':await ask('copy',{text:$('#exampleText').textContent});el.textContent='已复制';break
 case 'native':dismiss();await ask('native',{id:v});break
 case 'modelURL':await ask('copy',{text:'https://files.pythonhosted.org/packages/ba/12/1e5497183bdbe782dbb91bad1d0d2297dba4d2831b2652657f7517bfc6df/rapidocr_onnxruntime-1.4.4-py3-none-any.whl'});note('已复制 PyPI 下载地址，请在浏览器打开。');break
 case 'ocrModelImport':{const update=await ask(a);if(update){comp=update;dismiss();components();note('已导入离线模型，可以开始识别。')}break}
 case 'profileDir':case 'manual':case 'skilldir':case 'imports':await ask(a);break;
 case 'search':search();break;
 case 'watchToggle':{
 if(v==='stop')watched=await ask('watch',{id:'stop'})
 else{
 const dir=$('#watchFrom').textContent;if(!dir)return warn('请先选择输入文件夹。')
 watched=await ask('watch',{id:$('#watchId').value,dir,out:$('#watchTo').textContent})
 }
 dismiss();if(view==='flow')flows();note(watched?'开始监听，新增或改动的文件将自动处理':'已停止监听');break}
 }
}
document.addEventListener('click',async ev=>{
 const b=ev.target.closest('[data-a]');if(b&&!b.disabled&&api){
 ev.preventDefault();await action(b.dataset.a,b.dataset.v??'',b)
 }
})
document.addEventListener('input',ev=>{
 const f=ev.target,k=f.dataset.param;if(!k||!w)return
 w.op[k]=f.type==='checkbox'?f.checked:f.type==='number'&&f.value!==''?Number(f.value):f.value;
 if(w.ori?.op&&k in w.ori.op&&w.op[k]!==w.ori.op[k]){delete w.ori;$('.originHelp')?.remove()}
 if(k==='mode'&&w.id==='invoice'&&w.op.mode==='排版账单'&&w.files.length){w.held=w.files;w.files=[]}
 if(k==='mode'&&w.id==='invoice'&&w.op.mode!=='排版账单'&&!w.files.length&&w.held){w.files=w.held;w.held=null}
 if(k==='pos'&&w.id==='link'||k==='format'&&['shrink','recode'].includes(w.id)||w.id==='lock'&&['printing','copying','changing'].includes(k)||(k==='mode'&&['unmark','link','mark','stamp','exif','zip','invoice','code','lock','split','layout','table'].includes(w.id))||(k==='paper'&&w.id==='papersize')||(k==='level'&&w.id==='compress')||(k==='engine'&&['ocr','table','batchfield'].includes(w.id))){if(w.id==='code'&&w.op.mode.startsWith('生成'))w.files=[];studio()}else refreshPlan()
})
document.addEventListener('change',ev=>{
 const f=ev.target;if(f.classList.contains('jumpPage'))see(+f.dataset.file,Number(f.value)-1)
})
document.addEventListener('keydown',async ev=>{
 if(document.querySelector('#manualHost[open]'))return;
 if(desk&&!modal.open)return deskKeys(ev)
 if(scanHub)return ocrKeys(ev)
 if(!ev.isComposing&&ev.ctrlKey&&ev.shiftKey&&ev.key.toLowerCase()==='s'&&!modal.open){ev.preventDefault();await startShot();return}
 if(ev.key==='F1'&&!modal.open){ev.preventDefault();showBook(view==='work'?w?.id:null);return}
 if(ev.isComposing)return;
 const writing=!!ev.target.closest('input,textarea,select')
 if(ev.ctrlKey&&ev.key.toLowerCase()==='k'&&!modal.open){ev.preventDefault();search()}
 else if(ev.key==='Escape'&&!modal.open){menu(false);if(view==='work'){keepWork5();back5()}}
 else if(ev.ctrlKey&&ev.key==='Enter'&&!modal.open&&view==='work'){ev.preventDefault();await plan()}
 else if(ev.ctrlKey&&ev.key.toLowerCase()==='v'&&!writing&&!modal.open){ev.preventDefault();if(view==='work'&&w?.id==='ocr')await pasteOCR();else await add(await ask('clipboard'))}
 else if(modal.open&&!writing&&modal.classList.contains('viewer')&&['ArrowLeft','ArrowRight'].includes(ev.key)){$$('.popfoot [data-a="see"]')[ev.key==='ArrowRight'?1:0]?.click()}
})
document.addEventListener('dragstart',ev=>{
 const item=ev.target.closest('[data-pos]');if(item){pageFrom=+item.dataset.pos;ev.dataTransfer.effectAllowed='move';ev.dataTransfer.setData('text/plain',String(pageFrom));return}
 const row=ev.target.closest('[data-index]');if(!row)return;
 dragged=+row.dataset.index;ev.dataTransfer.effectAllowed='move';ev.dataTransfer.setData('text/plain',String(dragged))
})
document.addEventListener('dragover',ev=>{
 ev.preventDefault();if(pageFrom!=null){const item=ev.target.closest('[data-pos]');$$('.toPage').forEach(el=>el.classList.remove('toPage'));if(item)item.classList.add('toPage');return}if(dragged===null)return;
 const row=ev.target.closest('[data-index]');$$('.willdrop').forEach(el=>el.classList.remove('willdrop'));if(row)row.classList.add('willdrop')
})
document.addEventListener('dragend',()=>{dragged=null;pageFrom=null;$$('.toPage').forEach(el=>el.classList.remove('toPage'));$$('.willdrop').forEach(el=>el.classList.remove('willdrop'))})
document.addEventListener('drop',ev=>{
 ev.preventDefault();if(pageFrom!=null){const item=ev.target.closest('[data-pos]');if(item)editPages('move',pageFrom,+item.dataset.pos);pageFrom=null;return}if(dragged===null)return;const row=ev.target.closest('[data-index]')
 if(row&&w){let i=Number(row.dataset.index);w.files.splice(i,0,w.files.splice(dragged,1)[0]);studio()}dragged=null
})
modal.addEventListener('close',()=>{if(!modal.open){modal.innerHTML='';if((desk||view!=='work')&&api)ask('forget')}})
async function boot(channel){
 api=channel.objects.api;
 api.incoming.connect(async raw=>{
 let d=JSON.parse(raw)
 if(d.action==='film5')return eventFilm(d)
 if(d.action==='wia5')return scanEnd5(d)
 if(d.action==='desk4')return desk4Receive(d)
 if(d.action.startsWith('ocr'))return receiveOCR(d)
 if(scanHub&&['over','add','leave'].includes(d.action)){
  if(d.action==='add'&&!modal.open&&!$('#manualHost[open]'))await addBatchView(d.files)
  return
 }
  if(desk&&['over','add','leave'].includes(d.action)){if(d.action==='add')note('请先保存或退出当前编辑。');return}
 if(document.querySelector('#manualHost[open]')&&['add','over'].includes(d.action))return;
 if(d.action==='over')$('.dropHint').hidden=false;
 if(d.action==='leave')$('.dropHint').hidden=true;
 if(d.action==='add')await add(d.files)
 if(d.action==='auto'){note(d.text);watched=await ask('watch');if(view==='flow')flows();await refresh()}
 })
 const data=await ask('initial');jobs=data.jobs;comp=data.comp;root=data.root;opts={history:true,out:'',zoom:1,...data.prefs}
 if(Array.isArray(opts.pins))pins=opts.pins.filter(k=>k in tools)
 go('home');if(data.keyConflict)note('跨应用截图快捷键被占用，请到偏好设置中更改。本窗口内可用 Ctrl + Shift + S。');setInterval(refresh,1350);if(comp.p24?.ready)document.querySelector('.version').innerHTML='<span class="dot"></span> 本地处理 · PDF24';
 if(data.review){
  const j=await ask('status',{key:data.review}),ix=j.units.findIndex(t=>t.state==='done')
  if(j.id==='ocr'&&ix>=0)await openReview(j.key,ix,j.key)
  else await job(j.key)
 }else if(data.key)await job(data.key);else if(data.files)await add(data.files);else if(data.draft)await fromReq(data.draft)
}
new QWebChannel(qt.webChannelTransport,boot)
