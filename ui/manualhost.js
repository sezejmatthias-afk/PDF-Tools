let tutorial,openGuideBusy=false,manualOrigin=null,keptWork=null,keepPrev=null
function restoreWork(){
 if(!keptWork)return;
 w=keptWork;keptWork=null;prev=keepPrev||'home';go('work')
}
function recallBanner(){
 if(keptWork&&w!==keptWork&&!$('#resumeDraft')){
 const panel=document.createElement('div');panel.id='resumeDraft';panel.className='between draftbar'
 panel.innerHTML=`<span>上一个任务「${e(keptWork.title)}」已暂存</span>${jump('resumeDraft','','返回编辑','arrow-left')}${ib('forgetDraft','','x','移除暂存')}`
 main.prepend(panel)
 }
}
async function showBook(id){
 if(openGuideBusy)return
 openGuideBusy=true;
 try{
 let dialog=$('#manualHost')
 if(!dialog){
   const book=await ask('guideData')
   dialog=document.createElement('dialog');dialog.id='manualHost';dialog.setAttribute('aria-label','PDF工具使用教程')
   const shell=document.createElement('div');shell.style.height='100%';dialog.appendChild(shell);document.body.appendChild(dialog)
   const close=()=>{dialog.close();if(manualOrigin?.isConnected)manualOrigin.focus({preventScroll:true})}
   dialog.addEventListener('cancel',ev=>{ev.preventDefault();close()})
   const cache=new Map()
   const imageFor=id=>{if(!cache.has(id))cache.set(id,ask('guidePicture',{id}));return cache.get(id)}
   const special={clever:()=>drawOrigin('CleverPDF'),wan:()=>drawOrigin('万彩办公大师'),home:()=>go('home'),results:()=>go('jobs'),flows:()=>go('flow'),pdf24:components,settings,skill,all:()=>go('all')}
   const navigate=async(dest,pick)=>{
    if(desk||scanHub){close();note('已返回编辑区。请先保存或退出编辑，再切换到其他工具。');return}
    if(Object.hasOwn(special,dest)){
     if(view==='work'&&w&&['home','results','flows','all','clever','wan'].includes(dest)){keptWork=w;keepPrev=prev}
     close();special[dest]();return
    }
    if(!Object.hasOwn(tools,dest))throw Error('这个操作不在教程的工具目录内。')
    let files=[];
    if(pick){
     const paths=await ask('files',{id:dest})
     if(!paths.length)return
     const r=await ask('meta',{id:dest,files:paths})
     if(r.omitted||!r.files.length)throw Error('请重新选择与当前工具匹配的文件。')
     if(tools[dest].max&&r.files.length>tools[dest].max)throw Error('选中的文件超出当前工具的数量限制。')
     files=r.files
    }
    if(view==='work'&&w&&dest===w.id&&!pick){close();return}
    if(keptWork&&w!==keptWork&&view==='work'&&w?.files?.length)throw Error('已有暂存任务，请先返回处理当前文件。')
    if(view==='work'&&w&&!tools[dest].desktop&&(!keptWork||w.files.length)){keptWork=w;keepPrev=prev}
    close();await startTool(dest,files);recallBanner()
   }
   tutorial=mountGuide(shell,book,imageFor,navigate,close)
 }
 if(dialog.open)return
 manualOrigin=document.activeElement;dialog.showModal();tutorial.show(id)
 }finally{openGuideBusy=false}
}
