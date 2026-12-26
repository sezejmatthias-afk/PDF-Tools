let looking=null,lookTick=0,scanRequest='',inputDevices=[],lastScan=null
const b5=(v,t,ic='',c='min')=>btn('five',v,t,ic,c)
const firstOf=(name,sel)=>$(sel)?.value||name
function endLook(){
 if(lookTick)clearInterval(lookTick)
 lookTick=0
 if(looking?.player)ask('film',{cmd:'close'})
 looking=null
}
function contentLook(r){
 if(r.kind==='image')return `<div class="reader"><img src="${r.url}" alt="文件内容"></div>`
 if(r.kind==='table')return `<div class="tbl5"><table>${r.rows.map((row,i)=>`<tr>${row.map(cell=>`<td>${e(cell)}</td>`).join('')}</tr>`).join('')}</table></div>`
 if(r.kind==='text')return `<div class="paper5">${r.url?`<img src="${r.url}" alt="文中图片">`:''}${r.body?`<pre>${e(r.body)}</pre>`:''}</div>`
 if(r.kind==='play')return `<div id="movie5"><div class="filmBox"><img id="screen5" hidden alt="视频帧"><div class="filmPrompt">${svg(r.video?'monitor':'audio-lines',48)}<p>${r.video?'视频预览':'音频预览'}</p></div></div><div class="filmControls flex">${b5('play','播放','play','primary min')}<input id="time5" type="range" aria-label="进度" min="0" max="1" value="0"><small id="clock5">00:00</small><label class="flex">音量<input id="vol5" type="range" aria-label="音量" min="0" max="100" value="60"></label></div></div>`
 if(r.kind==='password')return `<div class="paper5 unlock5">${svg('shield-check',32)}<h3>${r.bad?'密码不正确，请重新输入':'需要打开密码'}</h3><input type="password" autocomplete="off" id="unlock5" placeholder="密码仅在本次查看中使用">${b5('unlock','查看内容','arrow-right','primary')}</div>`
 return `<div class="paper5 unlock5">${svg('file-text',42)}<b>${e(r.name)}</b><small>${e(r.tip)}</small></div>`
}
const clock5ms=n=>String(Math.floor(n/60000)).padStart(2,'0')+':'+String(Math.floor(n/1000)%60).padStart(2,'0')
function eventFilm(d){
 if(!looking||looking.token!==d.token||!$('#movie5'))return
 if(d.error){$('.filmPrompt').hidden=false;$('#screen5').hidden=true;$('.filmPrompt').textContent=d.error;return}
 $('#screen5').src=d.url;$('#screen5').hidden=false;$('.filmPrompt').hidden=true
}
async function filmState(cmd='status',obj={}){
 const info=looking;if(!info)return
 const state=await ask('film',{...info,cmd,...obj})
 if(info!==looking||!$('#time5')||state.total===undefined)return
 if(!$('#time5').matches(':active')){$('#time5').max=Math.max(1,state.total);$('#time5').value=state.ms}
 $('#clock5').textContent=clock5ms(state.ms)+' / '+clock5ms(state.total)
 const playButton=$('#movie5 [data-v="play"]')
 if(info.playing!==state.playing){info.playing=state.playing;playButton.innerHTML=svg(state.playing?'pause':'play',15)+(state.playing?'暂停':'播放')}
}
async function lookAt(index=0,pos=0,page=0,key=selectedJob,password=''){
 endLook()
 const info=looking={key,index,pos,page,token:String(Date.now())}

 let r
 try{r=await ask('look5',{...info,password})}catch(err){endLook();throw err}
 if(looking!==info)return
 Object.assign(info,{page:r.page||0,pos:r.pos||0,pages:r.pages||1,count:r.count,path:r.path,password,kind:r.kind})
 const buttons=(what,current,max,unit)=>ib('five',what+'-','chevron-left','上一'+unit,current<=0)+`<span>${current+1} / ${max} ${unit}</span>`+ib('five',what+'+','chevron-right','下一'+unit,current+1>=max)
 const list=r.count>1?`<div class="lookList"><div class="between"><b>文件</b><small>${r.count} 项</small></div>${r.names.map(([n,f])=>`<button title="${e(f)}" class="cut ${n===r.pos?'selected':''}" ${act('five','item'+n)}>${e(f)}</button>`).join('')}</div>`:''
 const foot=`<div class="flex lookNav">${list?buttons('file',r.pos,r.count,'份'):''}${r.pages>1?buttons('page',r.page,r.pages,r.unit||'页'):''}${r.kind==='image'?b5('zoom','缩放','zoom-in'):''}</div><div style="flex:1"></div>${r.path&&r.kind!=='password'&&!desk?b5('process','继续加工','arrow-right'):''}${key==='-local-'?b5('openLocal','所在目录','folder-open'):b5('back','返回结果','arrow-left','primary min')}`
 popup(`<span class="cut">${e(r.name)}</span>`,`<div id="look5" class="${list?'hasList':''}">${list}<div class="lookContent"><div class="lookBar between"><b>${e(r.title||r.ext?.toUpperCase()||'目录')}${r.bytes?'　'+sizeText(r.bytes):''}</b><span class="cut">${e(r.kind==='other'?'':r.tip||'')}</span></div>${contentLook(r)}</div></div>`,'lookDialog',foot)
 if(list)$('.lookList .selected')?.scrollIntoView({block:'nearest'})
 if(r.kind==='password'){$('#unlock5').focus();$('#unlock5').onkeydown=ev=>{if(ev.key==='Enter')fiveAction('unlock')}}
 if(r.kind==='play'){
  info.player=true;await filmState('load')
  if(!$('#movie5')||looking!==info)return
  $('#time5').onchange=ev=>filmState('seek',{ms:+ev.target.value})
  $('#vol5').oninput=ev=>filmState('volume',{value:+ev.target.value/100})
  lookTick=setInterval(()=>{if(!$('#movie5')||!modal.open)endLook();else filmState()},330)
 }
}

