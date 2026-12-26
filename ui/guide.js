/* Both the standalone guide and the desktop reader use this renderer. */
function mountGuide(host,book,imageFor,navigate,close){
 const root=host.attachShadow({mode:'open'})
 const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const query=s=>root.querySelector(s),all=s=>Array.from(root.querySelectorAll(s));
 const chapters=book.chapters,tools=book.tools,topics=Object.fromEntries(chapters.map(c=>[c.id,c]));
 const clean=s=>String(s).toLowerCase().replace(/[\s·_\-\/]/g,'')
 const lookup=book.map;
 let active=null,prevSection='',step='',backTo=null,request=0;
 const cleanText=s=>esc(s).replace(/「(.+?)」/g,'<strong>「$1」</strong>');
 const action=(to,label,pick=false)=>navigate?`<button class="visit ${pick?'pick':''}" data-go="${esc(to)}" data-pick="${pick?'y':'n'}">${esc(label)}<span>↗</span></button>`:'';
 root.innerHTML=`<style>${book.style}</style><div class="reader">
 <header><div class="brand"><b>PDF工具</b><i></i>使用教程</div><div class="search"><span aria-hidden="true">⌕</span><input type="search" id="find" placeholder="搜索任务、按钮或问题" aria-label="搜索教程"><kbd>Ctrl K</kbd></div><div class="topend"><span>离线版 · ${Object.keys(tools).length} 项工具</span>${close?'<button class="back" id="exit">返回操作　×</button>':''}</div></header>
 <div class="surface"><button id="menu">目录　☰</button><nav aria-label="教程目录"></nav><main tabindex="-1"><article></article></main></div>
 <div class="light" hidden><div class="zoomtop"><span id="caption"></span><div><button id="natural">原始大小</button><button id="closepic">关闭　×</button></div></div><div class="big"><img alt=""></div></div><div class="feedback" role="status" hidden></div></div>`
 const nav=query('nav'),main=query('main'),article=query('article'),search=query('#find'),light=query('.light');
 const index=chapters.flatMap(ch=>[
  {target:ch.id,label:ch.title,hint:ch.group,text:[ch.title,ch.intro,ch.entry,ch.success,ch.fix,ch.tags].join(' ')},
  ...ch.parts.map(p=>({target:ch.id,step:p.id,label:p.title,hint:ch.title,text:[p.title,...p.steps,ch.title].join(' ')}))
 ])
 for(const [id,t] of Object.entries(tools))index.push({target:'directory',step:'t-'+id,label:t.n,hint:t.group,text:[t.n,t.tag,t.tip,t.k,id,t.fields.map(f=>f.n+' '+f.items.join(' ')).join(' ')].join(' ')})
 function sidebar(){
  const q=search.value.trim();
  if(q){
   const words=q.toLowerCase().split(/\s+/).map(clean)
   const matches=index.filter(it=>words.every(k=>clean(it.text).includes(k))).sort((a,b)=>Number(clean(b.label).includes(clean(q)))-Number(clean(a.label).includes(clean(q))))
   nav.innerHTML=`<div class="gtitle">${matches.length} 个匹配 <button id="reset">清除搜索</button></div>`+matches.map(x=>`<button class="hit" data-ch="${x.target}" data-step="${x.step||''}"><b>${esc(x.label)}</b><small>${esc(x.hint)}</small></button>`).join('')+(matches.length?'':'<p>试试“合并”“空白页”或“校验”。</p>');return
  }
  let g='';nav.innerHTML=chapters.map((c,i)=>{
    const h=c.group!==g?`<div class="gtitle">${esc(c.group)}</div>`:'';g=c.group
    return h+`<button class="link ${c.id===active?'on':''}" data-ch="${c.id}"><span>${String(i+1).padStart(2,'0')}</span>${esc(c.title)}</button>`
  }).join('')
 }
 function board(c){
  if(c.id==='start')return '<div class="paths">'+[['merge','拼好一套盖章材料'],['ocr','从扫描件取文字'],['archive','确认 PDF/A 合规性'],['pdf24','找 PDF24 功能']].map(([id,n])=>`<button data-ch="${id}">${n}<span>→</span></button>`).join('')+'</div>';
  if(c.id!=='directory')return ''
  return `<div class="tools">${book.groups.map(g=>`<h2>${esc(g)}</h2>`+Object.entries(tools).filter(([,t])=>t.group===g).map(([id,t])=>{
   const fields=t.fields.filter(f=>f.show)
   return `<details id="t-${id}"><summary><b>${esc(t.n)}</b><span>${esc(t.tag)}</span></summary><div class="details">
   <p><strong>入口</strong>　${esc(g)} → ${esc(t.n)}${t.live?' · 在独立窗口完成':''}</p>
   <p>${esc(t.how)}</p>${t.tip?'<p>'+cleanText(t.tip)+'</p>':''}
   ${fields.length?'<ul>'+fields.map(f=>`<li><strong>${esc(f.n)}</strong>　${esc(f.items.length?f.items.join(' · '):f.desc)}</li>`).join('')+'</ul>':''}
   ${t.route?'<p><strong>PDF24 备用入口</strong>　'+esc(t.route)+'</p>':''}
   <p><strong>结果与修正</strong>　${esc(t.result)}</p>
   <div class="actions">${action(id,'打开'+t.n)}${lookup[id]&&lookup[id]!=='directory'?`<button data-ch="${lookup[id]}">阅读相关章节 →</button>`:''}<small>${esc(id)}</small></div></div></details>`
  }).join('')).join('')}</div>`
 }
 function set(ch,sid='',remember=true){
  const c=topics[ch]||topics.start
  if(active===c.id&&!sid&&remember===false)return
  active=c.id;step=sid;const ix=chapters.indexOf(c)
  let token=++request
  if(!close&&remember)history.replaceState(null,'','#'+active+(sid?'/'+sid:''))
  if(!search.value.trim())sidebar()
  query('.surface').classList.remove('opened')
  article.innerHTML=`<div class="chapterline"><span>${esc(c.group)}　/　${String(ix+1).padStart(2,'0')}</span><small>${ix+1} / ${chapters.length}</small></div>
  <h1>${esc(c.title)}</h1><p class="lead">${cleanText(c.intro)}</p>
  <div class="entry"><div><small>从这里进入</small><b>${esc(c.entry)}</b></div><div class="actions">${c.go.map((to,i)=>action(to,book.labels[to]||'打开'+(tools[to]?.n||''))).join('')}</div></div>
  ${c.id==='directory'?'':board(c)}
  ${c.parts.map(p=>`<section id="${p.id}"><h2>${esc(p.title)}</h2>
   ${p.img?`<figure><button data-picture="${p.img}" aria-label="放大 · ${esc(p.title)}"><img data-pic="${p.img}" alt="${esc(p.alt||p.title)}"></button><figcaption><span>${esc(p.alt||p.title)}</span><button data-picture="${p.img}">放大查看 ＋</button></figcaption></figure>`:''}
   <ol>${p.steps.map((v,k)=>`<li id="${p.id}-${k+1}">${cleanText(v)}</li>`).join('')}</ol></section>`).join('')}
  ${c.id==='directory'?board(c):''}
  <div class="outcome"><h3>结果在哪里</h3><p>${cleanText(c.success)}</p><h3>出错时怎么改</h3><p>${cleanText(c.fix)}</p></div>
  ${navigate&&c.go.length?`<div class="actions end">${c.go.map((to,i)=>action(to,tools[to]&&!tools[to].live&&tools[to].min?'选文件并打开'+tools[to].n:book.labels[to]||'打开'+(tools[to]?.n||''),!!(tools[to]&&!tools[to].live&&tools[to].min))).join('')}</div>`:''}
  <footer>${ix?`<button data-ch="${chapters[ix-1].id}">← ${esc(chapters[ix-1].title)}</button>`:'<span></span>'}${ix<chapters.length-1?`<button data-ch="${chapters[ix+1].id}">${esc(chapters[ix+1].title)} →</button>`:''}</footer>`
  main.scrollTop=0
  let pos=sid&&/^[a-zA-Z0-9_-]+$/.test(sid)?root.getElementById(sid):null
  if(pos?.tagName==='DETAILS')pos.open=true;
  if(pos)pos.scrollIntoView({block:'start'})
  all('img[data-pic]').forEach(async im=>{try{let src=await imageFor(im.dataset.pic);if(token===request){im.src=src}}catch{im.alt+='（配图加载失败，请查看下方步骤）'}})
  if(!search.value.trim()){let sel=query('.on');if(sel)sel.scrollIntoView({block:'nearest'})}
 }
 function hidePic(){light.hidden=true;query('.big').classList.remove('real');query('#natural').textContent='原始大小';if(backTo)backTo.focus({preventScroll:true})}
 function problem(s){const f=query('.feedback');f.textContent=s;f.hidden=false;setTimeout(()=>f.hidden=true,4200)}
 root.addEventListener('click',async ev=>{
  const b=ev.target.closest('button')
  if(!b){if(ev.target.closest('.big'))query('#natural').click();return}
  const d=b.dataset
  if(d.ch){set(d.ch,d.step||'');return}
  if(d.picture){const i=all('img[data-pic]').find(i=>i.dataset.pic===d.picture);if(!i?.src)return;backTo=b;query('#caption').textContent=i.alt;query('.big img').src=i.src;query('.big img').alt=i.alt;light.hidden=false;query('#closepic').focus();return}
  if(d.go&&navigate){
   b.disabled=true;try{await navigate(d.go,d.pick==='y')}catch(ex){problem(ex.message)}finally{b.disabled=false}return
  }
  if(b.id==='natural'){const zoom=query('.big').classList.toggle('real');b.textContent=zoom?'适应窗口':'原始大小'}
  if(b.id==='closepic')hidePic()
  if(b.id==='menu')query('.surface').classList.toggle('opened')
  if(b.id==='exit'&&close)close()
  if(b.id==='reset'){search.value='';sidebar();search.focus()}
 })
 root.addEventListener('keydown',ev=>{
  if(ev.ctrlKey&&ev.key.toLowerCase()==='k'){ev.preventDefault();search.focus();search.select()}
  if(ev.key==='Escape'){ev.preventDefault();ev.stopPropagation();if(!light.hidden)hidePic();else if(query('.surface').classList.contains('opened'))query('.surface').classList.remove('opened');else if(close)close()}
  if(ev.key==='Enter'&&!ev.isComposing&&ev.target===search)query('nav .hit')?.click()
 })
 search.oninput=()=>{sidebar();nav.scrollTop=0;query('.surface').classList.toggle('opened',!!search.value)}
 if(!close){const [a,s]=(location.hash.slice(1)||'start').split('/');set(a,s||'',false);sidebar()}
 return {show(id){
   if(!active||id){
    const key=topics[id]?id:lookup[id]||'directory'
    if(active!==key&&id){search.value='';sidebar()}
    if(!active&&!id)set('start')
    else if(active!==key||key==='directory')set(key,key==='directory'&&tools[id]?'t-'+id:'')
   }
   main.focus({preventScroll:true})
 }}
}
