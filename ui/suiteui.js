const originRows=vals(tools).flatMap(t=>(t.aliases||[]).map(row=>({...row,id:t.id,label:t.n,ref:(row.brand==='CleverPDF'?'C':'W')+row.i}))).sort((a,b)=>a.i-b.i)
const cleanAlias=s=>flat(s).replace(/工具|帮助文档|格式/g,'').replace(/jpeg/g,'jpg').replace(/→/g,'转')
const exactAlias=(q,id)=>originRows.find(r=>(!id||r.id===id)&&cleanAlias(r.n)===cleanAlias(q))
async function chooseEmbedded(){
 if(!w.files.length)return warn('请先加入 PDF。')
 const images=await ask('marks',{path:w.files[0].path,password:w.op.password})
 if(!images.length)return warn('没有可选择的小幅嵌入图像。')
 popup('选择要移除的图片',`<div class="quiet">仅处理有权修改的文件。所选图像的全部匹配位置都会移除，请注意重复出现的正文图片。显示前 90 张候选。</div><div class="d4Tiles">${images.map(im=>`<button ${act('useMark',im.key)}><img style="height:100px;object-fit:contain;width:100%" src="${im.url}" alt="候选"><small>第 ${im.page} 页 · ${im.px} 像素</small></button>`).join('')}</div>`,'medium')
}
function drawOrigin(brand='CleverPDF'){
 const rows=originRows.filter(r=>r.brand===brand)
 popup('按原工具查找',`<div class="originTop between wrap">${switcher([['CleverPDF','CleverPDF　44'],['万彩办公大师','万彩办公大师　61']],brand,'origin')}<label class="find flex">${svg('search',17)}<input id="sourceQuery" placeholder="查名称或格式" aria-label="筛选原工具"></label></div><div class="oriIntro">相同功能共用一个入口。点一行直接打开，已选好对应模式。<span id="sourceTotal"></span></div><div id="sourceRows"></div>`,'suiteBox')
 const q=$('#sourceQuery')
 q.oninput=()=>{
  const s=cleanAlias(q.value),visible=rows.filter(r=>cleanAlias(r.n+r.label+r.desc+Object.values(r.op).join(' ')).includes(s))
  $('#sourceTotal').textContent=visible.length+' 项'
  $('#sourceRows').innerHTML=visible.map(r=>`<button class="oriLine" ${act('alias',r.ref)}><span class="oriFrom cut">${e(r.n)}</span>${svg('arrow-right',15)}<span class="flex">${fileMark(r.id,32)}<span class="lineTxt"><b>${e(r.label)}</b>${r.desc?`<small class="oriWarn">${e(r.desc)}</small>`:Object.keys(r.op).length?`<small>${e(Object.values(r.op).join(' · '))}</small>`:''}</span></span>${svg('chevron-right',16)}</button>`).join('')||empty('没有匹配项，换个名称试试')
 }
 q.oninput();q.focus()
}
async function originGo(ref){
 const r=originRows.find(t=>t.ref===ref)
 if(!r)return
 dismiss()
 if(r.action==='shot')return startShot()
 if(r.action==='backup'){await watchUI();if($('#watchId'))$('#watchId').value='backup';return}
 await startTool(r.id,[],r.op)
 if(!tools[r.id].desktop&&r.desc){w.ori=r;showAliasHint(r)}
}
function showAliasHint(r){
 if($('.bench')&&!$('.originHelp')){$('.bench').insertAdjacentHTML('beforebegin',`<div class="originHelp flex">${svg('circle-help',16)}<b>${e(r.n)}</b>${e(r.desc)}</div>`)}
}
function originField(id,k,op,m){
 if(id==='link'&&k!=='mode'&&k!=='password')return m.startsWith('按清单')?['list','keep'].includes(k):(['match','target','pages','parity','external'].includes(k)||m.startsWith('在指定')&&['pos','pt','tone','underline',...(op.pos==='自定位置'?['x','y']:[])].includes(k))
 if(id==='unmark'&&k==='fingerprint')return m==='指定嵌入图片'
 if(id==='mark'&&['label','fontsize','diagonal','art','ratio'].includes(k))return ['ratio','art'].includes(k)===(m==='图片')
 if(id==='stamp'&&k==='label')return m==='文字'
 if(id==='exif'&&k!=='mode')return m.startsWith('修改')
 if(id==='lock'&&m.startsWith('移除')&&!['mode','password'].includes(k))return false
 if(id==='lock'&&k==='owner')return !op.printing||!op.copying||!op.changing||op.owner
 if(id==='shrink'&&op.format.startsWith('无损')&&['scale','kb','minq'].includes(k))return false
 if(id==='recode'&&k==='quality')return ['JPEG','WebP','AVIF'].includes(op.format)
 if(id==='code'&&k==='linear')return m==='生成一维条码'
 if(id==='code'&&k==='matrix')return m==='生成二维条码'
 if(id==='zip'&&k==='name')return m.startsWith('合并')
 return true
}
function autoHit(t,q){
 const r=q?exactAlias(q,t.id):null
 return r?act('alias',r.ref):act('tool',t.id)
}
function lookupOrigin(q){
 let k=cleanAlias(q),r=exactAlias(q)
 let list=vals(tools).filter(t=>t.id===r?.id||match(t,q)||(k&&(t.aliases||[]).some(a=>cleanAlias(a.n).includes(k))))
 if(r)list.sort((a,b)=>Number(b.id===r.id)-Number(a.id===r.id))
 return list
}