modal.addEventListener('close',()=>{if(!modal.open&&looking)endLook()})
document.addEventListener('keydown',ev=>{
 if(!modal.open||!$('#look5')||!looking||ev.target.matches('input,textarea,select'))return
 if(['ArrowLeft','ArrowRight'].includes(ev.key)){ev.preventDefault();fiveAction((looking.pages>1?'page':'file')+(ev.key==='ArrowLeft'?'-':'+'))}
})
function scanDialog(){
 dOut=opts.out||'';lastScan=null
 popup('扫描设备',`<div id="scanner5"><div class="d4Intro flex">${iconCol('scan-line','#3265dc',40)}<div class="lineTxt"><b>从本机扫描仪获取图像</b><small>兼容 WIA 设备，默认扫描源，单张 PNG</small></div></div>
 <div class="between"><b>设备</b>${b5('refreshScan','刷新','refresh-cw')}</div><select id="device5" aria-label="扫描仪"></select>
 <div class="flex scan5Options"><label>颜色<select id="colorMode5"><option>彩色</option><option>灰度</option><option>黑白</option></select></label><label>分辨率<select id="dpi5">${[150,200,300,600].map(n=>`<option value="${n}" ${n===200?'selected':''}>${n} DPI</option>`).join('')}</select></label></div>
 ${dFolder()}<div class="quiet" id="scanNote">正在查找本机设备…</div><div id="scanReady5" class="flex wrap"></div><details><summary>其他方式</summary>${btn('native','device','系统扫描向导','external-link','min')}</details></div>`,'scanDialog',b5('importScan','导入已有扫描件','image-up')+b5('checkScan','检测连接','refresh-cw')+b5('scan','扫描一张','scan-line','primary min'))
 scanStart5('list')
}
async function scanStart5(cmd){
 const token=scanRequest=String(Date.now())
 $('#scanNote').textContent=cmd==='list'?'正在查找已安装的设备…':cmd==='check'?'正在检测设备连接，首次连接可能需要几秒钟…':'扫描中，请等到保存完成。'
 $$('.scanDialog [data-a=five]').forEach(b=>b.disabled=true)
 if(cmd!=='scan')$('.scanDialog [data-v=importScan]').disabled=false
 try{await ask('wia5',{cmd,token,key:$('#device5').value,dpi:$('#dpi5').value,mode:$('#colorMode5').value,out:dOut})}catch(ex){scanEnd5({token,cmd,data:{error:ex.message}})}
}
function scanEnd5({token,cmd,data}){
 if(token!==scanRequest||!$('#scanner5')){if(data.file)note('扫描完成，已保存到 '+data.file);return}
 const devices=$('#device5')
 $$('.scanDialog [data-a=five]').forEach(b=>b.disabled=false)
 if(cmd==='list')devices.innerHTML=(data.devices||[]).map(d=>`<option value="${e(d.key)}">${e(d.name)}</option>`).join('')||'<option value="">未检测到扫描仪</option>'
 for(let v of ['checkScan','scan'])$('.scanDialog [data-v='+v+']').disabled=!devices.value
 $('#scanNote').textContent=data.error||(cmd==='list'?(devices.value?'检测到已安装的设备。请先确认扫描仪在线并放好需要扫描的材料。':'可连接扫描仪后刷新，或直接导入已有扫描件。'):cmd==='check'?'连接成功，可开始扫描。':'已保存 '+data.file+' '+data.notes.join(' · '))
 if(data.file){
  lastScan=data.file
  $('#scanReady5').innerHTML=b5('seeScan','查看','eye')+b5('scanOCR','识别文字','scan-text')+b5('scanPDF','转成 PDF','file-output')
 }
}
async function pickPoint5(src){
 const im=new Image();im.src=src;await im.decode()
 popup('屏幕取色',`<div class="pickCanvas5"><canvas id="pc5"></canvas></div><p class="quiet">点图中任意位置查看色值，滚动可查看较大的选区。</p><div class="flex wrap colorRow"><div id="chip5"></div><b id="hex5"></b>${b5('hex','复制 HEX','copy')}<span id="rgb5"></span>${b5('rgb','复制 RGB','copy')}</div>`,'medium',b5('color','重新框选','scan-line')+btn('close','','完成','check','primary'))
 const c=$('#pc5');c.width=im.width;c.height=im.height;const ctx=c.getContext('2d',{willReadFrequently:true});ctx.drawImage(im,0,0)
 function sample(x,y){
  const a=Array.from(ctx.getImageData(Math.min(c.width-1,Math.max(0,x)),Math.min(c.height-1,Math.max(0,y)),1,1).data).slice(0,3)
  const hex='#'+a.map(n=>n.toString(16).padStart(2,'0')).join('').toUpperCase()
  $('#hex5').textContent=hex;$('#rgb5').textContent='rgb('+a.join(', ')+')';$('#chip5').style.background=hex
 }
 c.onclick=ev=>{const r=c.getBoundingClientRect();sample((ev.clientX-r.left)*c.width/r.width,(ev.clientY-r.top)*c.height/r.height)}
 sample(c.width/2,c.height/2)
}
function pick5(){
 popup('屏幕取色',`<div class="d4Intro flex">${iconCol('palette','#7757cc',42)}<div class="lineTxt"><b>框选后点击像素取色</b><small>窗口暂时隐藏，按 Esc 取消框选</small></div></div><p class="quiet">只在本机读取选区。可复制 HEX 或 RGB 颜色值。</p>`,'',btn('native','pick','系统调色板','external-link','min')+b5('color','框选画面','scan-line','primary'))
}
async function fiveAction(key){
 if(key==='virtual')return printer24()
 if(key==='refreshScan')return scanStart5('list')
 if(key==='checkScan')return scanStart5('check')
 if(key==='scan')return scanStart5('scan')
 if(key==='importScan'){const a=await ask('files',{id:'ocr'});if(a.length){dismiss();await fromReq({id:'ocr',files:a})}return}
 if(key==='scanOCR'||key==='scanPDF'){dismiss();return fromReq({id:key==='scanOCR'?'ocr':'imgpdf',files:[lastScan],out:dOut})}
 if(key==='seeScan'||key==='recent')return lookAt(0,0,0,'-local-')
 if(key==='color'){await ask('grab4',{kind:'color'});dismiss();return}
 if(key==='hex'||key==='rgb'){await ask('copy',{text:$('#'+key+'5').textContent});$('.pickCanvas5 + p').textContent='已复制 '+$('#'+key+'5').textContent;return}
 if(key.startsWith('look')){const u=lastJob.units[+key.slice(4)];return lookAt(+key.slice(4),0,0,lastJob.key,u.encrypted&&desk?.jobKey===lastJob.key?w.op.password:'')}
 if(!looking)return
 const l=looking
 if(key==='play')return filmState(l.playing?'pause':'play')
 if(key==='back'){endLook();return job(l.key)}
 if(key==='zoom'){$('.lookContent .reader').classList.toggle('fullsize');return}
 if(key==='openLocal')return ask('open4')
 if(key==='unlock')return lookAt(l.index,l.pos,0,l.key,$('#unlock5').value)
 if(key==='process'){
  const r=await ask('meta',{files:[l.path]});if(!r.files.length)return warn('文件已移动。')
  endLook();dismiss();go('home');return recommend(r.files)
 }
 if(key.startsWith('item'))return lookAt(l.index,+key.slice(4),0,l.key)
 const delta=key.endsWith('-')?-1:1
 if(key.startsWith('file')&&l.pos+delta>=0&&l.pos+delta<l.count)return lookAt(l.index,l.pos+delta,0,l.key)
 if(key.startsWith('page')&&l.page+delta>=0&&l.page+delta<l.pages)return lookAt(l.index,l.pos,l.page+delta,l.key,l.password)
}
