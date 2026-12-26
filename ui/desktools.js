const dButton=(v,t,ic='',cls='')=>btn('desk4',v,t,ic,cls)
let dOut='',recentDeskFile='',ink4=null
const dFolder=()=>`<div class="d4Path"><div class="between"><b>保存位置</b>${dButton('out','更改','folder-open','min')}</div><div class="pathText" id="d4Out">${e(dOut||'PDF工具目录下的「PDF工具结果」文件夹')}</div></div>`
function startDesk4(id){
 dOut=opts.out||''
 if(id==='calc')return showCalc4()
 if(id==='snap'||id==='chalk')return popup(id==='snap'?'截图与标注':'白板与导图',`<div class="flex subTools5 deskTabs5">${['snap','chalk'].map(k=>`<button ${act('tool',k)} class="${id===k?'chosen':''}">${subNames[k]}</button>`).join('')}</div><div class="d4Tiles">${[
 ['board','scan-line','框选并标注','画笔、荧光笔、矩形框'],
 ['blank','pen-line','空白画板','随手写画，保存为图片'],
 ['zoom','zoom-in','局部放大','放大选区，查看细节'],
 ['outline','workflow','思维导图','输入提纲，生成分支图'],
 ['shot','scan-text','截图识别','提取文字，逐行校对'],['pick','palette','屏幕取色','吸取颜色，复制色值']
 ].filter(([k])=>['board','shot','pick'].includes(k)===(id==='snap')).map(([k,i,n,t])=>`<button ${act('desk4',k)}>${svg(i,23)}<b>${n}</b><small>${t}</small></button>`).join('')}</div><div class="quiet">框选时主窗口会暂时隐藏。按 Esc 取消。截图只在本机处理。</div>`,'',dButton('mag','系统放大镜','external-link','min')+dButton('sys','系统截图','external-link','min'))
 const mic=id==='mic'
 popup(mic?'录音':'屏幕录制',`<div class="d4Intro flex">${iconCol(mic?'audio-lines':'monitor','#2868d6',45)}<div class="lineTxt"><b>${mic?'录制默认麦克风':'框选一个屏幕区域'}</b><small>${mic?'保存 WAV，完成后可直接转写':'松开鼠标开始录制，按 Esc 取消框选'}</small></div></div>
 ${mic?'':`<div class="d4Fmt"><label><input type="radio" name="movie4" value="mp4" checked> MP4 视频<small>15 帧 / 秒 · 适合操作演示</small></label><label><input type="radio" name="movie4" value="gif"> GIF 动图<small>10 帧 / 秒 · 适合短演示</small></label></div><label class="flex tick"><input type="checkbox" checked id="d4Pointer">用蓝点显示鼠标位置</label><label class="flex tick" id="d4VoiceLabel"><input type="checkbox" id="d4Voice">同时录制麦克风</label>`}
 ${dFolder()}<div class="quiet">${mic?'点开始后启用默认麦克风。':'仅录制选区，默认静音。录制前请收起敏感信息和消息通知。'}使用悬浮条暂停或停止并保存。</div>`,'',btn('close','','取消')+dButton(mic?'wav':'movie',mic?'开始录音':'框选并录制',mic?'audio-lines':'scan-line','primary'))
 $$('[name=movie4]').forEach(i=>i.onchange=()=>{$('#d4VoiceLabel').hidden=i.value==='gif';$('#d4Voice').disabled=i.value==='gif'})
}
async function desk4Action(k,el){
 if(k==='out'){
  const path=await ask('folder',{dir:dOut});if(path){dOut=path;$('#d4Out').textContent=path}return
 }
 if(['movie','wav','board','zoom'].includes(k)){
  const kind=k==='movie'?$('[name=movie4]:checked').value:k
  const req={kind,out:dOut,pointer:!!$('#d4Pointer')?.checked,audio:kind==='mp4'&&$('#d4Voice').checked}
  await ask('grab4',req);dismiss();return
 }
 if(k==='pick'){dismiss();return systemTool('pick')}
 if(k==='outline')return outline4()
 if(k==='outlineCopy'){await ask('copy',{text:$('#d4Text').value});$('#inkInfo').textContent='已复制缩进提纲';return}
 if(k==='blank')return drawBoard4('')
 if(k==='shot')return startShot()
 if(['sys','mag'].includes(k)){dismiss();return ask('native',{id:k==='mag'?'chalk':'snap'})}
 if(k==='open')return ask('open4')
 if(k.startsWith('send-')){
  const id=k.slice(5),m=await ask('meta',{id,files:[recentDeskFile]})
  if(m.files.length)await startTool(id,m.files)
  return
 }
 if(k==='sum'){
  let str=await ask('calc4',{expr:$('#dExpr').value});$('#dAnswer').textContent=str;$('#dExpr').focus();$('#dExpr').select();return
 }
 if(k==='copyval'){await ask('copy',{text:$('#dAnswer').textContent});$('#dAnswer').title='已复制';el.textContent='已复制';return}
 if(!ink4)return
 if(k==='undo'){ink4.strokes.pop();ink4.paint();return}
 if(k==='reset'){ink4.strokes.length=0;ink4.paint();return}
 if(['pen','highlight','box'].includes(k)){
  ink4.mode=k;$$('.d4Pens button').forEach(x=>x.classList.toggle('sel',x===el));return
 }
 if(['in','less'].includes(k)){ink4.zoom=Math.max(1,Math.min(5,ink4.zoom+(k==='in'?.5:-.5)));ink4.resize();return}
 if(['save','copy','ocr'].includes(k)){
  const res=await ask('canvas4',{mode:k,png:$('#inkCanvas').toDataURL('image/png'),out:dOut,options:ownOptions()})
  if(k==='ocr'){dismiss();return}
  $('#inkInfo').textContent=k==='copy'?'图片已复制':'已保存到 '+res
  $('#inkInfo').title=$('#inkInfo').textContent
  if(k==='save')$('#inkOpen').hidden=false
 }
}
function desk4Receive(d){
 if(d.error)return popup('未能完成操作',`<p class="quiet">${e(d.error)}</p>`,'',btn('close','','关闭'))
 if(d.cancel)return
 if(d.png)return d.kind==='color'?pickPoint5(d.png):drawBoard4(d.png,d.kind==='zoom')
 if(d.file){
  recentDeskFile=d.file
  popup('录制已保存',`<div class="d4Intro flex">${iconCol('circle-check','#188365',42)}<div class="lineTxt"><b>${e(d.file.split(/[\\/]/).pop())}</b><small class="pathText">${e(d.file)}</small></div></div>${d.msg?`<p>${e(d.msg)}</p>`:''}<div class="flex wrap">${d.kind==='gif'?dButton('send-recode','提取一帧','image-up'):dButton('send-cutvideo','截取片段','scaling')+dButton('send-trans','转换格式','arrow-right')+(d.kind==='wav'||d.kind==='mp4'?dButton('send-subtitle','转写字幕','audio-lines'):'')}</div>`,'',btn('close','','完成')+dButton('open','结果目录','folder-open')+b5('recent','在此预览','eye','primary'))
 }
}
async function drawBoard4(src,zoom=false){
 const img=new Image()
 if(src){img.src=src;await img.decode()}
 popup('画板与标注',`<div class="between wrap d4Tools"><div class="d4Pens flex">${dButton('pen','画笔','pen-line','sel min')}${dButton('highlight','荧光笔','highlighter','min')}${dButton('box','矩形','square','min')}</div><div class="flex"><input type="color" id="inkColor" aria-label="画笔颜色" value="#e94152"><input id="inkSize" type="range" min="1" max="18" value="4" title="线宽">${dButton('undo','撤销','undo-2','min')}${dButton('reset','清空','','min')}</div><div class="flex">${ib('desk4','less','zoom-out','缩小')}<span id="inkScale">100%</span>${ib('desk4','in','zoom-in','放大')}</div></div><div id="inkStage"><canvas id="inkCanvas"></canvas></div><div class="between"><p id="inkInfo" class="cut">手绘内容将和底图一起保存为 PNG。缩放只影响预览。</p><span id="inkOpen" hidden>${dButton('open','打开位置','folder-open','min')}</span></div>`,'inkModal',`<span id="d4Out" class="cut">${e(dOut||'默认保存位置')}</span>${dButton('out','更改','folder-open','min')}<div style="flex:1"></div>${dButton('ocr','识别文字','scan-text')}${dButton('copy','复制','copy')}${dButton('save','保存图片','save','primary')}`)
 const can=$('#inkCanvas'),stage=$('#inkStage'),ctx=can.getContext('2d')
 can.width=src?img.width:1600;can.height=src?img.height:900
 const b=ink4={strokes:[],zoom:zoom?2:1,mode:'pen'}
 b.resize=()=>{let ratio=Math.min((stage.clientWidth-12)/can.width,(stage.clientHeight-12)/can.height,src?1.5:1)*b.zoom;can.style.width=can.width*ratio+'px';$('#inkScale').textContent=Math.round(b.zoom*100)+'%'}
 b.paint=()=>{
  ctx.clearRect(0,0,can.width,can.height);ctx.fillStyle='#fff';ctx.fillRect(0,0,can.width,can.height);if(src)ctx.drawImage(img,0,0)
  for(let s of b.strokes){
   const p=s.points,first=p[0],last=p[p.length-1];ctx.save();ctx.lineCap=ctx.lineJoin='round';ctx.strokeStyle=s.color;ctx.lineWidth=s.width
   if(s.mode==='highlight'){ctx.globalAlpha=.35;ctx.lineWidth*=5}
   if(s.mode==='box')ctx.strokeRect(...first,last[0]-first[0],last[1]-first[1])
   else{ctx.beginPath();ctx.moveTo(...first);for(const x of p)ctx.lineTo(...x);ctx.lineTo(last[0]+.1,last[1]+.1);ctx.stroke()}
   ctx.restore()
  }
 }
 const point=ev=>{const r=can.getBoundingClientRect();return [(ev.clientX-r.left)*can.width/r.width,(ev.clientY-r.top)*can.height/r.height]}
 let s
 can.onpointerdown=ev=>{
  if(ev.button!==0)return
  can.setPointerCapture(ev.pointerId);s={mode:b.mode,color:$('#inkColor').value,width:+$('#inkSize').value*can.width/can.clientWidth,points:[point(ev)]};b.strokes.push(s);b.paint()
 }
 can.onpointermove=ev=>{if(s){s.points.push(point(ev));b.paint()}}
 can.onpointerup=can.onpointercancel=()=>s=null
 b.resize();b.paint();b.ro=new ResizeObserver(()=>{if(can.isConnected)b.resize()});b.ro.observe(stage)
}
modal.addEventListener('close',()=>{if(ink4&&!$('#inkCanvas')){ink4.ro?.disconnect();ink4=null}})
function showCalc4(){
 const units={'长度':{'毫米':.001,'厘米':.01,'米':1,'千米':1000,'英寸':.0254,'英尺':.3048},'面积':{'平方米':1,'平方厘米':.0001,'公顷':10000,'亩':666.6666666667},'重量':{'克':.001,'千克':1,'斤':.5,'吨':1000,'磅':.45359237},'存储':{'B':1,KiB:1024,MiB:1048576,GiB:1073741824},'时间':{'秒':1,'分钟':60,'小时':3600,'天':86400}}
 popup('计算器与换算',`<div id="dCalc4"><label class="param"><span>算式</span><input id="dExpr" autocomplete="off" placeholder="例如 (268 + 159) × 0.85"></label><div class="flex dCalcKeys">${['+','−','×','÷','(',')','^','sqrt(','sin(','cos(','pi'].map(v=>`<button>${v}</button>`).join('')}</div><div class="between dResult"><b id="dAnswer">0</b><div class="flex">${dButton('copyval','复制','','min')}${dButton('sum','计算','','primary')}</div></div><p class="quiet">回车计算。三角函数使用弧度，支持 log、log10、tan 和 abs。</p><h3>单位换算</h3><div class="converter4"> <select id="dUnitType" aria-label="量纲">${Object.keys(units).map(u=>`<option>${u}</option>`).join('')}</select><input id="dValue" type="number" value="1" aria-label="原数值"><select id="dFrom" aria-label="起始单位"></select>${svg('arrow-right',16)}<select id="dTo" aria-label="目标单位"></select></div><div class="dResult" id="dConv"></div></div>`)
 const field=$('#dExpr')
 $$('.dCalcKeys button').forEach(btn=>btn.onclick=()=>{field.setRangeText(btn.textContent.replace('−','-'),field.selectionStart,field.selectionEnd,'end');field.focus()})
 field.onkeydown=ev=>{if(ev.key==='Enter')desk4Action('sum')}
 function convert(reset=false){
  const set=units[$('#dUnitType').value],a=$('#dFrom'),b=$('#dTo')
  if(reset){b.innerHTML=a.innerHTML=Object.keys(set).map(k=>`<option>${k}</option>`).join('');b.selectedIndex=1}
  const value=+$('#dValue').value*set[a.value]/set[b.value]
  $('#dConv').textContent=Number(value.toPrecision(12))+' '+b.value
 }
 $$('.converter4 input,.converter4 select').forEach(i=>i.oninput=()=>convert(i.id==='dUnitType'));convert(true);field.focus()
}
