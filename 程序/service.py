from engine import *
from extras import whispermodel
from connector24 import installation,handoff
PREFS=DATA/'preferences.json'
def components():
 pdf=installation()
 from local_models import options
 return dict(rapid=options() is not None,installed=INSTALLED,profileDir=str(PROFILE),umi=UMI.is_file(),pdf24=bool(P24),p24=pdf,gs=GS.is_file(),ff=bool(FF),small=bool(whispermodel()),large=bool(whispermodel(True)),skill=(ROOT/'Codex Skill'/'pdf-tools'/'SKILL.md').is_file(),tutorial=(APP/'guide.json').exists(),build='4.1',sevenzip=SEVENZIP.is_file(),sources={b:sum(a['brand']==b for t in S.values() for a in t.get('aliases',[])) for b in ('CleverPDF','万彩办公大师')})
def make(req,source='桌面'):
 if not isinstance(req,dict) or not isinstance(req.get('files',[]),list):raise ValueError('请用 files 数组指定输入文件。')
 title=req.get('title','')
 if not isinstance(title,str) or len(title)>60:raise ValueError('任务名称不符合要求。')
 j,o=preflight(req.get('id',''),req.get('files',[]),req.get('options') or {},req.get('out',''),title)
 j.update(source=source)
 return j,o
def launch(j,o):
 for n,p in enumerate(j['paths']):
  st=Path(p).stat()
  if [st.st_size,st.st_mtime_ns]!=j['inputs'][n]:raise ValueError('预览后文件发生了变化，请重新预览。')
 path=statefile(j['key'])
 if path.exists():raise ValueError('任务已提交，请勿重复提交。')
 p=subprocess.Popen([sys.executable,'-B','-X','utf8',str(APP/'engine.py')],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,cwd=APP,creationflags=HIDE)
 try:
  j.update(pid=p.pid,state='running',msg='准备中')
  writejson(path,j)
  p.stdin.write(json.dumps([j,o],ensure_ascii=False).encode('utf-8'));p.stdin.close()
 except BaseException:
  p.kill();p.wait();raise
 return p
def control(key,action):
 if current(key)['state'] not in ['running','paused']:raise ValueError('任务当前没有运行。')
 f=statefile(key).with_suffix('.ctl')
 if action=='resume':f.unlink(missing_ok=True)
 elif action in ('pause','stop'):f.write_text(action,encoding='utf8')
 else:raise ValueError('未知的任务控制操作。')
def info(files,tool=''):
 kind=S.get(tool,{});types=kind.get('types',['*']);ret=[];omitted=0
 for f in files:
  p=safe_local(f)
  paths=sorted(p.iterdir(),key=lambda i:i.name.casefold()) if p.is_dir() else [p]
  for q in paths:
   if not q.is_file() or q.name.startswith(('~$','.')) or (p.is_dir() and q.is_symlink()):continue
   if '*' not in types and suffix(q) not in types:omitted+=1;continue
   ret.append(dict(name=q.name,path=str(q),ext=suffix(q),bytes=q.stat().st_size))
 return dict(files=ret,omitted=omitted)
def proof(key,i,text=None):
 j=current(key)
 if j['id']!='ocr':raise ValueError('请从文字识别记录打开校对。')
 u=j['units'][int(i)];p=safe_local(u['output'])
 if not p.is_relative_to(Path(j['dir'])):raise ValueError('无效的结果路径。')
 if text is not None:
  dest=unique(Path(j['dir'])/(fname(p.stem)+'_校对稿.txt'))
  with dest.open('x',encoding='utf-8-sig') as f:f.write(text)
  return str(dest)
 if p.is_dir():p=p/'可搜索原版.pdf'
 if suffix(p)=='pdf':
  with openpdf(p) as doc:s='\n\n'.join(page.get_text(sort=True).strip() for page in doc)
 elif suffix(p)=='docx':
  from docx import Document
  s='\n'.join(t.text for t in Document(p).paragraphs)
 elif suffix(p)=='txt':s=p.read_text('utf-8-sig')
 elif suffix(p)=='jsonl':s='\n'.join(json.loads(t)['text'] for t in p.read_text('utf8').splitlines())
 else:
  import csv
  with p.open(encoding='utf-8-sig') as f:s='\n'.join(t[1] for t in list(csv.reader(f))[1:] if len(t)>1)
 if len(s)>1500000:raise ValueError('文字较长，请打开结果文件在外部校对。')
 return s
def preview(path,page=0,small=False,password=''):
 f=safe_local(path);page=int(page);s=108 if small else 1370
 if suffix(f)=='pdf':
  with openpdf(f,{'password':password}) as d:
   n=len(d);p=d[max(0,min(page,n-1))];z=s/max(p.rect.width,p.rect.height)
   pix=p.get_pixmap(matrix=fitz.Matrix(z,z),alpha=False,colorspace=fitz.csRGB)
   data=pix.tobytes('png')
 elif suffix(f) in imgs:
  with Image.open(f) as im:
   n=getattr(im,'n_frames',1);im.seek(max(0,min(page,n-1)));im.draft('RGB',(s,s));im.thumbnail((s,s));data=enc(rgb(ImageOps.exif_transpose(im)))
 else:raise ValueError('内置预览支持图片和 PDF。')
 return dict(pages=n,url='data:image/png;base64,'+base64.b64encode(data).decode('ascii'))
def retry_data(key,all=False):
 j=current(key);idx=list(range(len(j['paths']))) if all else [i for u in j['units'] if u['state']!='done' for i in u['indices']]
 if not idx and j['paths']:raise ValueError('没有待重试的项目。')
 op=j['opt'].copy()
 if j['id']=='rename' and idx and not all:op['start']+=idx[0]
 return dict(id=j['id'],files=[j['paths'][i] for i in idx],options=op,title=j['title'],out=j['base'])
