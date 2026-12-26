from core import *
import struct
Z=SEVENZIP
def seven(c,f,*args,limit=40000000):
 if not Z.is_file():raise ValueError('缺少 7-Zip 组件。')
 proc=subprocess.Popen([str(Z),args[0],'-sccUTF-8','-bd','-p-','-y',*args[1:],'--',str(f)],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,creationflags=HIDE,cwd=c.dir)
 try:
  data=proc.stdout.read(limit+1)
  if len(data)>limit:raise ValueError('文档过大，已停止。')
  if proc.wait(timeout=90):raise ValueError('文件加密、损坏或格式不受支持。')
  return data
 finally:
  if proc.poll() is None:proc.kill();proc.wait()
  proc.stdout.close()
def unpack(c):
 c.dst.mkdir()
 for f in c.files:
  c.check('解压 '+f.name)
  if suffix(f) not in ('zip','rar','tar','7z','gz','bz2'):raise ValueError('请加入支持的压缩包。')
  lines=seven(c,f,'l','-ba','-slt').decode('utf8','replace').replace('\r','')
  records=[dict(line.split(' = ',1) for line in block.splitlines() if ' = ' in line) for block in lines.split('\n\n') if 'Path = ' in block]
  if len(records)>30000 or sum(int(r['Size'] or '0') for r in records)>min(4*1024**3,shutil.disk_usage(c.dir).free*.75):raise ValueError('解压后过大，已停止。')
  for rec in records:
   name=rec.get('Path','').replace('\\','/')
   if not name or name.startswith('/') or ':' in name or '..' in name.split('/') or any(rec.get(k) for k in ['Symbolic Link','Hard Link','Reparse Point']) or rec.get('Encrypted')=='+' or re.search(r'(?:^|\s)l[rwx-]{9}',rec.get('Attributes','')):raise ValueError('含链接、加密项或不安全路径，已停止。')
  dest=unique(c.dst/fname(f.stem));dest.mkdir()
  c.cmd([Z,'x','-bd','-p-','-aou','-y','-o'+str(dest),'--',f])
  if any(p.is_symlink() or p.is_junction() or not p.resolve().is_relative_to(dest.resolve()) for p in dest.rglob('*')):raise ValueError('发现异常文件路径，未交付。')
def chm(c):
 from bs4 import BeautifulSoup
 raw=seven(c,c.f,'e','-so','-r','-i!*.htm','-i!*.html',limit=18000000)
 if not raw:raise ValueError('CHM 中没有可读取的网页正文。')
 try:s=raw.decode('utf-8-sig')
 except UnicodeError:s=raw.decode('gb18030','replace')
 soup=BeautifulSoup(s,'html.parser')
 for t in soup(['script','style','noscript','object','iframe','svg','head']):t.decompose()
 paragraphs=[html.escape(t.strip()) for t in soup.stripped_strings if t.strip()]
 if not paragraphs:raise ValueError('没有提取到静态文字。')
 # Rebuild from escaped text only. Never run HTML Help or load its resources.
 user_css='body{font-family:sans-serif;font-size:11pt;line-height:1.45}p{margin:0 0 5pt}h1{font-size:18pt}'
 story=fitz.Story(html='<html lang="zh-CN"><body><h1>'+html.escape(c.f.stem)+'</h1><p>'+'</p><p>'.join(paragraphs)+'</p></body></html>',user_css=user_css)
 writer=fitz.DocumentWriter(str(c.dst))
 try:
  for i in range(1200):
   c.check(f'正文排版 {i+1}');dev=writer.begin_page(fitz.Rect(0,0,595,842));more,_=story.place(fitz.Rect(48,48,547,794));story.draw(dev);writer.end_page()
   if not more:break
  else:raise ValueError('文档过长，请拆分后转换。')
 finally:writer.close()
 c.note('仅提取静态文字，按文档包顺序重排。未执行脚本、嵌入对象或外部链接。')
