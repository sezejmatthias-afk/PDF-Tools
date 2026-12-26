'use strict';
const $=s=>document.querySelector(s), $$=s=>Array.from(document.querySelectorAll(s)), vals=Object.values;
const e=s=>String(s??'').replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
const svg=(s,n=18)=>`<svg class="ic" width="${n}" height="${n}" aria-hidden="true" focusable="false"><use href="#i-${s}"></use></svg>`;
const stage=['','首版','扩展','专项'],src={C:'CleverPDF',W:'OfficeBox',P:'PDF24',U:'Umi-OCR',N:'新增'};
const sourceNames=t=>[...t.src].map(k=>src[k]).join(' · ');
const flat=s=>s.toLowerCase().replace(/[\s、，,\/\-]+/g,'');
function match(t,q){let s=flat(t.n+t.tag+cats[t.cat].n+t.k+t.id+t.tip+sourceNames(t));return q.trim().toLowerCase().split(/\s+/).every(k=>s.includes(flat(k)))}
let msgTimer;
function note(msg){const bar=$('#toast');bar.textContent=msg;bar.hidden=false;clearTimeout(msgTimer);msgTimer=setTimeout(()=>bar.hidden=true,3200)}

const main=$('#main'),modal=$('#dialog'),fileInput=$('#fileInput');
const bootPins=['merge','word','compress','ocr','officepdf','table','shrink','rename'];
let pins=bootPins.slice(),view='home',filter='all',jobFilter='all',editing=false,prev='home',w=null,insert='new',imported=[],dragged=null,recStatus=null,clickTicket=0,opts={dir:'新建结果文件夹',collision:'自动追加序号',history:true},freshFiles=null;
const hero=$('#hero').content;function inject(root){root.querySelectorAll('i[data-i]').forEach(i=>i.outerHTML=svg(i.dataset.i,i.dataset.i==='circle-help'?20:18))}
inject(document);inject(hero);
const act=(a,v='')=>`data-a="${a}" data-v="${e(v)}"`;
const ib=(a,v,ic,label,disabled=false)=>`<button class="ibl" ${act(a,v)} title="${e(label)}" aria-label="${e(label)}" ${disabled?'disabled':''}>${svg(ic,17)}</button>`;
const btn=(a,v,txt,ic='',css='')=>`<button class="btn ${css}" ${act(a,v)}>${ic?svg(ic,17):''}${e(txt)}</button>`;
const jump=(a,v,txt,ic='arrow-right')=>`<button class="btnlink" ${act(a,v)}>${e(txt)} ${svg(ic,15)}</button>`;
const iconCol=(ic,c,n=40)=>`<span class="tileico" style="--c:${c};--n:${n}px">${svg(ic,Math.round(n*.53))}</span>`;
const meta={merge:['#ed5447','layers'],word:['#3574ee','W'],officepdf:['#ef7447','PDF'],compress:['#eb555d','minimize-2'],ocr:['#049d91','scan-text'],shrink:['#8a5bdc','image'],rename:['#d6951b','text-cursor-input'],table:['#10a16d','X'],fig:['#2588c9','image-down'],audio:['#b15bb8','audio-lines'],virtual:['#346de4','printer'],overlay:['#466cc7','layers-2']};
const fileMark=(id,n=42)=>{
 let t=tools[id],data=meta[id];if(!data)return iconCol(t.ic,cats[t.cat].c,n);
 let [c,x]=data,doc=['word','officepdf','merge','table','compress'].includes(id);
 return `<span class="articon ${doc?'papericon':''} icon${id}" style="--c:${c};--size:${n}px">${doc?`<i></i><b>${x.length<4?x:svg(x,n*.46)}</b>`:`<b>${svg(x,n*.62)}</b>`}</span>`
}
const pinButton=id=>`<button class="ibl pin ${pins.includes(id)?'pinned':''}" ${act('pin',id)} title="${pins.includes(id)?'移出常用':'添加常用'}" aria-label="${pins.includes(id)?'移出常用':'添加常用'} ${tools[id].n}">${svg('star',16)}</button>`;
function popup(title,body,width='',foot=''){
 const justOpen=!modal.open;
 modal.className=width;modal.innerHTML=`<div class="pophead between"><h2 id="modalname">${title}</h2>${ib('close','','x','关闭')}</div><div class="popbody">${body}</div>${foot?`<div class="popfoot flex wrap">${foot}</div>`:''}`;
 if(justOpen)modal.showModal();modal.scrollTop=0
}
function dismiss(){if(modal.open)modal.close()}
const navDefs=[['home','layout-dashboard','工作台'],['all','grid-2x2','全部工具'],['flow','workflow','工作流'],['jobs','history','任务记录']];
const navitem=([id,ic,txt])=>`<button class="nlink ${(view===id)?'on':''}" ${act('go',id)} ${(view===id)?'aria-current="page"':''}>${svg(ic,18)}${txt}${id=='all'?'<small>96</small>':''}${id==='jobs'&&jobs.some(j=>['failed','partial','running','paused'].includes(j.state))?'<em></em>':''}</button>`
function side(){
 $('#mainnav').innerHTML=navDefs.slice(0,2).map(navitem).join('')+`<button class="nlink" ${act('tool','editpdf')}>${svg('file-pen-line',18)}编辑与签名</button>`+navDefs.slice(2).map(navitem).join('');
 $('#catnav').innerHTML=vals(cats).map(c=>navitem([c.id,c.ic,c.n])).join('')
}
function go(v,keep=false){dismiss();menu(false);if(v!='work'&&view!='work')prev=view;
 if(!keep){filter='all';jobFilter='all';editing=false}
 view=v;side();render();if(!keep)window.scrollTo({top:0})
}
function render(){
 if(view=='home')home();
 else if(view=='jobs')jobView();
 else if(view=='flow')flows();
 else if(view=='work'&&w)studio();
 else catalogue();recallBanner();
}
function menu(on){document.body.classList.toggle('drawer',on);$('.curtain').hidden=!on}
const sectionHead=(title,right)=>`<div class="sectionHead between"><h2>${title}</h2><div class="flex">${right}</div></div>`;
function home(){
 main.innerHTML=`<div class="homeView">${$('#hero').innerHTML}
 <section class="homeTools">${sectionHead('常用工具',`<button class="btnlink" ${act('editPins')}>${svg(editing?'check':'sliders-horizontal',15)} ${editing?'完成':'管理'}</button><span class="sep"></span>${jump('go','all','全部工具','chevron-right')}`)}
 ${editing?`<div class="editnote between wrap"><span>用箭头调整顺序，点 × 移除。到全部工具中点星标添加。</span>${jump('resetPins','','恢复默认','rotate-ccw')}</div>`:''}
 <div class="fastgrid">${pins.map((id,i)=>`<div class="favorite"> <button class="fast" ${act('tool',id)}>${fileMark(id)}<span><b>${tools[id].n}</b><small>${tools[id].tag}</small></span></button>${editing?`<div class="pinorder flex">${ib('earlier',id,'arrow-left','前移',i===0)}${ib('later',id,'arrow-right','后移',i===pins.length-1)}${ib('pin',id,'x','移出常用')}</div>`:''}</div>`).join('')||`<button class="addpin flex" ${act('go','all')}>${svg('star')} 从全部工具添加</button>`}</div>
 </section>
 <div class="lower ${!opts.history?'wideflows':''}">
 ${opts.history?`<section>${sectionHead('最近任务',jump('go','jobs','全部记录','chevron-right'))}<div class="recent panel" id="recent">${rows(jobs.slice(0,3),true)}</div></section>`:''}
 <section>${sectionHead('快捷工作流',jump('go','flow','查看全部','chevron-right'))}<div class="quickflows panel">${[`archive`,`bundle`,`expense`].map(id=>[id,recipes[id]]).map(([id,d])=>`<button class="line flex" ${act('recipe',id)}>${iconCol(d.ic,d.c,35)}<span class="lineTxt"><b>${d.n}</b><small class="cut">${d.steps.map(x=>x[0]).join(' → ')}</small></span>${svg('chevron-right',16)}</button>`).join('')}</div></section>
 </div>
 <div class="homefoot flex">${svg('shield-check',15)} 在本机处理文件，原件保留在原位置</div></div>`
}
function switcher(items,active,a){return `<div class="tabs flex wrap">${items.map(([id,l])=>`<button class="${id===active?'sel':''}" aria-pressed="${id===active}" ${act(a,id)}>${l}</button>`).join('')}</div>`}
function search(){
 popup('搜索工具',`<div class="find flex">${svg('search',20)}<input type="search" placeholder="试试“瘦身”、“表格”或“提取图片”" id="live" autocomplete="off" aria-label="搜索工具"></div><div class="flex wrap oriSearch">${jump("origin","CleverPDF","CleverPDF 功能对照","layers")}${jump("origin","万彩办公大师","万彩办公大师功能对照","layers")}</div><div class="between small" id="hitTitle"></div><div id="hits"></div>`,'findbox');
 let field=$('#live');field.focus();
 field.oninput=()=>{
   let matches=field.value.trim()?lookupOrigin(field.value):pins.map(id=>tools[id]);
   $('#hitTitle').textContent=(field.value.trim()?`找到 ${matches.length} 个工具`:'常用工具')+'　·　回车打开第一项';
   $('#hits').innerHTML=matches.map(t=>`<button class="hit flex" ${autoHit(t,field.value)}>${fileMark(t.id,31)}<span>${t.n}</span><small>${cats[t.cat].n}</small>${svg('chevron-right',15)}</button>`).join('')||empty('未找到匹配项，换一个关键词试试',btn('go','all','浏览全部工具'));
 };field.oninput();
 field.onkeydown=ev=>{if(ev.isComposing)return;if(ev.key=='Enter')$('#hits button')?.click();if(ev.key==='ArrowDown')$('#hits button')?.focus()}
}
function togglePin(id){
 const had=pins.includes(id);pins=had?pins.filter(x=>x!=id):[...pins,id];note(had?'已移出常用工具':'已添加到工作台');
 if(modal.open)dismiss();
 if(view!=='work')render();
}
