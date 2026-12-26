from more import *
import io,os,shutil,time,subprocess,uuid,hashlib,sys,random,tempfile,traceback,html,datetime,base64,contextlib
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageEnhance
import pymupdf as fitz
try:
 import pillow_heif
 pillow_heif.register_heif_opener()
except ImportError:pass

BIN=PROFILE/'组件'
FONT=Path(os.environ.get('WINDIR',r'C:\Windows'))/'Fonts'/'msyh.ttc'
UMI=BIN/'Umi-OCR'/'UmiOCR-data'/'plugins'/'win7_x64_RapidOCR-json'/'RapidOCR-json.exe'
GS=BIN/'gs'/'bin'/'gswin64c.exe'
P24=next((Path(os.environ.get(k,''))/'PDF24'/'pdf24-DocTool.exe' for k in ['ProgramFiles','ProgramFiles(x86)'] if (Path(os.environ.get(k,''))/'PDF24'/'pdf24-DocTool.exe').is_file()),None)
if not P24:
 try:
  import winreg
  with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'SOFTWARE\PDF24') as key:
   exe=Path(winreg.QueryValueEx(key,'InstallDir')[0])/'pdf24-DocTool.exe'
   if exe.is_absolute() and exe.is_file():P24=exe
 except OSError:pass
FF=next(iter((BIN/'python'/'imageio_ffmpeg'/'binaries').glob('ffmpeg*.exe')),None)
if not FF:
 try:
  import imageio_ffmpeg
  FF=Path(imageio_ffmpeg.get_ffmpeg_exe())
 except (ImportError,RuntimeError,OSError):pass
program_files = Path(os.environ.get('ProgramFiles', r'C:\Program Files'))
if not GS.is_file():
 GS=next(iter(sorted(program_files.glob('gs/gs*/bin/gswin64c.exe'),reverse=True)),GS)
SEVENZIP=BIN/'7-Zip'/'7z.exe'
if not SEVENZIP.is_file():SEVENZIP=program_files/'7-Zip'/'7z.exe'
HIDE=0x8000000
def stamp():return datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
def suffix(p):return p.suffix[1:].lower()
def writejson(p,obj):
 p.parent.mkdir(parents=True,exist_ok=True)
 tmp=p.with_name(p.name+'.'+uuid.uuid4().hex+'.tmp')
 tmp.write_text(json.dumps(obj,ensure_ascii=False),encoding='utf8')
 for i in range(20):
  try:os.replace(tmp,p);return
  except PermissionError:time.sleep(.02)
 os.replace(tmp,p)
def readjson(p,d=None):
 try:return json.loads(p.read_text('utf-8-sig'))
 except (ValueError,OSError):return d
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def plain(s):
 s=str(s).strip()
 return "'"+s if s.startswith(('=','+','-','@','\t')) else s
def readtxt(p):
 b=p.read_bytes()
 if b.startswith((b'\xff\xfe',b'\xfe\xff')):return b.decode('utf-16')
 for enc in ['utf-8-sig','gb18030','utf-16']:
  try:return b.decode(enc)
  except UnicodeError:pass
 return b.decode('utf8','replace')
def fname(s,limit=100):
 s=re.sub(r'[<>:/\\|?*\x00-\x1f"]','_',str(s)).strip()[:limit].rstrip(' .')
 if re.fullmatch(r'(?i)(con|prn|nul|aux|com[1-9]|lpt[1-9])(\..*)?',s):s='_'+s
 return s or '未命名'
def unique(p):
 if not p.exists():return p
 for i in range(2,100000):
  q=p.with_name(f'{p.stem} ({i}){p.suffix}')
  if not q.exists():return q
 raise ValueError('重名文件太多，请更换目录。')
def ranges(s,n):
 if not str(s or '').strip():return list(range(n))
 r=[]
 for a in re.split(r'[,，;；\s]+',s.strip()):
  m=re.fullmatch(r'([0-9]+)(?:[-~至–]([0-9]+))?',a)
  if not m:raise ValueError('页码格式有误，例如 1,3,5-8。')
  l=int(m[1]);h=int(m[2] or l)
  if not 1<=min(l,h)<=max(l,h)<=n:raise ValueError(f'页码 {a} 越界，文档共有 {n} 页。')
  k=1 if h>=l else -1;r.extend(range(l-1,h-1+k,k))
  if len(r)>100000:raise ValueError('指定页数过多。')
 return r
def openpdf(p,o=None):
 d=fitz.open(str(p))
 if d.needs_pass and not d.authenticate((o or {}).get('password','')):
  d.close();raise ValueError('文件加密，请在高级选项中输入正确的原密码。')
 if not d.page_count:raise ValueError('文档没有可用页面。')
 return d
