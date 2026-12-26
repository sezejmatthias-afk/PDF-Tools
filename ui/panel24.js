function with24(t){return Object.keys(comp.p24?.verbs?.[t.id]||{}).length>0}
function routesUI(t){
 const items=Object.entries(comp.p24?.verbs?.[t.id]||{})
 if(!items.length)return '<p class="quiet">未检测到可用的 PDF24 组件。请在“本地处理”里检查安装状态。</p>'
 return `<div class="tool24">${items.map(([k,v])=>`<button class="between" ${act('send24',k)}><b>${e(v)}</b>${svg('external-link',16)}</button>`).join('')}</div><p class="small">${w.files.length?'将按列表顺序传入 '+w.files.length+' 份原文件。':'也可以打开后再选文件。'}仅传文件，不带入此处的参数和密码。</p><div class="quiet">在 PDF24 窗口中核对并另存副本。手动操作不会写入这里的任务记录。${t.id==='redact'?'请复查导出文件的可搜索文字、图层和附件。':''}</div>`
}
function choose24(){
 const t=tools[w.id]
 popup('备用窗口 · '+e(t.n),routesUI(t),'',btn('close','','返回'))
}
function selectedFields(f){
 const id=w.id,k=f.k,op=w.op,m=op.mode||'';
 if(k==='payload'||!originField(id,k,op,m))return false
 if(id==='invoice'&&k==='format'&&m!=='从 XML 生成')return false
 if(id==='split'&&m==='按一级书签'&&['step','groups'].includes(k))return false
 if(id==='layout'){
  if(k==='tolerance')return m.startsWith('清除空白页')
  if(m.includes('PDF24')&&!['mode','password'].includes(k))return false
 }
 if(id==='papersize'&&k==='custom')return op.paper==='自定义'
 if(k==='languages'&&op.engine!=='PDF24 · Tesseract')return false
 if(id==='table'&&m.startsWith('PDF24')&&['source','engine','languages'].includes(k))return false
 if(id==='compress'&&((op.level.includes('PDF24')&&['keep','engine'].includes(k))||(op.level==='无损整理'&&k==='engine')))return false
 return true
}
function components(){
 const p=comp.p24||{}
 let fields=[['rapid','RapidOCR · 离线文字识别'],['umi','Umi-OCR · 中英文识别'],['gs','Ghostscript · PDF/A 导出'],['ff','FFmpeg · 音频与视频'],['small','Whisper · 轻量语音模型'],['large','Whisper · 精细语音模型'],['skill','Codex Skill 文件']]
 popup('本地处理',`<div class="hub24"><div class="between"><h2>PDF24 Creator ${e(p.version||'')}</h2><span class="state ${p.ready?'done':''}">${p.ready?'已连接':'未检测到'}</span></div>
 <p>${p.ready?['PDF24 打印机'+(p.printer?'就绪':'未检测到'),'veraPDF '+(p.validator?'就绪':'不可用'),'离线 OCR '+(p.ocr?'就绪':'不可用')].join('　·　'):'请检查本机是否已安装完整版 PDF24 Creator。'}</p>
 ${p.ready?`<div class="flex wrap">${[['box','工具箱'],['creator','Creator'],['reader','阅读器'],['settings','设置'],['home','全部应用']].map(([k,v])=>btn('pdfapp',k,v,'external-link','min')).join('')}</div>`:''}</div>
 <p class="small">编辑、签名、表单、裁剪、书签和账单均可在当前窗口完成。原生窗口在各工具的“更多选项”里。</p>
 ${!comp.rapid?`<div class="hub24"><b>添加中文 OCR 模型</b><p class="small">如需本机识别，复制下载地址，在浏览器下载 1.4.4 的 .whl 文件并直接导入。程序只读取三份已校验的模型。已配置 Umi-OCR 时可跳过。</p><div class="flex wrap">${btn('modelURL','','复制下载地址','copy','min')}${btn('ocrModelImport','','导入模型','folder-open','min')}</div></div>`:''}
 ${fields.map(([id,n])=>`<div class="compRow between"><b>${n}</b><span class="state ${comp[id]?'done':''}">${comp[id]?'已找到':'未检测到'}</span></div>`).join('')}<p class="small">Office 转换使用本机 Office。重新启动软件可以刷新组件状态。</p>`,'medium',btn('guide24','','接入教程','book-open')+btn('tool','ocr','文字识别与校对','scan-text')+btn('close','','完成','','primary'))
}
function printer24(){
 const p=comp.p24||{}
 popup('PDF 虚拟打印',`<div class="hub24"><div class="between"><h2>PDF24</h2><span class="state ${p.printer?'done':''}">${p.printer?'打印机已安装':'未检测到打印机'}</span></div><p>在需要打印的程序中按 Ctrl + P，选择 PDF24，检查纸张和页数。点“打印”后，在助手中预览并保存 PDF。</p></div><p>只想把 Office 文档导出 PDF，也可从本软件直接转换。</p>`,'medium',btn('native','virtual','系统打印机','printer')+(p.ready?btn('pdfapp','settings','PDF24 设置','settings'):'')+btn('tool','officepdf','Office 转 PDF','arrow-right','primary'))
}
