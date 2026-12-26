function outline4(){
 const sample='季度例会\n  会前准备\n    确认议程\n    汇总数据\n  会议现场\n    项目进度\n    下月预算\n  会后跟进\n    分配任务\n    发送纪要'
 popup('思维导图',`<div class="tree4"><div><b>分级提纲</b><p>首行为主题。每行一个节点，用 Tab 或两个空格增加一级。</p><textarea id="d4Text" spellcheck="false" aria-label="分级提纲">${sample}</textarea></div><div id="mapFrame"><canvas id="inkCanvas"></canvas></div></div><div id="inkInfo">编辑左侧提纲，预览会同步更新。</div>`,'inkModal',`<span id="d4Out" class="cut">${e(dOut||'默认保存位置')}</span>${dButton('out','更改','folder-open','min')}<div style="flex:1"></div><span id="inkOpen" hidden>${dButton('open','打开位置','folder-open','min')}</span>${dButton('outlineCopy','复制提纲','copy')}${dButton('copy','复制图片','copy')}${dButton('save','保存图片','save','primary')}`)
 ink4={};const ta=$('#d4Text'),canvas=$('#inkCanvas')
 ta.onkeydown=ev=>{if(ev.key==='Tab'&&!ev.shiftKey){ev.preventDefault();ta.setRangeText('  ',ta.selectionStart,ta.selectionEnd,'end');ta.oninput()}}
 ta.oninput=()=>{
  const ctx=canvas.getContext('2d'),lines=ta.value.replace(/\t/g,'  ').split('\n').filter(x=>x.trim())
  const chain=[],nodes=[],widths=[],colors=['#2d67c9','#12836f','#8662c7','#c46b1a','#bd4b68'];let branch=0
  const status=$('#inkInfo'),save=$$('.inkModal .popfoot [data-v="save"],.inkModal .popfoot [data-v="copy"]')
  function error(t){save.forEach(b=>b.disabled=true);status.textContent=t;canvas.width=1;canvas.height=1}
  if(!lines.length||lines.length>120)return error('请填写 1 到 120 行内容。')
  for(let i=0;i<lines.length;i++){
   let line=lines[i],level=i?Math.max(1,Math.floor(line.match(/^ */)[0].length/2)):0,name=line.trim()
   if(level>chain.length||level>7)return error('第 '+(i+1)+' 行的缩进跳级或超过 8 层，请调整。')
   if(name.length>36)return error('第 '+(i+1)+' 行超过 36 字，请拆分节点。')
   const parent=chain[level-1],color=level===1?colors[branch++%colors.length]:parent?.color||'#152e58'
   const node={name,parent,level,kids:[],color}
   ctx.font='600 24px Microsoft YaHei';node.width=Math.ceil(ctx.measureText(name).width)+55
   widths[level]=Math.max(widths[level]||0,node.width)
   if(parent)parent.kids.push(node)
   chain.length=level;chain.push(node);nodes.push(node)
  }
  let y=60
  function place(node){
   node.x=widths.slice(0,node.level).reduce((a,w)=>a+w+95,50)
   if(!node.kids.length){node.y=y;y+=87}
   else{node.kids.forEach(place);node.y=(node.kids[0].y+node.kids.at(-1).y)/2}
  }
  place(nodes[0])
  const W=widths.reduce((a,w)=>a+w+95,10),H=y-26
  if(W*H>24000000)return error('画布过大，请缩短提纲。')
  canvas.width=W;canvas.height=H;ctx.fillStyle='white';ctx.fillRect(0,0,W,H)
  ctx.font='600 24px Microsoft YaHei';ctx.textBaseline='middle'
  for(const n of nodes){
   const p=n.parent;ctx.strokeStyle=n.color;ctx.lineWidth=2.8
   if(p){
    const start=p.x+p.width,mid=(start+n.x)/2
    ctx.beginPath();ctx.moveTo(start,p.y);ctx.bezierCurveTo(mid,p.y,mid,n.y,n.x,n.y);ctx.stroke()
   }
   ctx.fillStyle=n.level>1?n.color+'11':n.color;ctx.beginPath();ctx.roundRect(n.x,n.y-29,n.width,58,14);ctx.fill()
   if(n.level>1){ctx.lineWidth=1.2;ctx.stroke()}
   ctx.fillStyle=n.level>1?'#193654':'#fff';ctx.fillText(n.name,n.x+27,n.y)
  }
  save.forEach(b=>b.disabled=false);status.textContent=lines.length+' 个节点 · 复制提纲可保留可编辑文本，图片导出为 PNG。'
 }
 ta.oninput();ta.focus();ta.select()
}
