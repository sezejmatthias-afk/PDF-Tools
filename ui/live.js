let jobs=[],api,comp={},root='',pendingFiles=[],pendingTask=null,selectedJob='',lastJob=null,livePlan=null,rev=0,refreshHandle,previewFrom='work',watched=null;
const recipes={
 archive:{id:'ocr',n:'扫描件归档',ic:'scan-text',c:'#258075',steps:[['纠偏'],['识别文字'],['可搜索 PDF + PDF/A']],op:{deskew:true,format:'可搜索 PDF + PDF/A'}},
 bundle:{id:'merge',n:'合并申请材料',ic:'layers',c:'#366adc',steps:[['文件排序'],['合并 PDF'],['添加书签']],op:{name:'申请材料',bookmarks:true}},
 expense:{id:'table',n:'报销表格提取',ic:'file-spreadsheet',c:'#0c975d',steps:[['定位表格'],['提取数据'],['附来源页码']],op:{source:true}},
 photo:{id:'shrink',n:'图片批量交付',ic:'image',c:'#8755cd',steps:[['压至 500 KB'],['去定位'],['顺序编号']],op:{sequence:true}}
};
const names={ready:'待运行',running:'处理中',paused:'暂停中',stopped:'已取消',failed:'未完成',partial:'部分完成',done:'已完成',interrupted:'已中断',waiting:'等待中'};
const sizeText=n=>n>=1048576?(n/1048576).toFixed(1)+' MB':n>=1024?Math.ceil(n/1024)+' KB':n+' B';
const empty=(text,b='')=>`<div class="empty">${svg('inbox',32)}<p>${e(text)}</p>${b}</div>`;
const isBusy=j=>['running','paused'].includes(j.state);
const imageKind=f=>['pdf',...tools.shrink.types].includes(f.ext);
const labelStatus=j=>`<span class="state ${e(j.state)}">${e(names[j.state])}</span>`;
function ask(action,data={}){return new Promise((ok,bad)=>{
 api.call(JSON.stringify({...data,action}),r=>{let res=JSON.parse(r);if(res.ok)ok(res.data);else bad(Error(res.error))})
})}
function warn(t){if(modal.open){let el=$('#popError');if(!el){el=document.createElement('div');el.id='popError';$('.pophead').after(el)}el.textContent=t}else note(t)}
window.addEventListener('unhandledrejection',ev=>{warn(ev.reason?.message||String(ev.reason));ev.preventDefault()});
function save(){return ask('prefs',{prefs:{...opts,pins}})}
function catalogue(){drawTools5()}
function flows(){
 main.innerHTML=`<div class="pageHead"><h1>工作流</h1><p>按场景设置好参数，选好文件就能预览，也可以临时调整。</p></div><div class="recipes">${Object.entries(recipes).map(([k,r])=>`<section class="panel block"><div class="flex">${iconCol(r.ic,r.c,42)}<h2>${r.n}</h2></div><div class="chain">${r.steps.map(i=>i[0]).join('　→　')}</div>${btn('recipe',k,'选择文件','folder-open','soft')}</section>`).join('')}</div>
 <div class="panel block between wrap autoRow"><div><h3>文件夹自动处理</h3><p>${watched?'正在监听 '+e(watched.dir):'将新加入的 PDF 或图片按预设处理，窗口关闭后停止。'}</p></div>${btn('tool','watch',watched?'查看监听':'设置文件夹','folder-cog')}</div>`
}
function rows(list,mini=false){
 return list.map(j=>`<button ${act('job',j.key)} class="line flex">${fileMark(j.id,mini?33:38)}<span class="lineTxt"><b class="cut">${e(j.title)}${j.count>1?' · '+j.count+' 份':''}</b><small class="cut">${e(j.first)}　·　${e(j.at.slice(5,16))}${j.source=='桌面'?'':' · '+e(j.source)}</small></span>${!mini?' <small>'+j.done+'/'+j.total+' 项</small>':''}${labelStatus(j)} ${svg('chevron-right',15)}</button>`).join('')||`<div class="idle">${svg('file-check-2',32)}<b>${mini?'还没有处理记录':'这里暂无任务'}</b><p>${mini?'完成任务后，从这里打开结果或再次处理。':'提交的任务和 Codex 处理记录都会显示在这里。'}</p></div>`
}
function jobView(){
 main.innerHTML=`<div class="pageHead between wrap"><div><h1>任务记录</h1><p>显示最近 60 个任务。点击查看结果、重新处理或单独重试失败项。</p></div>${btn('clearAsk','','清理记录','trash-2')}</div>${switcher([['all','全部'],['busy','进行中'],['done','已完成'],['fail','待处理']],jobFilter,'jobfilter')}<div id="historyPanel" class="panel jobpanel"></div>`;historySearch5();showJobs()
}
function showJobs(){
 if($('#historyPanel'))$('#historyPanel').innerHTML=rows(jobs.filter(historyMatch5).filter(j=>jobFilter==='all'||jobFilter==='busy'&&isBusy(j)||jobFilter==='done'&&j.state==='done'||jobFilter==='fail'&&!isBusy(j)&&j.state!=='done'))
 if($('#historyPanel .idle')&&$('#past5')?.value.trim())$('#historyPanel').innerHTML=empty('没有符合条件的任务',btn('clearHistory5','','清除筛选','rotate-ccw'))
 if($('#recent'))$('#recent').innerHTML=rows(jobs.slice(0,3),true)
}
function relevant(t,files){return !t.desktop&&(!t.max||t.max>=files.length)&&files.every(f=>t.types.includes('*')||t.types.includes(f.ext))}
function recommend(files){
 if(!files.length)return note('没有可加入的文件。文件夹只读取第一层。')
 pendingFiles=files;
 const ext=files[0].ext,pdfs=files.every(f=>f.ext==='pdf'),ims=files.every(f=>tools.shrink.types.includes(f.ext));
 let first=pdfs?['merge','split','compress','word','ocr','layout','table','pdfimg','read']:ims?['ocr','imgpdf','shrink','table','recode','resize','batchfield','poster']:['merge','officepdf','docmix','sheets','audio','subtitle','trans','diff','imgpdf'];
 if(files.length===1&&pdfs)first=['editpdf','signpdf','word','compress','split','ocr','table','layout','read','pdfimg','merge'];
 let ids=[...new Set([...first,...pins,...Object.keys(tools)])].filter(id=>relevant(tools[id],files));
 let show=a=>a.map(id=>`<button class="rItem flex" ${act('fromfiles',id)}>${fileMark(id,31)}<span>${tools[id].n}</span>${svg('chevron-right',15)}</button>`).join('');
 popup('用这些文件做什么',`<div class="lineTxt"><b class="cut" title="${e(files[0].path)}">${e(files[0].name)}${files.length>1?' 等 '+files.length+' 份文件':''}</b><small>${sizeText(files.reduce((n,f)=>n+f.bytes,0))}　·　${[...new Set(files.map(f=>f.ext.toUpperCase()))].slice(0,8).map(e).join(' / ')}</small></div><div class="recs">${show(ids.slice(0,8))}</div>${ids.length>8?`<details><summary>其他适用工具（${ids.length-8}）</summary><div class="recs">${show(ids.slice(8))}</div></details>`:''}`,'medium',btn('close','','取消'))
}
function startTool(id,files=[],options={},out=opts.out,title=''){
 if(tools[id].desktop)return systemTool(id);
 enterFromList5();if(view==='work'&&w&&!byFamily(w.id).includes(id))keepWork5()
 const t=tools[id];if(view!=='work')prev=view;
 rev++;w={id,files,op:{...Object.fromEntries(t.opts.map(f=>[f.k,f.d])),...options},out:out||'',title:title||t.n};
 if(id==='code'&&files.length)w.op.mode=t.opts[0].v[1]
 if(id==='invoice'&&files.length&&w.op.mode==='排版账单')w.op.mode='校验电子发票'
 go('work');autoStudio()
}
async function fromReq(req){
 const r=await ask('meta',{id:req.id,files:req.files});startTool(req.id,r.files,req.options,req.out,req.title)
}
async function add(files){
 $('.dropHint').hidden=true
 if(!files?.length)return
 const active=view==='work'?w:null;
 const r=await ask('meta',{id:active?.id||'',files})
 if(!active){dismiss();return recommend(r.files)}
 if(!r.files.length)return warn('没有可加入的文件，支持 '+tools[w.id].types.join('、'))
 dismiss()
 if(w.id==='code')w.op.mode=tools.code.opts[0].v[1];
 const limit=tools[w.id].max
 let many=[...w.files,...r.files];if(limit&&many.length>limit){
 if(r.files.length>limit)return warn('此工具一次最多使用 '+limit+' 份文件，请重新选择。')
 if(limit===1)many=r.files;else return warn('此工具只需 '+limit+' 份文件，先移除多余的文件。')
 }
 w.files=many;if(w.id==='invoice'&&w.op.mode==='排版账单')w.op.mode='校验电子发票';studio();autoStudio()
 if(r.omitted)note('已跳过 '+r.omitted+' 份不支持的文件。')
}
function options(t){
 const one=f=>{
 let v=w.op[f.k],attr=` data-param="${f.k}" aria-label="${e(f.n)}" `
 if(f.t==='embedded')return `<div class="param"><span>${e(f.n)}</span>${btn('marks','',v?'已选择 · 重新选择':'从第一份文件选图','image-up','full')}</div>`
 if(f.t==='asset')return `<div class="param"><span>${e(f.n)}</span>${btn('asset',f.k,e(v?v.split(/[\\/]/).pop():f.k==='external'?'选择本地 PDF':'选择图片'),'image-up','artPick full')}${v?jump('clear4',f.k,'清除选择','x'):''}</div>`
 if(f.t==='bool')return `<label class="flex tick"><input type="checkbox" ${attr} ${v?'checked':''}>${f.n}</label>`;
 const el=f.t==='select'?`<select ${attr}>${f.v.map(x=>`<option ${v===x?'selected':''} ${x==='PDF24 Creator'&&!comp.pdf24?'disabled':''} value="${e(x)}">${e(x)}${x==='PDF24 Creator'&&!comp.pdf24?'（未安装）':''}</option>`).join('')}</select>`:`<input type="${f.t==='num'?'number':f.t}" ${attr} value="${e(v)}" autocomplete="off" ${f.t==='num'?`min="${f.v[0]}" max="${f.v[1]}"`:''} placeholder="${f.k==='pages'?'如 1,3,5-8':f.t==='password'?'不写入任务记录':''}">`;
 return `<label class="param"><span>${f.n}</span>${el}</label>`
 }
 const fields=t.opts.filter(f=>!(f.k==='presentation'&&w.files.length&&!w.files.some(a=>a.ext==='pptx'))&&!(t.id==='code'&&w.op.mode.startsWith('识别')&&f.k!=='mode')&&!(t.id==='lock'&&w.op.mode.startsWith('移除')&&f.k==='newpass'))
 const used=fields.filter(selectedFields)
 return (w.id==='layout'&&!w.op.mode.includes('PDF24')&&w.files.length===1?'<div style="margin-top:15px">'+btn('arrange','','看缩略图整理页面','grid-2x2','soft full')+'</div>':'')+used.filter(f=>!f.adv).map(one).join('')+(used.some(f=>f.adv)?`<details id="advanced" ${w.adv?'open':''}><summary>高级选项</summary>${used.filter(f=>f.adv).map(one).join('')}</details>`:'')
}
function studio(){
 const t=tools[w.id],bill=t.id==='invoice'&&w.op.mode==='排版账单',n=w.files.length,noFile=w.id==='code'&&w.op.mode.startsWith('生成'),kinds=t.types.join(' · ').toUpperCase();
 const list=w.files.map((f,i)=>`<div draggable="true" data-index="${i}" class="fline flex"><span class="indexNum">${i+1}</span>${imageKind(f)?`<button class="thumb" ${act('see',i)} title="查看内容">${svg('eye',16)}</button>`:iconCol('file-text','#5580ce',37)}<div class="lineTxt" title="${e(f.path)}"><b class="cut">${e(f.name)}</b><small class="cut" id="sz${i}">${sizeText(f.bytes)}　·　${e(f.ext.toUpperCase())}</small></div><div class="flex fileacts">${n>1?ib('up',i,'arrow-up','上移',i===0)+ib('down',i,'arrow-down','下移',i===n-1):''}${ib('remove',i,'x','移除')}</div></div>`).join('')
 const right=`<section class="panel block setting"><div class="between"><h2>处理选项</h2>${jump('resetOpts','','重置','rotate-ccw')}</div>${inlineButton(t)}<div id="optionFields">${options(t)||'<p class="quiet">按原文件参数处理，无需额外设置。</p>'}</div><div class="saveChoices"><div class="between"><b>保存位置</b>${jump('out','','更改','folder-open')}</div><p class="pathText" title="${e(w.out)}">${e(w.out||'原文件旁的「PDF工具结果」文件夹')}</p>${w.out?jump('outreset','','恢复默认','rotate-ccw'):''}</div><div class="resultHint" id="hint"></div>${btn('preview','',localStart()?localLabel(t.id):'预览并处理','arrow-right','primary full')}${t.id==='ocr'?quickExtras():backupButton(t)}</section>`
 main.innerHTML=`<div class="crumb flex">${jump('back','','返回','arrow-left')}<span>/</span>${cats[t.cat].n}</div><div class="pageHead between wrap"><div class="flex">${fileMark(t.id,43)}<h1>${e(w.title)}</h1>${ib('how',t.id,'circle-help','本工具教程')}</div><button class="btnlink" ${act('favourite',t.id)}>${svg('star',16)} ${pins.includes(t.id)?'移出常用':'添加常用'}</button></div><div class="bench"><div>${t.id==='ocr'?quickPanel():''}<section class="panel block filesBox"><div class="between wrap"><h2>${w.id==='ocr'?'批量识别 · '+n+' 份':bill?'制作账单':noFile?'条码内容':`输入文件 <small>${n} 份</small>`}</h2><div class="flex wrap">${n&&!noFile?jump('clearInput','','清空','trash-2')+(n>1?jump('sortFiles','','按名称','arrow-up-down'):'')+btn('pick','','添加','plus','min'):''}</div></div>
 ${bill?directBill():noFile?`<div class="noFiles"><div class="bigicon">${svg(t.ic,48)}</div><h3>${e(w.op.mode)}</h3><p>在右侧输入内容和编码参数，生成 PNG 图片。<br>也可拖入已有的二维码或条形码图片进行识别。</p></div>`:n?`<div class="fList">${list}</div><div class="between listfoot wrap"><span>共 ${sizeText(w.files.reduce((a,f)=>a+f.bytes,0))}${n>1?' · 拖动行调整顺序':''}</span><div class="flex">${jump('folder','','添加文件夹','folder-open')}${t.id==='ocr'?'':jump('paste','','粘贴','clipboard-paste')}</div></div>`:`<div class="noFiles" data-drop><div class="bigicon">${svg('folder-plus',39)}</div><h3>拖入${w.id==='ocr'?' PDF 或图片':t.min>1?'至少 '+t.min+' 份':''}${w.id==='ocr'?'':'文件'}</h3><p>${kinds==='*'?'支持任意类型的本机文件':e(kinds)}</p><div class="flex wrap">${btn('pick','','选择文件','plus','primary')}${btn('folder','','选择文件夹','folder-open')}</div><p>也可按 Ctrl + V 粘贴截图或文件</p></div>`}</section><div class="helpLine flex">${svg('circle-help',17)}<div><b>${e(t.tag)}</b><p>${e(t.tip||'文件保留原样，结果会另存到新的任务文件夹。')}</p></div></div></div>${right}</div>`
 if($('#advanced'))$('#advanced').ontoggle=()=>{if(w)w.adv=$('#advanced')?.open}
 if(w.ori)showAliasHint(w.ori)
 armStudio5(t);pictures(w);refreshPlan();recallBanner()
}
async function pictures(s){
 let els=$$('.thumb');for(const a of els.slice(0,32)){
 if(s!==w||!a.isConnected)return
 const i=+a.dataset.v,f=s.files[i]
 try{
 const data=f.thumb||await ask('image',{path:f.path,small:true,password:s.op.password||''});f.thumb=data;
 if(!a.isConnected)continue;a.innerHTML=`<img src="${data.url}" alt="预览">`;$('#sz'+i).textContent=sizeText(f.bytes)+(f.ext==='pdf'||data.pages>1?'　·　'+data.pages+' 页':'')
 }catch{}
 }
}
function req(){return {id:w.id,title:w.title,files:w.files.map(i=>i.path),options:w.op,out:w.out}}
function refreshPlan(){
 const n=++rev;livePlan=null;clearTimeout(refreshHandle);if(!$('#hint')||desk)return;
 if(localStart()){$('#hint').textContent=w.id==='invoice'?'在本窗口填写信息，实时预览排版。':w.id==='application'?'调整材料顺序、封面和分节标题。':'在同一窗口编辑，保存时生成副本。';return}
 $('#hint').textContent='将保留原件，另存结果。'
 refreshHandle=setTimeout(async()=>{
 if(view!=='work'||n!==rev)return;
 try{
 let p=await ask('plan',req())
 if(n!==rev||!$('#hint'))return;
 livePlan=p;$('#hint').textContent='将生成 '+(p.units.length>1?p.units.length+' 项，首项为 ':'')+p.units[0].name
 }catch(err){if(n===rev&&$('#hint'))$('#hint').textContent=err.message}
 },240)
}