def mobi(c):
 title=c.f.stem[:120];parts=['<html><head><title>'+html.escape(title)+'</title></head><body>'];imgs=[];total=0
 with openpdf(c.f,c.o) as doc:
  if doc.is_reflowable:doc.layout(width=520,height=760,fontsize=14)
  for i,p in enumerate(doc):
   c.check(f'重排第 {i+1} 页')
   text=p.get_text(sort=True).strip()
   if text:parts.append('<p>'+html.escape(text).replace('\n','<br/>')+'</p>')
   else:
    im=render(p,120);im.thumbnail((1200,1600));data=enc(im,'JPEG',quality=87)
    imgs.append(data);total+=len(data)
    if total>180000000:raise ValueError('图像较多，请先拆分文档。')
    parts.append(f'<img recindex="{len(imgs):05}"/>')
   if not doc.is_reflowable:parts.append('<mbp:pagebreak/>')
 parts.append('</body></html>');data=''.join(parts).encode('utf8')
 # Uncompressed PalmDOC records with a MOBI6 header and optional JPEG records.
 records=[data[i:i+4096] for i in range(0,len(data),4096)]
 n=len(records)
 if n+len(imgs)>65000:raise ValueError('电子书过大，请分段处理。')
 name=title.encode('utf8')
 h=bytearray(16+232)
 struct.pack_into('>HHIHHI4sIIIII',h,0,1,0,len(data),n,4096,0,b'MOBI',232,2,65001,int.from_bytes(os.urandom(4),'big'),6)
 for pos in [*range(40,80,4),152,168,224,228,232,236,244]:struct.pack_into('>I',h,pos,0xffffffff)
 struct.pack_into('>IIII',h,80,1,len(h),len(name),0x804)
 struct.pack_into('>II',h,104,6,n+1 if imgs else 0xffffffff)
 struct.pack_into('>HH',h,192,1,n+len(imgs))
 records=[bytes(h)+name+b'\x00'*8]+records+imgs
 pdb=bytearray(78);pdb[:8]=b'PDFTools';t=int(time.time())+2082844800
 struct.pack_into('>II',pdb,36,t,t)
 struct.pack_into('>8sIIH',pdb,60,b'BOOKMOBI',len(records)+1,0,len(records))
 offset=len(pdb)+len(records)*8+2
 with c.dst.open('wb') as f:
  f.write(pdb)
  for i,r in enumerate(records):f.write(struct.pack('>II',offset,i));offset+=len(r)
  f.write(b'\0\0')
  for r in records:f.write(r)
 with openpdf(c.dst) as test:
  if not test.page_count or not any(p.get_text().strip() or min(p.get_pixmap(matrix=fitz.Matrix(.4,.4)).samples)<246 for p in test):raise ValueError('电子书回读未见内容，请检查原文档。')
 c.note('已回读 MOBI6。文字按阅读顺序重排，有文字页面的插图和复杂样式不会保留。')
def slideshow(c):
 with openpdf(c.f,c.o) as d:
  ids=ranges(c.o.get('pages'),len(d));frames=[];total=0
  for i,n in enumerate(ids):
   c.check(f'导出第 {n+1} 页')
   im=render(d[n],130);im.thumbnail((1680,2080))
   if c.id=='export24':
    ImageOps.pad(im,(1280,960),color='white').save(c.dir/f'p{i:06}.jpg',quality=93)
   else:
    data=base64.b64encode(enc(im,'JPEG',quality=90)).decode();total+=len(data)
    if total>220000000:raise ValueError('演示过长，可在高级选项指定页码。')
    frames.append('data:image/jpeg;base64,'+data)
 if c.id=='export24':
  c.cmd([FF,'-nostdin','-v','error','-framerate','1','-i',c.dir/'p%06d.jpg','-c:v','mjpeg','-q:v','3','-f','swf',c.dst])
  with c.dst.open('rb') as f:
   if f.read(3)!=b'FWS':raise ValueError('SWF 文件校验失败。')
  c.note('SWF 每页一帧，仅供旧系统使用。')
  return
 c.dst.write_text("""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; img-src data:; style-src 'unsafe-inline'"><title>"""+html.escape(c.f.stem)+"""</title><style>body{margin:0;color:#fff;background:#152237;font:16px system-ui;display:grid;place-items:center;height:100dvh;grid-template-rows:1fr 72px}img{max-width:95vw;max-height:calc(100dvh - 100px);box-shadow:0 12px 35px #060c15;cursor:pointer}button{background:#293d60;color:white;font:inherit;padding:9px 23px;border:none;border-radius:9px;cursor:pointer}button:disabled{opacity:.45}span{margin:0 20px}</style><img alt="文档页面" id="page"><footer><button id="prev">上一页</button><span id="pos"></span><button id="next">下一页</button></footer><script>const pages="""+json.dumps(frames)+""";let n=0;function show(i){n=Math.min(Math.max(i,0),pages.length-1);page.src=pages[n];pos.textContent=(n+1)+' / '+pages.length;prev.disabled=n===0;next.disabled=n===pages.length-1;if(!matchMedia('(prefers-reduced-motion: reduce)').matches)page.animate([{transform:'perspective(1200px) rotateY(-14deg)',opacity:.55},{transform:'none',opacity:1}],{duration:220})}prev.onclick=()=>show(n-1);page.onclick=next.onclick=()=>show(n+1);onkeydown=e=>{if(e.key==='ArrowRight')show(n+1);if(e.key==='ArrowLeft')show(n-1)};show(0)</script></html>""",encoding='utf8')
def convert(c):
 if c.id=='zip':unpack(c)
 elif c.id in ('html','export24'):slideshow(c)
 elif suffix(c.f)=='chm':chm(c)
 else:mobi(c)
