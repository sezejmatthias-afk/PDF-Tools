const billItem=()=>({label:'',qty:'1',price:'',tax:'0'})
function openPaper(){
 const bill=w.id==='invoice',date=new Date(),files=[...w.files]
 const data=bill?{title:'费用明细',seller:'',buyer:'',date:new Date(date-date.getTimezoneOffset()*60000).toISOString().slice(0,10),currency:'CNY',code:'',note:'',rows:[billItem()]}:{title:'申请材料',author:'',contact:'',labels:files.map(f=>f.name.replace(/\.[^.]+$/,''))}
 rev++;clearTimeout(refreshHandle)
 desk={kind:w.id,dirty:false,name:w.op.name||'',data,files,page:0,seq:0}
 setupDesk(bill?'费用明细 · 排版账单':'申请材料 · 编排与目录',`<div class="paperArea"><section id="paperForm"></section><section class="printPreview"><div class="between"><b>${bill?'账单预览':'封面预览'}</b><span id="paperTotal"></span></div><div id="printPage"><img alt="排版预览" hidden></div><div id="paperFlip" class="flex"></div></section></div>`,'','paperDesk')
 renderPaper()
}
function paperField(k,title,ph='',type='text',max=60){
 const v=desk.data[k]
 const input=type==='currency'?`<select data-detail="currency">${['CNY','USD','HKD','EUR','SGD','GBP','JPY'].map(t=>`<option ${t===v?'selected':''}>${t}</option>`).join('')}</select>`:`<input data-detail="${k}" maxlength="${max}" value="${e(v)}" type="${type}" placeholder="${e(ph)}">`
 return editorField(title,input)
}
function renderPaper(){
 const d=desk,bill=d.kind==='invoice',form=$('#paperForm'),t=d.data
 const pair=(...a)=>`<div class="paperPair">${a.join('')}</div>`
 form.innerHTML=`<h2>${bill?'账单信息':'封面信息'}</h2>`+(bill?
  pair(paperField('title','标题'),paperField('code','编号','选填'))+
  pair(paperField('seller','提供方','名称'),paperField('buyer','接收方','名称'))+
  pair(paperField('date','日期','','date'),paperField('currency','币种','','currency'))+
  `<div class="between"><h2>费用项目</h2>${deBtn('append','添加一行','plus','min soft')}</div>
  <div class="invoiceLine heads"><span>项目名称</span><span>数量</span><span>未税单价</span><span>税率 %</span></div>`+
  t.rows.map((row,i)=>`<div class="invoiceLine">${['label','qty','price','tax'].map(k=>`<input type="${k==='label'?'text':'number'}" step="any" min="0" data-ix="${i}" data-col="${k}" aria-label="${k}" maxlength="50" value="${e(row[k])}" placeholder="${k==='label'?'填写项目':'0'}">`).join('')}${deIcon('dropRow-'+i,'trash-2','删除项目',t.rows.length===1)}</div>`).join('')+
  paperField('note','备注','选填','text',90)+`<p class="edDesc">按每行未税金额计算，税额四舍五入到小数点后两位。仅生成费用明细，不提供税务平台开票。</p>`:
  (w.op.cover?paperField('title','封面标题')+pair(paperField('author','姓名','选填'),paperField('contact','联系方式','选填')):'<p class="edDesc">已关闭封面。分节标题仍会生成 PDF 书签。</p>')+
  `<div class="between"><h2>分节标题与顺序</h2><small>${d.files.length} 份</small></div>`+
  d.files.map((f,i)=>`<div class="bundleLine flex"><b>${i+1}</b><div class="lineTxt"><input data-label="${i}" value="${e(t.labels[i])}" aria-label="分节标题" maxlength="90"><small class="cut">${e(f.name)}</small></div>${deIcon('fileUp-'+i,'arrow-up','上移',!i)}${deIcon('fileDown-'+i,'arrow-down','下移',i===d.files.length-1)}</div>`).join('')+`<p class="edDesc">导出时按实际页数写入页码。目录可点击跳转，原材料作为正文保留。</p>`)
 form.oninput=ev=>{
  const f=ev.target,r=f.dataset
  if(r.detail)t[r.detail]=f.value
  if(r.ix!=null)t.rows[+r.ix][r.col]=f.value
  if(r.label!=null)t.labels[+r.label]=f.value
  if(r.ix!=null)d.page=Math.floor(+r.ix/11)
  if(r.label!=null)d.page=Math.floor(+r.label/14)
  flagUnsaved();queuePaper()
 }
 queuePaper()
}
function queuePaper(){
 const d=desk,n=++d.seq
 clearTimeout(d.timer)
 if(d.kind==='application'&&!w.op.cover){
  $('.printPreview b').textContent='书签预览'
  $('#printPage').innerHTML=`<div class="empty">${d.data.labels.map((t,i)=>'<p>'+(i+1)+'　'+e(t)+'</p>').join('')}</div>`;return
 }
 d.timer=setTimeout(async()=>{
  try{
   const data=await ask('paperPreview',{id:d.kind,data:d.data,page:d.page})
   if(d!==desk||n!==d.seq)return
   d.page=data.page
   const img=$('#printPage img');img.src=data.url;img.hidden=false
   $('#paperTotal').textContent=data.total
   $('#paperFlip').innerHTML=deIcon('prev','chevron-left','上一页',!d.page)+`<span>${d.page+1} / ${data.pages}</span>`+deIcon('next','chevron-right','下一页',d.page===data.pages-1)
  }catch(err){if(d===desk){$('#paperTotal').textContent=err.message;$('#printPage img').hidden=true}}
 },170)
}
function paperAction(v){
 const d=desk,t=d.data,[cmd,s]=v.split('-'),i=Number(s)
 if(cmd==='next'||cmd==='prev'){d.page+=cmd==='prev'?-1:1;return queuePaper()}
 if(cmd==='append'){t.rows.push(billItem());d.page=Math.floor((t.rows.length-1)/11)}
 if(cmd==='dropRow')t.rows.splice(i,1)
 if(cmd==='fileUp'||cmd==='fileDown'){
  const j=i+(cmd==='fileUp'?-1:1)
  for(const list of [d.files,t.labels])list.splice(j,0,list.splice(i,1)[0])
 }
 flagUnsaved();renderPaper()
 if(cmd==='append')$('[data-ix="'+(t.rows.length-1)+'"]').focus()
}
