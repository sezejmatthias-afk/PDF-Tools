let pageList=[],pageUndo=[],pageFrom=null,pageBatch=0,cachePages=new Map(),sessionPage=0;
async function arrangePages(){
 const f=w.files[0]
 pageList=await ask('layoutplan',{path:f.path,options:w.op});pageUndo=[];pageBatch=0;pageFrom=null;cachePages.clear();paintPages()
}
function editPages(cmd,ix=0,target){
 const i=Number(ix)
 if(cmd==='apply'){
 const nums=pageList.map(p=>p[0]+1),ranges=[]
 for(let n=0;n<nums.length;){let end=n;while(end+1<nums.length&&nums[end+1]===nums[end]+1)end++;ranges.push(end===n?nums[n]:nums[n]+'-'+nums[end]);n=end+1}
 w.op.mode=tools.layout.opts[0].v[0];w.op.pages=ranges.join(',');w.op.rotate='0°';w.op.turns=pageList.map(([n,a],k)=>a?(k+1)+'='+a:'').filter(Boolean).join(',')
 dismiss();studio();return
 }
 if(cmd==='batch')pageBatch=i
 else if(cmd==='undo'){if(pageUndo.length)pageList=pageUndo.pop()}
 else{
 pageUndo.push(pageList.map(row=>row.slice()));if(pageUndo.length>16)pageUndo.shift();
 if(cmd==='rotate')pageList[i][1]=(pageList[i][1]+90)%360
 if(cmd==='drop'&&pageList.length>1)pageList.splice(i,1)
 if(cmd==='clone')pageList.splice(i,0,pageList[i].slice())
 if(cmd==='move')pageList.splice(+target,0,pageList.splice(i,1)[0])
 if(cmd==='reverse')pageList.reverse()
 }
 paintPages()
}
async function paintPages(){
 const round=++sessionPage,count=pageList.length,block=24,total=Math.ceil(count/block)
 pageBatch=Math.max(0,Math.min(pageBatch,total-1))
 const start=pageBatch*block,pos=$('.sheetGrid')?$('.popbody').scrollTop:0;
 popup('整理 PDF 页面',`<div class="between wrap"><p>共 ${count} 页 · 拖动排序，页签显示原页码</p><div class="flex">${btn('arrEdit','reverse','倒序排列','arrow-up-down','min')}${pageUndo.length?btn('arrEdit','undo','撤销','rotate-ccw','min'):''}</div></div>
 <div class="sheetGrid">${pageList.slice(start,start+block).map(([pg,rot],k)=>{
 const i=k+start;
 return `<div class="sheetTile" data-pos="${i}" draggable="true"><div class="paperView"><img style="transform:rotate(${rot}deg)" data-pg="${pg}" alt=""></div><div class="between"><b>${i+1}</b><small>原第 ${pg+1} 页${rot?' · '+rot+'°':''}</small></div><div class="flex">
 ${ib('arrEdit','move,'+i+','+(i-1),'arrow-left','向前移',!i)}${ib('arrEdit','rotate,'+i,'refresh-cw','顺时针旋转 90°')}${ib('arrEdit','clone,'+i,'copy','复制这一页')}${ib('arrEdit','drop,'+i,'trash-2','删除这一页',count===1)}${ib('arrEdit','move,'+i+','+(i+1),'arrow-right','向后移',i===count-1)}</div></div>`
 }).join('')}</div>`,'pagesDialog',(total>1?ib('arrEdit','batch,'+(pageBatch-1),'chevron-left','上一组',pageBatch===0)+' 第 '+(pageBatch+1)+' / '+total+' 组 '+ib('arrEdit','batch,'+(pageBatch+1),'chevron-right','下一组',pageBatch===total-1):'')+btn('close','','取消')+btn('arrEdit','apply','应用顺序','check','primary'))
 $('.popbody').scrollTop=pos;
 for(const el of $$('img[data-pg]')){
 if(round!==sessionPage||!el.isConnected)return
 const pg=+el.dataset.pg
 if(!cachePages.has(pg)){
 let image=await ask('image',{path:w.files[0].path,page:pg,small:true,password:w.op.password||''})
 if(round!==sessionPage||!el.isConnected)return
 if(cachePages.size>130)cachePages.clear()
 cachePages.set(pg,image.url)
 }
 el.src=cachePages.get(pg)
 }
}
