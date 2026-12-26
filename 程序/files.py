from core import *
import difflib,zipfile,collections
def named(p,used):
 name=p.name;i=1
 while name.casefold() in used:
  i+=1;name=f'{p.stem} ({i}){p.suffix}'
 used.add(name.casefold());return name
def zipwork(c):
 o=c.o;dst=c.dst;lst=c.files
 if o['mode'].startswith('分别'):
  for f in lst:
   if suffix(f)!='zip':raise ValueError('本模式只处理 ZIP。')
   base=unique(dst/fname(f.stem));base.mkdir()
   with zipfile.ZipFile(f) as z:
    if len(z.filelist)>50000 or sum(i.file_size for i in z.filelist)>min(4*1024**3,shutil.disk_usage(dst).free*.8):raise ValueError('压缩包展开后过大，请检查预计体积。')
    for e in z.infolist():
     c.check()
     path=e.filename.replace('\\','/')
     if any(k=='..' or ':' in k for k in path.split('/')) or path.startswith('/'):raise ValueError('压缩包中有越界路径，已停止。')
     out=base.joinpath(*[fname(k,150) for k in path.split('/') if k])
     if e.is_dir():out.mkdir(exist_ok=True,parents=True);continue
     out.parent.mkdir(exist_ok=True,parents=True)
     with z.open(e) as inf,unique(out).open('xb') as of:shutil.copyfileobj(inf,of)
  return
 for sub in ([lst] if o['mode'].startswith('合并') else [[f] for f in lst]):
  used=set()
  with zipfile.ZipFile(unique(dst/(fname(o['name'] if o['mode'].startswith('合并') else sub[0].stem)+'.zip')),'w',zipfile.ZIP_DEFLATED) as a:
   for f in sub:c.check();a.write(f,named(f,used))
def textparts(p):
 if suffix(p)=='pdf':
  with openpdf(p) as d:
   for i,page in enumerate(d):yield '第 '+str(i+1)+' 页',page.get_text()
 elif suffix(p)=='docx':
  from docx import Document
  d=Document(p);yield '正文','\n'.join(t.text for t in d.paragraphs)
  for i,t in enumerate(d.tables):yield f'表格 {i+1}','\n'.join(' '.join(c.text for c in r.cells) for r in t.rows)
 elif suffix(p)=='pptx':
  from pptx import Presentation
  for i,s in enumerate(Presentation(p).slides):yield f'幻灯片 {i+1}','\n'.join(getattr(sh,'text','') for sh in s.shapes)
 elif suffix(p)=='xlsx':
  from offices import book
  for n,rows in book(p):yield n,'\n'.join(' '.join(map(str,r)) for r in rows)
 else:yield '正文',readtxt(p)
def handle(c):
 id=c.id;o=c.o;dst=c.dst;lst=c.files
 if id in ('rename','time'):
  shutil.copy2(c.f,dst)
  if id=='time':
   t=datetime.datetime.strptime(o['date'],'%Y-%m-%d %H:%M').timestamp();os.utime(dst,(t,t))
  return
 if id in ('sort','zip','backup','mkdir'):dst.mkdir()
 if id=='zip':return zipwork(c)
 if id=='mkdir':
  for s in readtxt(c.f).splitlines():
   if s.strip():unique(dst/fname(s)).mkdir()
  return
 if id in ('sort','backup'):
  for f in lst:
   c.check(f.name);ext=suffix(f);d=dst
   if id=='sort':
    cat='图片' if ext in imgs else '文档' if ext in DOC.split()+['pdf','txt','csv'] else '音视频' if ext in MEDIA.split() else '其他'
    key={'扩展名':ext or '无扩展名','文件类别':cat,'修改月份':datetime.datetime.fromtimestamp(f.stat().st_mtime).strftime('%Y-%m')}[o['mode']]
    d=dst/fname(key);d.mkdir(exist_ok=True)
   target=unique(d/f.name);shutil.copy2(f,target)
   if id=='backup' and digest(target)!=digest(f):raise ValueError('副本与原件不一致。')
  return
 if id=='diff':
  a,b=lst
  if a.stat().st_size+b.stat().st_size>10*1024**2:raise ValueError('文本合计超过 10 MB，建议分段对比。')
  dst.write_text(difflib.HtmlDiff(wrapcolumn=90).make_file(readtxt(a).splitlines(),readtxt(b).splitlines(),html.escape(a.name),html.escape(b.name)),encoding='utf8');return
 if id=='find':
  rows=[['文件','位置','行','内容']];q=o['query'].casefold()
  for f in lst:
   c.check(f.name)
   try:
    for where,part in textparts(f):
     for i,s in enumerate(part.splitlines(),1):
      if q in s.casefold():rows.append([str(f),where,i,s[:1200]])
   except Exception as exc:rows.append([str(f),'无法读取','',str(exc)[:120]])
  c.note('结果中记录了命中位置与无法读取的项目。')
 elif id=='visualdup':
  rows=[['图片 A','图片 B','差异位数']];hashes=[]
  for f in lst:
   c.check(f.name);im=image(f).convert('L').resize((9,8));arr=list(im.getdata())
   h=sum(int(arr[i]>arr[i+1])<<i for i in range(72) if (i+1)%9)
   for p,v in hashes:
    n=(v^h).bit_count()
    if n<=o['tolerance']:rows.append([str(p),str(f),n])
   hashes.append((f,h))
  c.note(f'找到 {len(rows)-1} 对候选。请目视确认。')
 else:
  groups=collections.defaultdict(list)
  for p in lst:
   c.check('校验 '+p.name);s=p.stat()
   h=digest(p) if o.get('hash',True) else ''
   groups[h].append([p.name,str(p),s.st_size,datetime.datetime.fromtimestamp(s.st_mtime).isoformat(timespec='seconds'),h])
  rows=[['文件名','路径','字节数','修改时间','SHA-256']]
  for key,g in groups.items():
   if id!='dedup' or len(g)>1:rows.extend(g)
  if id=='dedup':c.note(f'发现 {sum(len(g)>1 for g in groups.values())} 组完全重复的文件，仅生成报告。')
 sheets=[('清单',rows)]
 if id=='listdir' and o.get('speed'):
  c.check('测试结果盘读写速度');block=os.urandom(1024**2);tmp=c.dir/'speed.tmp'
  start=time.perf_counter()
  with tmp.open('xb',buffering=0) as stream:
   for i in range(32):stream.write(block)
   os.fsync(stream.fileno())
  mid=time.perf_counter()
  with tmp.open('rb',buffering=0) as stream:
   for i in range(32):
    if stream.read(len(block))!=block:raise ValueError('回读校验失败。')
  end=time.perf_counter();tmp.unlink()
  sheets.append(('读写测试',[['测试位置','写入 MB/s','读取 MB/s','说明'],[str(c.dst.anchor),round(32/(mid-start),2),round(32/(end-mid),2),'32 MiB 顺序读写，受系统缓存影响']]))
 exportbook(dst,sheets)
