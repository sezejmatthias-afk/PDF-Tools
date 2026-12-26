async function plan(){
 if(w&&localStart())return openDesk()
 clearTimeout(refreshHandle);rev++;
 if(!w.files.length&&tools[w.id].min)return add(await ask('files',{id:w.id}))
 livePlan=await ask('plan',req());const p=livePlan
 popup('确认处理 · '+e(w.title),`<div class="between"><b>${p.paths.length} 份输入　→　${p.units.length} 项结果</b>${svg('shield-check',20)}</div>
 <div class="summ">${tools[w.id].opts.filter(k=>selectedFields(k)&&k.t!=='password'&&p.opt[k.k]!==''&&k.k!=='name').map(k=>`<span>${e(k.n.split('（')[0])}　<b>${e(k.t==='bool'?(p.opt[k.k]?'是':'否'):p.opt[k.k])}</b></span>`).join('')}</div>
 <div class="previews">${p.units.map((u,i)=>`<div class="prerow"><small>${i+1}</small><div><b>${e(u.name)}</b>${u.conflict?'<span class="state">重名已调整</span>':''}<p>${e(u.indices.map(k=>w.files[k].name).join(' → ')||u.source)}</p></div></div>`).join('')}</div>
 <div class="quiet"><b>结果文件夹</b><div class="dirline" title="${e(p.dir)}">${e(p.dir.split(/[\\/]/).slice(-2).join(" / "))}</div><details><summary>查看完整路径</summary><div class="dirline">${e(p.dir)}</div></details>原件保留，每个任务使用独立文件夹。</div>`,'medium',btn('close','','返回修改')+btn('start',p.key,'开始处理','play','primary'))
}
function resultBody(j){
 const busy=isBusy(j)
 return `<div class="between"><div>${labelStatus(j)}　<b>${j.done} / ${j.units.length} 项</b></div><small>${e(j.source)}　${e(j.at)}</small></div>
 <div class="meter"><div style="width:${100*j.done/j.units.length}%"></div></div><p class="statusMsg">${e(j.msg||'准备中')}</p><div class="units">${j.units.map((u,i)=>`<div class="urow"><div class="between"><div class="lineTxt"><b>${e(u.name)}</b><small>${e(u.source)}${u.bytes?'　·　'+sizeText(u.bytes):''}${u.pages?'　·　'+u.pages+' 页':''}${u.engine?'　·　'+e(u.engine):''}</small></div>${u.output?`<div class="flex">${j.id==='ocr'?btn('proof',i,'校对','pencil-line','min'):''}${b5('look'+i,'预览','eye',j.units.length===1?'primary min':'soft min')+ib('open',i,'external-link','从系统打开或定位文件')}</div>`:labelStatus(u)}</div>${u.invoiceCheck?`<div class="val24 ${u.invoiceCheck.passed?'yes':''}">${e(u.invoiceCheck.status)} · ${e(u.invoiceCheck.errors)} 个错误，${e(u.invoiceCheck.warnings)} 个警告</div>`:''}${u.validation?`<div class="val24 ${u.validation.passed?'yes':''}">${e(u.validation.validator)} · PDF/A-${e(u.validation.profile)}　${u.validation.passed?'校验通过':'校验未通过，请查看原因'}</div>`:''}${u.error?`<p class="err">${e(u.error)}</p>`:''}${(u.notes||[]).map(t=>`<p class="unitNote">${e(t)}</p>`).join('')}</div>`).join('')}</div>${j.done?`<div class="quiet dirline" title="${e(j.dir)}">${e(j.dir.split(/[\\/]/).slice(-2).join(" / "))}</div>`:''}${busy?'<p class="small">可以在后台继续处理。暂停或取消会在当前步骤结束后生效。</p>':''}`
}
function resultFoot(j){
 if(desk&&j.key===desk.jobKey&&!isBusy(j)){
  return btn('close','','返回编辑','arrow-left')+(j.done?btn('open','','结果文件夹','folder-open')+btn('finishDesk','','完成','check','primary'):'')
 }
 if(isBusy(j))return btn('control','stop','取消任务')+btn('control',j.state==='paused'?'resume':'pause',j.state==='paused'?'继续':'暂停',j.state==='paused'?'play':'pause')+btn('close','','后台处理','arrow-right','primary')
 return btn('again','all','再做一次','rotate-ccw')+(j.state!=='done'?btn('again','retry',j.done?'重试未完成项':'调整后重试','refresh-cw',j.done?'':'primary'):'')+(j.done?btn('open','','结果文件夹','folder-open')+btn('next','','继续加工','arrow-right','primary'):'')
}
async function job(key,refresh=false){
 if(looking)endLook()
 const j=await ask('status',{key});
 if(refresh&&(!modal.open||!$('#jobbody')||selectedJob!==key))return
 if(refresh&&JSON.stringify(lastJob)===JSON.stringify(j))return
 selectedJob=key;lastJob=j;
 if(desk&&desk.jobKey===key&&j.state==='done'&&desk.justSaved){desk.justSaved=false;flagUnsaved(false)}
 if(!refresh)popup(e(j.title),`<div id="jobbody">${resultBody(j)}</div>`,'medium',resultFoot(j))
 else{
 const pos=$('.popbody').scrollTop;$('#jobbody').innerHTML=resultBody(j);$('.popfoot').innerHTML=resultFoot(j);$('.popbody').scrollTop=pos
 }
}
let polling=false;
async function refresh(){
 if(polling||!api)return
 polling=true;try{
 if(modal.open&&$('#jobbody')&&lastJob&&isBusy(lastJob))await job(selectedJob,true)
 if(!scanHub&&(view==='home'||view==='jobs'||modal.open||jobs.some(isBusy))){
 const next=await ask('jobs')
 if(JSON.stringify(next)!==JSON.stringify(jobs)){jobs=next;side();showJobs()}
 }
 }finally{polling=false}
}
async function see(i,page=0){
 const f=w.files[i],data=await ask('image',{path:f.path,page,password:w.op.password||''})
 page=Math.max(0,Math.min(page,data.pages-1))
 popup(`<span class="cut">${e(f.name)}</span>`,`<div class="reader"><img alt="原文件预览" src="${data.url}"></div>`,'viewer',ib('see',i+','+(page-1),'chevron-left','上一页',page<=0)+`<input class="jumpPage" type="number" min="1" max="${data.pages}" data-file="${i}" value="${page+1}"> / ${data.pages} 页`+ib('see',i+','+(page+1),'chevron-right','下一页',page>=data.pages-1)+btn('zoom','','放大 / 适应','zoom-in')+btn('close','','完成','','primary'))
}
async function systemTool(id){
 if(['snap','chalk','calc','mic','record'].includes(id))return startDesk4(id)
 if(id==='pick')return pick5()
 if(id==='device')return scanDialog()
 dismiss()
 if(id==='watch')return watchUI()
 throw Error('找不到该桌面操作，请从全部工具打开。')

}
async function watchUI(){
 watched=await ask('watch')
 popup('文件夹自动处理',watched?`<p>运行中 · ${tools[watched.id].n}</p><div class="quiet dirline">从 ${e(watched.dir)}<br>保存到 ${e(watched.out)}</div>`:`<p>只在当前窗口开启期间监听。跳过已有文件和子文件夹，等文件大小和修改时间稳定后，按默认选项处理新增或变动的文件。</p>
 <label class="param"><span>使用工具</span><select id="watchId">${['ocr','compress','shrink','pdfimg','recode','backup'].map(id=>`<option value="${id}">${tools[id].n}</option>`).join('')}</select></label><div class="param"><span>输入文件夹</span>${btn('choosePath','watchFrom','选择文件夹','folder-open')}<p class="dirline" id="watchFrom"></p></div><div class="param"><span>保存到</span>${btn('choosePath','watchTo','选择位置','folder-open')}<p class="dirline" id="watchTo" data-placeholder="默认写入输入目录下的 PDF工具结果"></p></div>`,'',btn('close','','关闭')+btn('watchToggle',watched?'stop':'start',watched?'停止监听':'开始监听','','primary'))
}
function settings(){
 popup('偏好设置',`<div class="between"><b>默认保存位置</b>${jump('choosePath','preferred','更改','folder-open')}</div><p id="preferred" class="dirline quiet" data-placeholder="跟随原文件，在旁边新建 PDF工具结果 文件夹">${e(opts.out||'')}</p>${jump('defaultPath','','跟随原文件','rotate-ccw')}
 <label class="param"><span>界面缩放</span><select id="zoom">${[.85,.9,1,1.1,1.2,1.3].map(i=>`<option ${Number(opts.zoom||1)===i?'selected':''} value="${i}">${Math.round(i*100)}%</option>`).join('')}</select></label>
 <label class="flex tick"><input id="histCheck" type="checkbox" ${opts.history?'checked':''}>工作台显示最近任务</label>
 <label class="param"><span>跨应用截图识别</span><select id="captureKey">${[['','关闭'],['J','Ctrl + Alt + J'],['I','Ctrl + Alt + I'],['O','Ctrl + Alt + Shift + O']].map(([k,v])=>`<option value="${k}" ${opts.captureKey===k?'selected':''}>${v}</option>`).join('')}</select></label><p class="small">仅 PDF工具运行时生效。窗口内可直接按 Ctrl + Shift + S。</p>
 <div style="margin-top:14px">${btn('shortcut','','创建桌面快捷方式','monitor','min')}</div>
 <div class="quiet">任务记录只保存在本机，包含文件路径和普通参数。密码不会写入记录。快速截图和 OCR 粘贴图片临时保留。普通文件入口粘贴的图片保存在用户数据目录，批量校对索引随任务记录清理。</div><div class="between wrap">${jump('profileDir','','资料目录','folder-open')}${jump('imports','','查看粘贴图片','folder-open')}${jump('clearAsk','','清理任务记录','trash-2')}</div>`,'medium',btn('close','','取消')+btn('savePrefs','','保存设置','check','primary'))
}
function skill(){
 const s='请用 $pdf-tools 先列出我指定的文件，按文件名自然排序，预览合并顺序和输出位置，保留原件。'
 popup('使用 Codex Skill',`<p>在 Codex 的新对话中输入 <b>$pdf-tools</b> 和任务要求，附上本机文件路径。可以直接写 CleverPDF 或万彩的原功能名，例如「PDF转TIFF」。文件处理结果也会出现在任务记录中。</p><div class="quiet" id="exampleText">${s}</div><p class="small">桌面工具独立离线工作。使用 Codex 时，请只提供允许交给它的内容，敏感密码直接在桌面填写。</p>`,'medium',btn('skilldir','','查看 Skill','folder-open')+btn('copySkill','','复制示例','copy','primary'))
}
