from core import *
import zipfile,logging
logging.getLogger().setLevel(logging.WARNING)
try:fitz.TOOLS.mupdf_display_errors(False)
except Exception:pass
def validate(c):
 p=c.dst;ext=suffix(p)
 if p.is_dir():
  files=[f for f in p.rglob('*') if f.is_file()]
  if not files and c.id!='mkdir':raise ValueError('没有生成结果。')
  if c.id in ('split','ocr'):
   for f in files:
    if suffix(f)=='pdf':
     with openpdf(f) as doc:pass
  c.note(f'{len(files)} 个文件。' if c.id!='mkdir' else f'{len(list(p.iterdir()))} 个目录。');return
 if c.id in ['time','rename']:
  if digest(c.f)!=digest(p):raise ValueError('副本校验失败。')
  return
 if not p.is_file() or not p.stat().st_size:raise ValueError('没有生成有效的输出文件。')
 if ext=='pdf':
  with openpdf(p,{'password':c.o.get('newpass','') or c.o.get('password','')}) as d:
   if d.needs_pass and c.id=='lock' and c.o['mode'].startswith('移除'):raise ValueError('未能移除原密码。')
   if c.id=='lock' and c.o['mode'].startswith('设置') and not d.needs_pass:raise ValueError('密码保护验证失败。')
   c.u['pages']=len(d)
   d[0].get_pixmap(matrix=fitz.Matrix(.1,.1))
 elif ext in ['docx','pptx','xlsx','zip','epub']:
  with zipfile.ZipFile(p) as z:
   if z.testzip():raise ValueError('文档包内部校验失败。')
 elif ext in imgs:
  with Image.open(p) as im:im.verify()
 elif ext in MEDIA.split():
  import av
  with av.open(str(p)) as r:
   if not r.streams or next(r.decode(),None) is None:raise ValueError('媒体无法解码。')
def dispatch(c):
 cat=S[c.id]['cat']
 from suite_ops import special
 if special(c):return validate(c)
 if c.id in ('editpdf','signpdf','application','invoice'):
  from paperforms import handle
  handle(c)
  return validate(c)
 if c.id in ['subtitle','iwork']:
  import extras
  (extras.apple if c.id=='iwork' else extras.transcribe)(c)
  return validate(c)
 if c.id in ['legacy','officepdf'] or cat=='office':import offices as mod
 elif cat in ('pdf','convert','scan'):import pdfops as mod
 elif cat in ('media','image'):import media as mod
 elif cat=='files':import files as mod
 else:raise ValueError('此操作需要图形界面。')
 mod.handle(c);validate(c)
def statefile(key):
 if not re.fullmatch('[0-9a-f]{16}',key or ''):raise ValueError('无效任务编号。')
 return DATA/'tasks'/(key+'.json')
def current(key):
 j=readjson(statefile(key))
 if not j:raise ValueError('任务记录不存在。')
 if j['state'] in ['running','paused'] and j.get('pid'):
  import psutil
  if not psutil.pid_exists(j['pid']):
   j['state']='interrupted';j['msg']='上次运行中断，可重试未完成的文件。'
 return j
def listing(limit=60):
 paths=sorted((DATA/'tasks').glob('*.json'),key=lambda f:f.stat().st_mtime,reverse=True)
 jobs=[]
 for f in paths[:limit]:
  try:
   j=current(f.stem)
   jobs.append({k:j.get(k) for k in ('id','title','state','key','at','msg','done','source','dir')}|dict(total=len(j['units']),first=j['units'][0]['source'],count=len(j['paths']),matches=' '.join([Path(p).name for p in j['paths']]+[u['name'] for u in j['units'] if u.get('name')])[:24000]))
  except Exception:continue
 return jobs
def errtext(ex):
 if isinstance(ex,PermissionError):return '没有写入权限，或文件正被占用。请关闭占用程序或更换输出位置。'
 if isinstance(ex,FileNotFoundError):return '输入文件或组件已移动。'+str(ex)[:140]
 if isinstance(ex,fitz.FileDataError):return '文件损坏、格式不符或无法读取。请检查原件。'
 return str(ex).strip()[:450] or type(ex).__name__
def perform(j,o):
 key=j['key'];path=statefile(key);base=Path(j['dir']);ctrl=path.with_suffix('.ctl')
 j.update(pid=os.getpid(),state='running',msg='准备中')
 writejson(path,j);last=0
 def tick(msg='',force=False):
  nonlocal last
  if not force and time.monotonic()-last<.15:return
  while ctrl.exists():
   action=ctrl.read_text('utf8').strip()
   if action=='stop':raise Halt()
   if action!='pause':break
   if j['state']!='paused':j.update(state='paused',msg='已暂停');writejson(path,j)
   time.sleep(.2)
  prev=j['state'];j['state']='running'
  if msg or force or prev=='paused':
   j['msg']=msg or '处理中';writejson(path,j)
  last=time.monotonic()
 try:
  base.mkdir(parents=True,exist_ok=False)
  for i,u in enumerate(j['units']):
   tick(f"第 {i+1} / {len(j['units'])} 项",True)
   u.update(state='running');tick('读取 '+u['source'],True)
   try:
    for n in u['indices']:
     p=Path(j['paths'][n]);st=p.stat()
     if [st.st_size,st.st_mtime_ns]!=j['inputs'][n]:raise ValueError('文件已变更，请重新选择并预览。')
    with tempfile.TemporaryDirectory(prefix='.processing-',dir=base,ignore_cleanup_errors=True) as td:
     ctx=Context(j,o,u,Path(td),tick);dispatch(ctx);tick('核对结果',True)
     target=unique(base/u['name'])
     if ctx.dst.resolve().parent!=Path(td).resolve():raise ValueError('输出文件名不合法。')
     output_size=size(ctx.dst);ctx.dst.rename(target)
     if ctx.id=='ocr':
      from ocrreview import write_review
      write_review(ctx)
     u.update(state='done',output=str(target),bytes=output_size,notes=ctx.notes)
   except Halt:raise
   except Exception as ex:
    reason=errtext(ex)
    for k,v in o.items():
     if v and any(f['t']=='password' and f['k']==k for f in S[j['id']]['opts']):reason=reason.replace(str(v),'***')
    u.update(state='failed',error=reason)
   j.update(done=sum(x.get('state')=='done' for x in j['units']))
   writejson(path,j)
  j['state']='done' if j['done']==len(j['units']) else ('partial' if j['done'] else 'failed')
  j['msg']=f"已完成 {j['done']} / {len(j['units'])} 项"
 except Halt:
  j.update(state='stopped',msg='已取消，保留已完成的结果。')
 except Exception as ex:j.update(state='failed',msg=errtext(ex))
 finally:
  for u in j['units']:
   if u['state'] in ('waiting','running'):u['state']='stopped' if j['state']=='stopped' else 'failed'
  try:ctrl.unlink(missing_ok=True)
  except Exception:pass
  j.update(finished=stamp());writejson(path,j)
  try:base.rmdir()
  except OSError:pass
 return j
if __name__=='__main__':
 a=json.loads(sys.stdin.buffer.read().decode('utf8'))
 perform(*a)