def image(p):
 with Image.open(p) as im:
  im=ImageOps.exif_transpose(im)
  return im.copy()
def rgb(im):
 if im.mode in ('RGBA','LA','P') or 'transparency' in im.info:
  tmp=im.convert('RGBA');bg=Image.new('RGB',im.size,'white');bg.paste(tmp,mask=tmp.getchannel('A'));return bg
 return im.convert('RGB')
def enc(im,kind='PNG',**opts):
 b=io.BytesIO();im.save(b,format=kind,**opts);return b.getvalue()
def render(page,dpi=145):
 z=min(dpi/72,8500/max(page.rect.width,page.rect.height))
 pix=page.get_pixmap(matrix=fitz.Matrix(z,z),alpha=False,colorspace=fitz.csRGB)
 return Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
def savepdf(d,p,**kw):
 if not d.page_count:raise ValueError('处理结果没有页面，请检查所选范围。')
 d.save(str(p),garbage=4,deflate=True,use_objstms=1,**kw)
def picked(s,o):
 return [i for i in s if ('*' in o['types'] or suffix(i) in o['types'])]
def size(p):
 if p.is_file():return p.stat().st_size
 return sum(f.stat().st_size for f in p.rglob('*') if f.is_file())
def safe_local(p):
 if str(p).startswith(('\\\\','//')):raise ValueError('请选择本机磁盘上的路径。')
 return Path(p).expanduser().absolute()
def parse(id,opt):
 if id not in S:raise ValueError('未找到此工具。')
 t=S[id];d={}
 if t['desktop']:raise ValueError('该功能需要从桌面界面启动。')
 for k in opt:
  if not any(q['k']==k for q in t['opts']):raise ValueError('未知选项 '+str(k))
 for f in t['opts']:
  k=f['k'];v=opt.get(k,f['d'])
  if f['t']=='num':
   try:v=int(v)
   except Exception:raise ValueError(f['n']+'需要整数。')
   if not f['v'][0]<=v<=f['v'][1]:raise ValueError(f['n']+'超出可选范围。')
  elif f['t']=='bool':
   if type(v) is not bool:raise ValueError(f['n']+'应为开关值。')
  elif f['t']=='select':
   if v not in f['v']:raise ValueError(f['n']+'不支持此选项。')
  elif not isinstance(v,str) or len(v)>(24000000 if k=='payload' else 10000):raise ValueError(f['n']+'过长，请缩小图片或分批处理。')
  d[k]=v
 if d.get('engine')=='PDF24 Creator' and not P24:raise ValueError('当前未检测到独立安装的 PDF24 Creator，请改用内置处理。')
 if d.get('engine')=='Umi-OCR' and not UMI.is_file():raise ValueError('未找到 Umi-OCR 组件。')
 if id=='papersize' and d['paper']=='自定义' and not re.fullmatch(r'[1-9][0-9]{0,3}(?:\.[0-9]+)?x[1-9][0-9]{0,3}(?:\.[0-9]+)?(?:mm|cm|inch)',d['custom']):raise ValueError('尺寸请填写为 210x297mm 或 8.5x11inch。')
 if (id in ('papersize','textpdf') or id=='export24' and d['kind'] not in ('EPUB','SWF 逐帧演示')) and not P24:raise ValueError('未检测到 PDF24 Creator。')
 if id=='mark' and d['mode']=='图片':
  if not d['art'] or suffix(safe_local(d['art'])) not in IMG.split() or not safe_local(d['art']).is_file():raise ValueError('请选择本机水印图片。')
 elif id=='stamp' and d['mode']!='文字':pass
 elif id=='unmark' and d['mode']=='指定嵌入图片' and not re.fullmatch('[0-9a-f]{64}',d['fingerprint']):raise ValueError('请先选择图片。')
 elif id=='link' and not d['mode'].startswith('按清单'):
  if d['external'] and (not d['target'].strip().isdigit() or suffix(safe_local(d['external']))!='pdf' or not safe_local(d['external']).is_file()):raise ValueError('链接到外部 PDF 时请选本地 PDF，并填写目标页码。')
  if not d['match'].strip() or not re.fullmatch(r'(?:https?://[^\s<>"]+|[1-9][0-9]*)',d['target'].strip(),re.I):raise ValueError('请填写可搜索的文字和完整网址（http 或 https）或目标页码。')
 elif id in ('redact','read','mark','stamp','find','form','link','batchfield') and not d[{'find':'query','link':'list','batchfield':'fields'}.get(id,'label')].strip():raise ValueError('请先填写要处理的文字。')
 if id=='lock' and d['mode'].startswith('设置') and not d['newpass']:raise ValueError('请先填写新密码。')
 if id=='lock' and d['mode'].startswith('设置') and not all(d[k] for k in ('printing','copying','changing')) and (not d['owner'] or d['owner']==d['newpass']):raise ValueError('限制权限时请另填一个不同的权限密码。')
 if id=='lock' and d['mode'].startswith('移除') and not d['password']:raise ValueError('移除密码需提供当前打开密码。')
 if id=='code' and d['mode'].startswith('生成') and not d['label'].strip():raise ValueError('请输入二维码内容。')
 if id=='rename' and d['mode']=='查找替换' and not d['old']:raise ValueError('请先展开高级选项填写查找内容。')
 return d
