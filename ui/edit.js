const edNames={select:['选择','mouse-pointer-2'],text:['文字','type'],image:['图片','image'],signature:['签名','pen-line'],pen:['画笔','pencil'],highlight:['高亮','highlighter'],rect:['矩形','square'],redact:['脱敏','shield-check'],crop:['裁剪','crop'],field:['文本框','text-cursor-input'],check:['复选框','square-check'],toc:['书签','bookmark'],fill:['填写字段','text-cursor-input']}
const edHints={select:'选择对象后可移动，拖动右下角调整大小。',text:'在页面上点击或拖出文字区域，在右侧输入内容。',image:'从本机选择图片。拖动图片可移动，拖动右下角可缩放。',signature:'使用下方签字板，或导入签名图片。放到页面后可以拖动。',pen:'在页面上按住并拖动，可连续书写。',highlight:'拖过要标记的内容，可连续框选。',rect:'在页面上拖出一个矩形框。',redact:'拖出黑色区域。导出时删除框内页面内容，请另查附件和属性。',crop:'拖出希望保留的区域。裁剪不会删除被隐藏的内容。',field:'画出可填写的文本框，也可直接点选已有字段。',check:'单击页面添加复选框，也可直接点选已有字段。',toc:'点击标题可跳到对应页面。用缩进调整层级。',fill:'输入值将写入原有表单字段。'}
const edPalette=['#182a48','#235fce','#dc4434','#128165','#ffce3b','#ffffff']
const bound=(x,a=0,b=1)=>Math.min(b,Math.max(a,x))
const deBtn=(v,label,icon='',cl='min')=>btn('dispatch',v,label,icon,cl)
const deIcon=(v,ic,txt,off=false)=>ib('dispatch',v,ic,txt,off)
function modeColor(k){return desk.colors[k]||({highlight:'#ffce3b',rect:'#dc4434',pen:'#235fce'}[k]||'#182a48')}
function editData(){return {items:desk.items,toc:JSON.stringify(desk.toc)===desk.initial?null:desk.toc,version:desk.version}}
function createEditor(name){
 const d=desk
 const nav=Object.keys(edNames).filter(k=>k!=='fill').map(k=>deBtn('mode-'+k,...edNames[k],'editMode')).join('')
 setupDesk(name,`<div id="editTools">${nav}</div>
 <div class="edArea"><div id="edPages"><div class="edCaption">页面 · ${d.pages}</div><div id="thumbs"></div></div>
 <div id="edMiddle"><div id="edStage"><div id="sheet"><img draggable="false" alt="页面原件" id="sheetBase"><div id="edLayers"></div></div></div>
 <div class="edFoot flex">${deIcon('prev','chevron-left','上一页')}<input type="number" id="editPage" value="1" min="1" max="${d.pages}" aria-label="页码"> <span>/ ${d.pages}</span>${deIcon('next','chevron-right','下一页')}<i class="deskdivider"></i>${deIcon('minus','minus','缩小')}<button data-a="dispatch" data-v="fit" id="edScale" title="适应整页">100%</button>${deIcon('plus','plus','放大')}${deIcon('wide','maximize-2','适应宽度')}</div></div>
 <section id="inspector"></section></div>`,deIcon('undo','undo-2','撤销 Ctrl + Z')+deIcon('redo','redo-2','重做 Ctrl + Y')+deBtn('proof','预览本页','eye'),'editDesk')
 d.observer=new ResizeObserver(()=>requestAnimationFrame(sizeSheet));d.observer.observe($('#edStage'))
 $('#editPage').onchange=ev=>turnPage(bound(Math.round(+ev.target.value)-1,0,d.pages-1))
 const root=$('#thumbs')
 d.thumbs=new IntersectionObserver(entries=>{for(const q of entries)if(q.isIntersecting){
   const b=q.target;d.thumbs.unobserve(b)
   ask('image',{path:d.path,page:+b.dataset.p,small:true,password:w.op.password}).then(x=>{if(b.isConnected)b.querySelector('div').innerHTML=`<img draggable="false" src="${x.url}" alt="">`}).catch(()=>{})
 }},{root,rootMargin:'160px'})
 root.innerHTML=Array.from({length:d.pages},(_,i)=>`<button data-p="${i}" ${act('dispatch','page-'+i)}><div></div><span>${i+1}</span></button>`).join('')
 for(const b of root.children)d.thumbs.observe(b)
 const layer=$('#edLayers')
 layer.onpointerdown=beginGesture;layer.onpointermove=dragGesture;layer.onpointerup=endGesture;layer.onpointercancel=endGesture
}
function sizeSheet(){
 if(!desk?.paper||!$('#edStage'))return
 const p=desk.paper,space=$('#edStage'),page=$('#sheet')
 let ratio=Math.min((space.offsetWidth-48)/p.width,(space.offsetHeight-42)/p.height)
 let width=Math.max(55,desk.zoom*(desk.fitWidth?space.offsetWidth-64:p.width*ratio))
 page.style.width=width+'px';page.style.height=width*p.height/p.width+'px'
 $('#edScale').textContent=Math.round(100*width/p.width)+'%'
 desk.scale=width/p.width;paintLayers()
}
async function turnPage(n){
 const d=desk
 if(n<0||n>=d.pages||d.busy)return
 d.busy=true;d.drag=null
 try{
 let paper=await ask('editorPage',{path:d.path,page:n,password:w.op.password,version:d.version})
 if(d!==desk)return
 d.page=n;d.paper=paper;d.selected=null;$('#editPage').value=n+1
 $('#sheetBase').src=paper.url
 $('#thumbs .current')?.classList.remove('current')
 const b=$('#thumbs').children[n];b.classList.add('current');b.scrollIntoView({block:'nearest'})
 $('#desk [data-v="prev"]').disabled=!n;$('#desk [data-v="next"]').disabled=n===d.pages-1
 $('#edStage').scrollTo(0,0);sizeSheet();inspector()
 }finally{d.busy=false}
}
function snapState(){return {items:desk.items.map(x=>({...x})),toc:desk.toc.map(t=>[...t]),p:desk.page}}
function rememberEdit(){
 const d=desk;d.undo.push(snapState());if(d.undo.length>60)d.undo.shift()
 d.redo=[];flagUnsaved();updateEd()
}
function updateEd(){
 const d=desk
 $('#desk [data-v="undo"]').disabled=!d.undo.length;$('#desk [data-v="redo"]').disabled=!d.redo.length
 $('#desk [data-v="save"]').disabled=!d.items.length&&JSON.stringify(d.toc)===d.initial
 $('#desk [data-v="proof"]').disabled=$('#desk [data-v="save"]').disabled
 const marked=new Set(d.items.map(t=>t.p))
 $$('#thumbs .marked').forEach(b=>b.classList.remove('marked'));marked.forEach(p=>$('#thumbs').children[p]?.classList.add('marked'))
}
async function undoEdit(v){
 const d=desk,st=d[v].pop()
 if(!st)return
 d[v==='undo'?'redo':'undo'].push(snapState());d.items=st.items;d.toc=st.toc;d.selected=null
 if(st.p!==d.page)await turnPage(st.p)
 else{paintLayers();inspector()}
}
function objectHTML(a,i){
 const d=desk,k=a.k,sel=a===d.selected,fields=k==='check'||k==='field'||k==='fill',s=d.scale
 const pos=`left:${a.x*100}%;top:${a.y*100}%;width:${a.w*100}%;height:${a.h*100}%;--cl:${a.color||'#235fce'};--pt:${s*(a.weight||1)}px;`
 let body=''
 if(k==='text'){
  const lines=a.value.split('\n'),ctx=(d.measure??=document.createElement('canvas').getContext('2d'))
  ctx.font='100px "Microsoft YaHei"'
  const factor=Math.max(.01,...lines.map(x=>ctx.measureText(x).width/100))
  const px=bound(Math.min(a.size*s,a.w*d.paper.width*s/factor,a.h*d.paper.height*s/(lines.length*1.35)),1,850)
  body=`<div style="font-size:${px}px">${e(a.value||'输入文字')}</div>`
 }
 if(k==='image'||k==='signature')body=`<img draggable="false" src="${a.value}" alt="${edNames[k][0]}">`
 if(k==='pen')body=`<svg viewBox="0 0 100 100" width="100%" height="100%" preserveAspectRatio="none"><polyline points="${a.points.map(pt=>pt.map(v=>(v*100).toFixed(2)).join(',')).join(' ')}" fill="none" stroke="${a.color}" stroke-width="${a.weight*s}" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke"/></svg>`
 if(fields)body=`<div style="font-size:${Math.min(18,Math.max(6,a.h*d.paper.height*s*.6))}px">${k==='check'||a.check?(a.value?'✓':''):e(a.value||a.title)}</div>`
 return `<div class="edObj kind-${k}${sel?' sel':''}" style="${pos}" data-obj="${i}" title="${e(a.title||edNames[k][0])}">${body}${sel&&k!=='fill'?'<i class="handle"></i>':''}</div>`
}
function paintLayers(){
 const d=desk;if(!d?.paper)return
 const el=$('#edLayers')
 el.dataset.mode=d.mode
 let s=''
 d.paper.widgets.forEach((a,i)=>{if(!d.items.some(t=>t.ref===a.ref&&t.p===a.p))s+=objectHTML(a,-1-i)})
 d.items.forEach((a,i)=>{if(a.p===d.page)s+=objectHTML(a,i)})
 if(d.drag?.draft)s+=objectHTML(d.drag.draft,'new')
 el.innerHTML=s
}
function edPoint(ev,el=$('#edLayers')){
 const box=el.getBoundingClientRect();return [bound((ev.clientX-box.left)/box.width),bound((ev.clientY-box.top)/box.height)]
}
function beginGesture(ev){
 const d=desk;if(ev.button||d.busy||!d.paper||d.drag)return
 const el=ev.target.closest('[data-obj]'),[x,y]=edPoint(ev),k=d.mode
 if(el&&k!=='pen'&&(!['pen','redact','crop','highlight'].includes(k)||ev.target.classList.contains('handle'))){
  const i=Number(el.dataset.obj),a=i<0?d.paper.widgets[-1-i]:d.items[i]
  d.selected=a
  if(k==='toc')d.mode='select'
  if(a.k!=='fill')d.drag={x,y,orig:{...a},a,resize:ev.target.classList.contains('handle')}
  paintLayers();inspector()
 }else{
  d.selected=null
  if(['select','signature','image','toc'].includes(k)){paintLayers();inspector();return}
  d.drag={x,y,k,pts:[[x,y]]};paintLayers()
 }
 if(d.drag){$('#edLayers').setPointerCapture(ev.pointerId);ev.preventDefault()}
}
function dragGesture(ev){
 const d=desk,t=d?.drag;if(!t)return
 let [x,y]=edPoint(ev),dx=x-t.x,dy=y-t.y
 if(t.a){
  if(!t.moved&&Math.abs(dx)+Math.abs(dy)<.002)return
  if(!t.moved){rememberEdit();t.moved=true}
  const a=t.a,q=t.orig
  if(t.resize){
   let w=bound(q.w+dx,.012,1-q.x),h=bound(q.h+dy,.012,1-q.y)
   if(['image','signature','check'].includes(a.k)){
    const factor=Math.min(Math.max(w/q.w,h/q.h),(1-q.x)/q.w,(1-q.y)/q.h)
    w=q.w*factor;h=q.h*factor
   }
   Object.assign(a,{w,h})
  }else Object.assign(a,{x:bound(q.x+dx,0,1-q.w),y:bound(q.y+dy,0,1-q.h)})
 }else{
  const k=t.k
  if(k==='pen')t.pts.push([x,y])
  let x0=Math.min(x,t.x),y0=Math.min(y,t.y),x1=Math.max(x,t.x),y1=Math.max(y,t.y)
  if(k==='pen'){
   for(const [a,b] of t.pts){x0=Math.min(x0,a);y0=Math.min(y0,b);x1=Math.max(x1,a);y1=Math.max(y1,b)}
  }
  let width=Math.max(.003,x1-x0),height=Math.max(.003,y1-y0)
  const a={p:d.page,k,x:Math.min(1-width,x0),y:Math.min(1-height,y0),w:width,h:height,color:modeColor(k),weight:d.weight,size:d.size,value:''}
  if(k==='pen')a.points=t.pts.map(([px,py])=>[bound((px-a.x)/width),bound((py-a.y)/height)])
  t.draft=a
 }
 paintLayers()
}
function endGesture(ev){
 const d=desk,t=d?.drag;if(!t)return
 dragGesture(ev);d.drag=null
 if(t.a)return
 let a=t.draft;if(!a)return
 let k=a.k
 if((a.w<.012||a.h<.009)&&k!=='pen'){
  if(!['text','field','check'].includes(k)){paintLayers();return note('请在页面上按住鼠标拖出范围。')}
  a.w=.28;a.h=Math.min(.15,Math.max(.044,d.size*1.6/d.paper.height))
 }
 if(k==='check'||k==='field'){
  const names=new Set([...d.items,...d.paper.widgets].map(x=>x.title));let n=1
  do{a.title=(k==='check'?'勾选':'填写')+n++}while(names.has(a.title))
  if(k==='check'){a.w=Math.min(.18,18/d.paper.width);a.h=Math.min(.18,18/d.paper.height);a.value=false}
 }
 a.x=Math.min(a.x,1-a.w);a.y=Math.min(a.y,1-a.h)
 addObject(a)
 if(k==='text'||k==='field'){const input=$(k==='field'?'#edTitle':'#edValue');input?.focus();input?.select()}
}
function addObject(a){
 const d=desk;rememberEdit()
 if(a.k==='crop')d.items=d.items.filter(t=>t.p!==a.p||t.k!=='crop')
 d.items.push(a);d.selected=a
 if(!['pen','highlight','redact'].includes(a.k))d.mode='select'
 paintLayers();inspector()
}
function placeArt(art,kind){
 if(!art||!desk)return
 let w=kind==='image'?.42:.25,h=w/desk.paper.height*desk.paper.width/art.ratio
 if(h>.6){w*=.6/h;h=.6}
 addObject({k:kind,p:desk.page,x:(1-w)/2,y:(1-h)/2,w,h,value:art.url})
}
