const directModes={editpdf:'select',signpdf:'signature',form:'field',read:'highlight',redact:'redact',crop:'crop',link:'toc'}
const editButtons={form:'设计或填写表单',read:'手写与高亮',redact:'框选脱敏区域',crop:'拖动裁剪边界',link:'编辑书签树'}
let desk=null,workBusy=false
function localLabel(id){
 return {editpdf:'进入编辑器',signpdf:'添加签名',application:'编排材料',invoice:'填写费用明细'}[id]
}
function localStart(){
 return ['editpdf','signpdf'].includes(w.id)||w.id==='application'||(w.id==='invoice'&&w.op.mode==='排版账单')
}
function inlineButton(t){
 return editButtons[t.id]&&!(t.id==='link'&&!w.op.mode.startsWith('按清单'))?`<div class="editFirst">${btn('inline','',editButtons[t.id],'pen-line','soft full')}<p>单份可视化编辑，或在下方设置批量参数</p></div>`:''
}
function backupButton(t){
 if(t.id==='virtual')return '<div class="outside">'+b5('virtual','其他程序打印与 PDF24 设置','printer','full min')+'</div>'
 return with24(t)?`<details class="outside"><summary>更多选项</summary>${btn('choose24','','在 PDF24 原生窗口打开','external-link','full native24')}</details>`:''
}
function directBill(){
 return `<div class="noFiles invoiceIntro"><div class="bigicon">${svg('receipt-text',38)}</div><h3>新建费用明细</h3><p>录入双方信息和明细，核对合计与版面。<br>已有 PDF 或 XML，可直接拖入校验。</p>${btn('billcheck','','选择文件校验','file-check-2')}</div>`
}
function autoStudio(){
 if(['editpdf','signpdf'].includes(w?.id)&&w.files.length===1&&!desk)openDesk().catch(err=>warn(err.message))
}
function flagUnsaved(value=true){
 if(!desk||desk.dirty===value)return
 if(value)desk.justSaved=false;desk.dirty=value;ask('editorState',{active:value})
}
function removeDesk(){
 if(!desk)return
 flagUnsaved(false);clearTimeout(desk.timer);desk.observer?.disconnect();desk.thumbs?.disconnect()
 $('#desk')?.remove();$('#canvas').inert=false;$('aside').inert=false
 document.body.classList.remove('inDesk');desk=null;ask('forget')
}
function exitDesk(){
 if(desk.dirty)return popup('放弃本次修改？','<p>编辑内容只保留在当前窗口。返回后，已选文件和保存位置会保留，未保存的修改将清空。</p>','',btn('discardDesk','','放弃修改')+btn('close','','继续编辑','','primary'))
 removeDesk();studio()
}
function setupDesk(title,body,bar='',look=''){
 let host=document.createElement('section');host.id='desk';host.className=look;host.setAttribute('aria-label',title)
 host.innerHTML=`<div class="deskhead between">
 <div class="flex">${btn('dispatch','exit','返回','arrow-left','min')}<span class="deskdivider"></span><div class="lineTxt"><b class="cut">${e(title)}</b><small class="cut" id="deskPath" title="${e(w.out)}">${e(w.out||'原件保留 · 新建结果文件夹')}</small></div></div>
 <div class="flex" id="deskActions">${bar}${ib('dispatch','help','circle-help','使用教程 · F1')}${ib('dispatch','out','folder-open','更改保存位置')}${btn('dispatch','save','另存副本','save','primary')}</div>
 </div>${body}`
 $('#canvas').inert=true;$('aside').inert=true;document.body.classList.add('inDesk')
 document.body.appendChild(host)
}
async function openDesk(){
 if(!w||desk||workBusy)return
 if(!w.files.length&&w.id!=='invoice'){
  const files=await ask('files',{id:w.id})
  if(!files.length)return
  await add(files);if(!w.files.length||desk||workBusy||['editpdf','signpdf'].includes(w.id))return
 }
 if(w.id==='invoice'||w.id==='application')return openPaper()
 if(w.files.length!==1)return warn('可视化编辑一次处理一份 PDF。多份文件可用下方的批量参数。')
 let f=w.files[0],current=w;workBusy=true;rev++;clearTimeout(refreshHandle)
 try{
  let meta=await ask('editorMeta',{path:f.path,password:w.op.password||''})
  if(w!==current||w.files[0]!==f)return
  desk={...meta,kind:'edit',path:f.path,page:0,dirty:false,name:w.op.name||'',zoom:1,mode:directModes[w.id]||'select',items:[],selected:null,undo:[],redo:[],initial:JSON.stringify(meta.toc),serial:0,colors:{},weight:2,size:16}
  createEditor(f.name);await turnPage(0)
 }catch(err){removeDesk();if($('#advanced'))$('#advanced').open=true;throw err}
 finally{workBusy=false}
}
async function submitDesk(){
 const d=desk
 if(d.busy||d.saving)return
 if(d.lines?.length)return note('签字板上还有笔迹，请点“签名”并放到页面，或先清空。')
 let data=desk.kind==='edit'?editData():d.data
 if(d.kind==='edit'&&!data.items.length&&!data.toc)return note('请先在页面上添加内容或调整书签。')
 const id=d.kind==='edit'?(w.id==='signpdf'&&d.items.some(a=>a.k==='signature')?'signpdf':'editpdf'):w.id
 const options={name:d.name||w.op.name||'',payload:JSON.stringify(data)}
 if(d.kind==='edit'){
  if(d.items.some(a=>a.k==='text'&&!a.value.trim()))return note('有空文字框，请填写或删除后再保存。')
  options.password=w.op.password||''
 }else Object.assign(options,{...w.op,name:options.name,payload:options.payload})
 const paths=d.kind==='application'?d.files.map(f=>f.path):d.kind==='invoice'?[]:[d.path]
 const request={id,files:paths,out:w.out,options,title:w.id==='signpdf'&&id==='editpdf'?tools.editpdf.n:w.title}
 d.saving=true
 try{
 const p=await ask('plan',request)
 if(d!==desk)return
  const counts=d.kind==='edit'?d.items.reduce((a,t)=>(a[t.k]=(a[t.k]||0)+1,a),{}):{}
 const tags=d.kind==='edit'?Object.entries(counts).map(([k,v])=>edNames[k][0]+' × '+v).concat(data.toc?['书签已修改']:[]):[d.kind==='application'?'材料 '+paths.length+' 份':'费用项目 '+d.data.rows.length+' 项']
 popup('确认另存副本',`<div class="between"><h3 class="cut">${e(p.units[0].name)}</h3>${svg('shield-check',20)}</div><div class="summ">${tags.map(t=>'<span>'+e(t)+'</span>').join('')}</div>
 ${counts.redact?'<p class="unitNote">将删除框内内容。保存后请复核文字、图层、附件和文档属性。</p>':''}
 ${counts.crop?'<p class="unitNote">裁剪只隐藏边缘，不能用来删除敏感信息。</p>':''}
 ${counts.signature?'<p class="unitNote">图形签名不包含数字证书。</p>':''}
 <div class="quiet"><div class="between"><b>结果文件夹</b>${jump('newFolder','','更改','folder-open')}</div><p class="dirline">${e(p.dir)}</p></div><p class="small">原文件保持不变。任务记录不保存手写笔迹、表单内容或账单明细。</p>`,'medium',btn('close','','返回修改')+btn('start',p.key,'确认保存','save','primary'))
 }finally{d.saving=false}
}
async function runDesk(v,el){
 if(!desk)return
 if(v==='exit')return exitDesk()
 if(v==='help')return showBook(w.id)
 if(v==='out'){
  const path=await ask('folder',{dir:w.out})
  if(path){w.out=path;$('#deskPath').textContent=path;$('#deskPath').title=path}
  return
 }
 if(v==='save')return submitDesk()
 if(desk.kind==='edit')return editAction(v,el)
 return paperAction(v,el)
}
async function insideResult(i,page=0){
 const j=lastJob,u=j.units[i]
 let data=await ask('image',{path:u.output,page,password:u.encrypted&&desk?.jobKey===j.key?w.op.password:''})
 let b=(n,icon,name,off)=>ib('resultPage',i+','+n,icon,name,off)
 popup(e(u.name),`<div class="reader"><img alt="结果预览" src="${data.url}"></div>`,'viewer',b(page-1,'chevron-left','上一页',page<=0)+`<span>${page+1} / ${data.pages} 页</span>`+b(page+1,'chevron-right','下一页',page>=data.pages-1)+btn('zoom','','放大 / 适应','zoom-in')+btn('job',j.key,'返回结果','','primary'))
}
function deskKeys(ev){
 if(ev.isComposing||modal.open)return
 const key=ev.key.toLowerCase(),typing=ev.target.closest('input,textarea,select')
 let cmd=''
 if(key==='escape')cmd='exit'
 else if(ev.ctrlKey&&(key==='enter'||key==='s'))cmd='save'
 else if(key==='f1')cmd='help'
 else if(desk.kind==='edit'&&!typing){
  if(ev.ctrlKey&&key==='z')cmd=ev.shiftKey?'redo':'undo'
  else if(ev.ctrlKey&&key==='y')cmd='redo'
  else if(key==='delete'||key==='backspace')cmd='delete'
  else if(key==='pageup'||key==='pagedown')cmd=key==='pageup'?'prev':'next'
  else if(key.startsWith('arrow')&&desk.selected&&desk.selected.k!=='fill'){
   const a=desk.selected,step=ev.shiftKey?10:1;rememberEdit()
   a.x=bound(a.x+(key==='arrowleft'?-step:key==='arrowright'?step:0)/desk.paper.width,0,1-a.w)
   a.y=bound(a.y+(key==='arrowup'?-step:key==='arrowdown'?step:0)/desk.paper.height,0,1-a.h);paintLayers();ev.preventDefault();return
  }
 }
 if(cmd){ev.preventDefault();runDesk(cmd)}
}