def masked(id,o):
 return {k:v for k,v in o.items() if not any(x['k']==k and x['t']=='password' for x in S[id]['opts'])}
def generate_name(id,o,index,src):
 p=src or Path('二维码.png');ext=S[id]['out'];mode=o.get('mode','')
 base=o.get('name','') if S[id]['combine'] else ''
 base=base or (S[id]['n'] if S[id]['combine'] else p.stem+'_'+S[id]['n'])
 if id in ('editpdf','signpdf') and not o.get('name'):base=p.stem+('_已编辑' if id=='editpdf' else '_已签名')
 if id=='invoice':
  if mode=='从 XML 生成' and o['format'].startswith('XRechnung'):ext='xml'
  if not o.get('name'):base={'排版账单':'费用明细','校验电子发票':'电子发票检查报告','从 XML 生成':'电子发票导出'}[mode]
 if id=='rename':
  prefix=o['prefix'];seq=str(index+o['start']).zfill(o['digits'])
  base={'前缀 + 序号':prefix+'_'+seq,'原名前面添加':prefix+p.stem,'原名后面添加':p.stem+prefix,'查找替换':p.stem.replace(o['old'],prefix),'原名 + 序号':p.stem+'_'+seq}[mode]
 if id=='shrink' and o['sequence']:base='交付_'+str(index+1).zfill(3)
 if id=='legacy':ext={'doc':'docx','xls':'xlsx','ppt':'pptx'}[suffix(p)]
 if id=='standard' and mode.startswith('只校验'):ext='html'
 if id=='word':ext=o['format'].lower()
 if id=='ebook':ext=('mobi' if suffix(p)=='pdf' else 'pdf') if o['format']=='自动' else o['format'].lower()
 if id=='shrink' and o['format'].startswith('无损'):ext=o['format'].split()[-1].lower()
 if id=='export24':ext={'SWF 逐帧演示':'swf','Markdown':'md','EPUB':'epub','逐页 SVG':'dir','图像型 PDF':'pdf'}[o['kind']]
 if id=='ocr':ext=['pdf','txt','docx','md','csv','jsonl','dir'][S[id]['opts'][0]['v'].index(o['format'])]
 if id=='tiff':ext='tiff' if mode.startswith('合并') else 'dir'
 if id=='csv':ext='csv' if suffix(p)=='xlsx' else 'xlsx'
 if id=='exif':ext='jpg' if mode.startswith('修改') else 'png' if mode.startswith('清除') else 'txt'
 if id=='cutvideo':ext='mp3' if suffix(p) in 'mp3 wav m4a aac flac ogg opus wma aiff'.split() else 'mp4'
 if id=='frames':ext='gif' if mode.startswith('生成') else 'dir'
 if ext=='auto':ext=o['format'].lower().replace('jpeg','jpg')
 if ext=='same':ext=suffix(p)
 if ext and base.lower().endswith('.'+ext):base=base[:-len(ext)-1]
 return fname(base)+('' if ext in ('dir','') else '.'+ext)
