function editorField(title,html){return `<label class="edField"><span>${title}</span>${html}</label>`}
function inspector(){
 const d=desk,a=d.selected,m=d.mode,k=a?.k||m,host=$('#inspector')
 if(!host)return
 $$('.editMode').forEach(b=>b.classList.toggle('chosen',b.dataset.v==='mode-'+m))
 updateEd()
 let content=`<div class="between"><h2>${edNames[k][0]}${k==='signature'&&!a?' · 手写':''}</h2>${a?deIcon('delete','trash-2',k==='fill'?'还原字段':'删除对象'):''}</div>
 <p class="edDesc">${e(a&&['image','signature','rect','text','pen','highlight'].includes(k)?'拖动对象调整位置，用右下角手柄缩放。':edHints[k])}</p>`
 if(!a&&k==='select')content+=`<div class="edStart">${[['text','添加文字'],['signature','手写签名'],['field','设计表单'],['toc','管理书签']].map(([key,t])=>deBtn('mode-'+key,t,edNames[key][1],'min')).join('')}</div>`
 if(k==='toc'){
  content+=`<div class="edBook">${deBtn('bookmark','添加当前页','plus','soft full')}
  ${d.toc.map(([l,t,n],i)=>`<div class="edBookRow" style="margin-left:${Math.min(5,l-1)*10}px">
  <div class="flex"><input maxlength="200" aria-label="书签名" data-tree="${i}" value="${e(t)}"><input type="number" min="1" max="${d.pages}" aria-label="目标页" data-leaf="${i}" value="${n}"></div>
  <div class="between">${deIcon('goto-'+i,'eye','查看此页',n<1)}${deIcon('rise-'+i,'arrow-up','上移',!i)}${deIcon('fall-'+i,'arrow-down','下移',i===d.toc.length-1)}${deIcon('left-'+i,'chevron-left','减少缩进',l===1)}${deIcon('right-'+i,'chevron-right','增加缩进',!i||l>d.toc[i-1][0])}${deIcon('erase-'+i,'trash-2','删除')}</div></div>`).join('')||'<p class="edDesc">文件还没有书签。</p>'}</div>`
 }else{
  if(a&&['field','check'].includes(k))content+=editorField('字段名称',`<input id="edTitle" maxlength="100" value="${e(a.title)}">`)
  if(a&&(['text','field','fill','check'].includes(k))){
   if(k==='check'||a.check)content+=`<label class="tick flex"><input type="checkbox" id="edValue" ${a.value?'checked':''}> ${e(a.title)} · 已勾选</label>`
   else content+=editorField(k==='fill'?e(a.title):k==='text'?'文字内容':'默认内容',k==='text'?`<textarea id="edValue" maxlength="4000" rows="3" placeholder="输入文字，回车换行">${e(a.value)}</textarea>`:`<input id="edValue" maxlength="1000" value="${e(a.value)}">`)
  }
  if(['text','pen','rect','highlight'].includes(k)||k==='signature'&&!a){
   content+=editorField('颜色',`<div class="edPalette">${edPalette.map(x=>`<button ${act('dispatch','color-'+x)} style="--sw:${x}" aria-label="${x}" class="${x===(a?.color||modeColor(k))?'on':''}"></button>`).join('')}</div>`)
  }
  if(['text','pen','rect'].includes(k)||k==='signature'&&!a){
   const text=k==='text',n=text?(a?.size||d.size):(a?.weight||d.weight)
   content+=editorField(text?'字号上限':'线条粗细',`<div class="flex"><input id="edWeight" type="range" min="${text?6:1}" max="${text?88:12}" value="${n}"><b id="edWeightN">${n} pt</b></div>`)
  }
  if(k==='signature'&&!a){
   content+=`<div id="padBox"><canvas id="inkPad" width="840" height="420"></canvas><span>在这里手写</span></div>
   <div class="between"><button ${act('dispatch','lastStroke')}>撤回一笔</button><button ${act('dispatch','clearPad')}>清空</button></div>
   ${deBtn('sign','放到当前页','plus','primary full')}${deBtn('loadSign','导入签名图片','image','full')}
   <p class="edDesc">仅添加图形。签名不会保存为模板，也不含数字证书。</p>`
  }
  if(k==='image'&&!a)content+=deBtn('loadImage','选择本机图片','image-up','soft full')
  if(k==='crop'&&a)content+=deBtn('cropAll','应用到所有页','layers','soft full')
  if(a&&k!=='fill'&&k!=='crop')content+=deBtn('copyObj','复制对象','copy','full min')
  const list=d.items.map((x,i)=>[x,i]).filter(([x])=>x.p===d.page)
  content+=`<section class="edList"><div class="between"><b>当前页对象</b><small>${list.length}</small></div>
  ${list.map(([t,i])=>`<button ${act('dispatch','pick-'+i)} class="flex ${t===a?'chosen':''}">${svg(edNames[t.k][1],16)}<span class="cut">${e(t.title||(t.k==='text'?t.value:'')||edNames[t.k][0])}</span></button>`).reverse().join('')||'<p class="edDesc">点击上方工具添加内容。</p>'}</section>`
 }
 host.innerHTML=content
 host.oninput=ev=>{
  const f=ev.target,v=f.value
  if(f.dataset.tree!=null||f.dataset.leaf!=null){
   if(!f.dataset.mark){rememberEdit();f.dataset.mark='y'}
   const title=f.dataset.tree!=null;d.toc[+(f.dataset.tree??f.dataset.leaf)][title?1:2]=title?v:Number(v);updateEd();return
  }
  const range=f.id==='edWeight',prop=range?(k==='text'?'size':'weight'):f.id==='edTitle'?'title':'value'
  let value=f.type==='checkbox'?f.checked:range?+v:v
  if(range){d[prop]=value;$('#edWeightN').textContent=value+' pt'}
  if(!a)return
  if(!f.dataset.mark||f.type==='checkbox'){rememberEdit();f.dataset.mark='y'}
  if(a.k==='fill'&&!d.items.includes(a)){
   d.items.push(a)
   d.paper.widgets=d.paper.widgets.map(z=>z===a?{...z}:z)
  }
  a[prop]=value;paintLayers();updateEd()
  const caption=$('#inspector .edList .chosen span')
  if(caption)caption.textContent=a.title||a.value||edNames[k][0]
 }
 host.onfocusout=ev=>{delete ev.target.dataset.mark}
 if($('#inkPad'))setupInk()
}
function setupInk(){
 const pad=$('#inkPad'),d=desk
 if(!d.lines)d.lines=[]
 let current=null
 pad.onpointerdown=ev=>{
  if(ev.button)return
  current={color:modeColor('signature'),weight:d.weight,pts:[edPoint(ev,pad)]}
  d.lines.push(current);pad.setPointerCapture(ev.pointerId);flagUnsaved();drawInk()
 }
 pad.onpointermove=ev=>{if(current){current.pts.push(edPoint(ev,pad));drawInk()}}
 pad.onpointerup=pad.onpointercancel=()=>{current=null}
 drawInk()
}
function drawInk(){
 const canvas=$('#inkPad'),ctx=canvas.getContext('2d')
 ctx.clearRect(0,0,canvas.width,canvas.height)
 $('#padBox span').hidden=!!desk.lines.length
 $('#desk [data-v="sign"]').disabled=!desk.lines.length
 for(const l of desk.lines){
  ctx.lineJoin='round';ctx.lineCap='round';ctx.strokeStyle=l.color;ctx.lineWidth=l.weight*3
  ctx.beginPath()
  for(const [x,y] of l.pts)ctx.lineTo(x*canvas.width,y*canvas.height)
  ctx.stroke()
 }
}
function finishInk(){
 const c=$('#inkPad'),ctx=c.getContext('2d'),w=c.width,h=c.height,px=ctx.getImageData(0,0,w,h).data
 let x0=w,x1=0,y0=h,y1=0
 for(let i=3;i<px.length;i+=4)if(px[i]){
  let x=(i>>2)%w,y=Math.floor((i>>2)/w);x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y)
 }
 if(x1-x0<5||y1-y0<2)return note('请先在签字板上书写。')
 const out=document.createElement('canvas');out.width=x1-x0+10;out.height=y1-y0+10
 out.getContext('2d').drawImage(c,5-x0,5-y0);desk.lines=[]
 placeArt({url:out.toDataURL('image/png'),ratio:out.width/out.height},'signature')
}
async function editAction(v){
 const d=desk,a=d.selected,[cmd,val]=v.split('-'),i=Number(val)
 if(d.busy)return
 if(cmd==='proof'){
  const n=d.page
  const p=await ask('editorPage',{path:d.path,password:w.op.password,page:n,version:d.version,data:editData()})
  return popup('预览第 '+(n+1)+' 页',`<div class="reader"><img src="${p.url}" alt="导出预览"></div>`,'viewer',btn('zoom','','放大 / 适应','zoom-in')+btn('close','','返回编辑','','primary'))
 }
 if(cmd==='mode'){
  if(d.lines?.length&&val!=='signature')return note('请先把签名放到页面，或清空签字板。')
  d.mode=val;d.selected=null;paintLayers();inspector();$('#inspector').scrollTop=0;return
 }
 if(cmd==='page'||cmd==='prev'||cmd==='next')return turnPage(cmd==='page'?i:d.page+(cmd==='prev'?-1:1))
 if(cmd==='undo'||cmd==='redo')return undoEdit(cmd)
 if(['fit','wide','minus','plus'].includes(cmd)){
  if(['fit','wide'].includes(cmd)){d.zoom=1;d.fitWidth=cmd==='wide'}
  else d.zoom=bound(d.zoom*(cmd==='plus'?1.25:.8),.5,4)
  return sizeSheet()
 }
 if(cmd==='lastStroke'||cmd==='clearPad'){if(cmd==='clearPad')d.lines=[];else d.lines.pop();drawInk();return}
 if(cmd==='sign')return finishInk()
 if(cmd==='loadImage'||cmd==='loadSign')return placeArt(await ask('artwork'),cmd==='loadSign'?'signature':'image')
 if(cmd==='color'){
  d.colors[a?.k||d.mode]=val
  if(a){rememberEdit();a.color=val}
 }
 if(cmd==='goto')return turnPage(d.toc[i][2]-1)
 if(['bookmark','rise','fall','left','right','erase'].includes(cmd)){
  rememberEdit();const list=d.toc
  if(cmd==='bookmark')list.push([1,'第 '+(d.page+1)+' 页',d.page+1,-1])
  if(cmd==='erase')list.splice(i,1)
  if(cmd==='rise'||cmd==='fall')list.splice(i+(cmd==='rise'?-1:1),0,list.splice(i,1)[0])
  if(cmd==='left'||cmd==='right')list[i][0]+=cmd==='right'?1:-1
  list.forEach((t,j)=>{t[0]=Math.min(t[0],j?list[j-1][0]+1:1)})
 }
 if(cmd==='delete'&&a){
  if(d.items.includes(a)){rememberEdit();d.items.splice(d.items.indexOf(a),1)}
  d.selected=null;d.mode='select'
 }
 if(cmd==='pick'){d.mode='select';d.selected=d.items[i];$('#inspector').scrollTop=0}
 if(cmd==='copyObj'&&a){
  const clone={...a,x:Math.min(1-a.w,a.x+.025),y:Math.min(1-a.h,a.y+.04)}
  if(a.title){let j=1;while(d.items.some(t=>t.title===clone.title))clone.title=a.title+'_'+j++}
  return addObject(clone)
 }
 if(cmd==='cropAll'&&a){
  if(d.pages>2900)return note('页数较多，请改用批量裁剪。')
  rememberEdit();d.items=d.items.filter(t=>t.k!=='crop')
  for(let p=0;p<d.pages;p++)d.items.push(p===d.page?a:{...a,p})
  note('已按同一比例应用到 '+d.pages+' 页，可撤销。')
 }
 paintLayers();inspector()
 if(cmd==='bookmark'){const el=$('[data-tree="'+(d.toc.length-1)+'"]');el.focus();el.select()}
}