def preflight(id,files,opt=None,out='',title=''):
 t=S.get(id);o=parse(id,opt or {})
 paths=[safe_local(f) for f in files]
 if id in ('editpdf','signpdf','application','invoice'):
  from paperforms import check_inputs
  check_inputs(id,paths,o)
 if id=='ebook' and any((suffix(p)=='pdf' and o['format']=='PDF') or (suffix(p) not in ('pdf','epub') and o['format']=='MOBI') for p in paths):raise ValueError('MOBI 输出接受 PDF 或 EPUB。其他电子书请转 PDF。')
 if id=='code' and o['mode'].startswith('生成'):paths=[]
 if id=='code' and o['mode'].startswith('识别') and not paths:raise ValueError('请添加含条形码或二维码的图片。')
 if len(paths)<t['min'] or (t['max'] and len(paths)>t['max']):raise ValueError('请选择 '+(str(t['min']) if t['max']==t['min'] else '至少 '+str(t['min']))+' 份文件。')
 if len(picked(paths,t))!=len(paths):raise ValueError('包含不适用的文件。支持的类型为 '+', '.join(t['types']))
 if (id=='table' and o['mode'].startswith('PDF24') or id=='text' and o['engine']=='PDF24 Creator') and any(suffix(p)!='pdf' for p in paths):raise ValueError('这一转换方案只支持 PDF，请切回默认方案。')
 infos=[]
 for f in paths:
  if not f.is_file():raise ValueError('文件不存在或已移动：'+f.name)
  stat=f.stat();infos.append([stat.st_size,stat.st_mtime_ns])
 base=safe_local(out) if out else (paths[0].parent if paths and not paths[0].is_relative_to(DATA) else PROFILE)/'PDF工具结果'
 if base.exists() and not base.is_dir():raise ValueError('输出位置必须是文件夹。')
 probe=base
 while not probe.exists() and probe.parent!=probe:probe=probe.parent
 if not os.access(probe,os.W_OK):raise ValueError('输出目录不可写，请换一个位置。')
 jid=uuid.uuid4().hex[:16];d=str(base/f'{datetime.datetime.now():%Y%m%d_%H%M%S}_{fname(title or t["n"],24)}_{jid[:4]}')
 seen=set();units=[]
 for i,group in enumerate([list(range(len(paths)))] if t['combine'] else [[j] for j in range(len(paths))]):
  src=paths[group[0]] if group else None
  name=generate_name(id,o,i,src);cand=Path(name);n=1
  while name.lower() in seen:
   n+=1;name=f'{cand.stem} ({n}){cand.suffix}'
  units.append(dict(indices=group,name=name,conflict=n>1,state='waiting',source=src.name if src else '文字输入'))
  seen.add(name.lower())
 return dict(key=jid,id=id,title=title or t['n'],paths=[str(f) for f in paths],inputs=infos,opt=masked(id,o),dir=d,base=str(base),units=units,state='ready',at=stamp(),done=0,pid=0,source='桌面'),o

class Halt(Exception):pass
class Context:
 def __init__(self,j,o,u,tmp,update):
  self.j=j;self.id=j['id'];self.o=o;self.u=u;self.tmp=tmp;self.update=update;self.notes=[]
  self.dst=tmp/u['name'];self.files=[Path(j['paths'][i]) for i in u['indices']];self.f=self.files[0] if self.files else None
  self.dir=tmp/'.cache';self.dir.mkdir()
 def note(self,s):
  if s not in self.notes:self.notes.append(s)
 def check(self,msg=''):self.update(msg)
 def cmd(self,args,cwd=None,timeout=900):
  proc=subprocess.Popen([str(x) for x in args],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,creationflags=HIDE,cwd=cwd or self.dir,env=dict(os.environ,TMP=str(self.dir),TEMP=str(self.dir)))
  start=time.monotonic()
  try:
   while True:
    try:_,err=proc.communicate(timeout=.4);break
    except subprocess.TimeoutExpired:
     if time.monotonic()-start>timeout:raise ValueError('本机组件超时，请先缩短任务或检查文件。')
     self.check()
  except BaseException:
   if proc.poll() is None:proc.kill();proc.wait()
   raise
  if proc.returncode:raise ValueError('本机组件处理失败 '+err.decode('utf8','replace')[-340:])
def exportbook(path,sets):
 import openpyxl as xl
 from openpyxl.styles import Font,PatternFill
 from openpyxl.utils import get_column_letter
 w=xl.Workbook();w.remove(w.active)
 for title,rows in sets:
  s=w.create_sheet(re.sub(r'[:/\\?*\[\]]','_',title)[:30] or '数据');widths={}
  for i,row in enumerate(rows,1):
   for k,val in enumerate(row,1):
    if isinstance(val,str):val=re.sub('[\x00-\x08\x0b\x0c\x0e-\x1f]','',val)
    cell=s.cell(i,k,val)
    if isinstance(val,str):cell.data_type='s'
    if i==1:cell.fill=PatternFill('solid',fgColor='2756A6');cell.font=Font(name='微软雅黑',bold=True,color='FFFFFF')
    widths[k]=max(widths.get(k,10),min(64,len(str(val or ''))*1.65+3))
  for k,v in widths.items():s.column_dimensions[get_column_letter(k)].width=v
  s.freeze_panes='A2';s.auto_filter.ref=s.dimensions
 if not w.worksheets:raise ValueError('没有可导出的数据。')
 w.save(path);w.close()
