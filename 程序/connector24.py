"""PDF24 Creator bridge. Job output remains inside a private staging directory."""
from core import *
import csv
VERSION='4.1'
def installation():
 if not P24:return dict(ready=False,verbs={},printer=False)
 p=P24.parent;csvfile=p/'lib/toolbox/verbToPage.csv'
 verbs={line.split(';',1)[0] for line in csvfile.read_text('utf-8-sig').splitlines() if ';' in line} if csvfile.exists() else set()
 try:
  import win32api
  v=win32api.GetFileVersionInfo(str(P24),'\\');h,l=v['FileVersionMS'],v['FileVersionLS'];version=f'{h>>16}.{h&65535}.{l>>16}'
 except Exception:version='已安装'
 try:
  import winreg
  with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'SYSTEM\CurrentControlSet\Control\Print\Printers\PDF24'):printer=True
 except OSError:printer=False
 return dict(ready=(p/'pdf24-Toolbox.exe').is_file(),version=version,printer=printer,validator=(p/'lib/pdfa-validator.jar').is_file(),ocr=(p/'tesseract/tesseract.exe').exists() and all((BIN/'tessdata'/(x+'.traineddata')).is_file() for x in ('chi_sim','chi_tra','eng')),verbs={k:{a:t for a,t in vs.items() if a in verbs} for k,vs in ROUTES.items()})
def native_argv(id,verb,files):
 if not P24:raise ValueError('需要完整安装 PDF24 Creator。')
 p=P24.parent
 programs={'home':'Launcher','settings':'Settings','creator':'Creator','reader':'Reader','box':'Toolbox'}
 if id=='native' and verb in programs and not files:
  return [str(p/('pdf24-'+programs[verb]+'.exe'))]
 if verb not in installation()['verbs'].get(id,{}):raise ValueError('当前 PDF24 版本没有这个页面。')
 if not isinstance(files,list):raise ValueError('文件列表无效。')
 srcs=[safe_local(f) for f in files]
 if len(srcs)!=len(picked(srcs,S[id])) or not all(f.is_file() and not str(f.resolve()).startswith('\\\\') for f in srcs):raise ValueError('文件已移动或格式不适用。')
 if verb=='convertPdfTo' and any(suffix(f)!='pdf' for f in srcs):raise ValueError('此窗口只接收 PDF，请先转换或改用内置工具。')
 if verb in ['createInvoice','createInvoiceVisually','createElectronicInvoice'] and srcs:raise ValueError('新建发票时无需先选文件。')
 args=[str(p/'pdf24-Toolbox.exe'),'-verb',verb,*map(str,srcs)]
 if len(subprocess.list2cmdline(args))>30000:raise ValueError('文件太多，请分批打开。')
 return args
def handoff(id,verb,files):
 args=native_argv(id,verb,files)
 if not Path(args[0]).is_file():raise ValueError('未找到已安装的 PDF24 组件。')
 proc=subprocess.Popen(args,cwd=P24.parent,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 return dict(pid=proc.pid,files=len(files))
def plainpdf(c,src=None,subset=False):
 src=src or c.f
 with openpdf(src,c.o) as d:
  ids=ranges(c.o.get('pages'),len(d)) if subset else list(range(len(d)))
  if not d.needs_pass and ids==list(range(len(d))):return src
  if ids!=list(range(len(d))):d.select(ids)
  path=c.dir/('input_'+uuid.uuid4().hex[:8]+'.pdf')
  savepdf(d,path,encryption=fitz.PDF_ENCRYPT_NONE)
  return path
def toolbox(c,action,f,**settings):
 if not P24:raise ValueError('未检测到 PDF24 Creator。')
 code=uuid.uuid4().hex[:8]
 a=c.dir/(code+'.json');b=c.dir/(code+'-result.json')
 writejson(a,dict(action=action,fileInfos=[dict(file=str(f),name=f.name)],**settings))
 try:c.cmd([P24.parent/'pdf24-Toolbox.exe','-processJob',a,b])
 except ValueError as ex:
  r=readjson(b,{})
  raise ValueError('PDF24 处理失败。'+str(r.get('errorMsg') or ex)[:225]) from ex
 r=readjson(b,{})
 if r.get('state')!='done' or r.get('fileErrors'):raise ValueError('PDF24 处理失败。'+str(r.get('errorMsg') or r.get('fileErrors') or '未返回结果')[:205])
 if action=='validatePdfa':return r.get('result',{})
 for note in r.get('fileNotes',[]):c.note(str(note)[:200])
 results=[]
 for x in r.get('outputFiles',[]):
  path=Path(x['file']).resolve()
  if not path.is_file() or not path.is_relative_to(c.dir.resolve()):raise ValueError('PDF24 返回了临时目录以外的结果，未采纳。')
  results.append((path,x['name']))
 if not results:raise ValueError('PDF24 未生成可用文件。')
 if S[c.id]['out']=='dir' and c.id in ('pdfimg','export24') and (c.id=='pdfimg' or c.o.get('kind')=='逐页 SVG'):
  c.dst.mkdir()
  for i,(file,name) in enumerate(results):
   ext=suffix(file)
   if ext not in ('png','jpg','jpeg','svg'):raise ValueError('返回的页面格式不正确。')
   if ext!='svg':
    with Image.open(file) as im:im.verify()
   shutil.copyfile(file,c.dst/f'第{i+1:04}页.{ext}')
 else:
  if len(results)!=1:raise ValueError('转换结果数量与预期不一致。')
  shutil.copyfile(results[0][0],c.dst)
 c.u['engine']='PDF24 Creator'
def audit(c,src,profile,standalone=False):
 c.check('veraPDF 正在检查归档规范')
 if not standalone:
  try:r=toolbox(c,'validatePdfa',src,profile=profile)
  except Exception as ex:c.note('校验未完成，保留归档候选。'+str(ex)[:125]);return
 else:r=toolbox(c,'validatePdfa',src,profile=profile)
 if not r.get('checks') or r.get('error'):
  if standalone:raise ValueError('校验器无法读取文件。'+str(r.get('error','')))
  c.note('未返回有效校验结论，保留归档候选。');return
 check=r['checks'][0];ok=check.get('compliant') is True;name='PDF/A-'+profile
 c.u['validation']={'validator':r.get('validator','veraPDF'),'profile':profile,'passed':ok,'failedRules':check.get('failedRules',0),'failedChecks':check.get('failedChecks',0)}
 c.notes[:]=[s for s in c.notes if '尚未通过独立' not in s]
 reason=f"未通过 {name} 校验，有 {check.get('failedRules',0)} 条规则不符合，{check.get('failedChecks',0)} 处待处理。"
 msg=f'通过 {name} 校验。' if ok else reason
 c.note(r.get('validator','veraPDF')+' · '+msg)
 if not standalone:
  if not ok:c.note('请仅作为候选。可选择“只校验原件并输出报告”查看详细原因。')
  return
 c.u['engine']='PDF24 · veraPDF'
 esc=lambda x:html.escape(str(x))
 rows=[]
 for v in check.get('rules',[]):
  pages='、'.join(str(x) for x in v.get('pages',[])[:80])
  rows.append(f"<tr><td>{esc(v.get('clause',''))}</td><td>{esc(v.get('description',''))}<p>{esc(v.get('error',''))}</p></td><td>{esc(v.get('count',0))}</td><td>{esc(pages or '文档级')}</td></tr>")
 table='<table><tr><th>规则</th><th>检查项与原因</th><th>次数</th><th>页码</th></tr>'+''.join(rows)+'</table>' if rows else ''
 c.dst.write_text("""<!doctype html><html lang=zh-CN><meta charset=utf-8><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline'"><title>PDF/A 校验报告</title><style>body{font:16px/1.7 'Microsoft YaHei',sans-serif;max-width:1060px;margin:5% auto;color:#1d2c46;padding:20px}h1{color:#244ec5}table{border-collapse:collapse;width:100%}td,th{padding:12px;border-bottom:1px solid #dae1ed;text-align:left}th{background:#eef4fe;white-space:nowrap}p{color:#526078}h2{padding:15px;border-radius:10px;background:#f3f6fa}td{overflow-wrap:anywhere}</style>"""+f"<h1>PDF/A 校验报告</h1><p>{esc(c.f.name)} · {esc(r.get('validator','veraPDF'))} · {esc(stamp())}</p><h2 style='color:{'#14755a' if ok else '#b75512'}'>{esc(msg)}</h2><p>已按 {name} 检查。校验只针对该格式标准，仍需检查文字与版式。{'保留原件，按下方规则修订后再校验。' if not ok else ''}</p>{table}</html>",encoding='utf8')
def tesseract(im,c):
 import re
 if not P24:raise ValueError('需要 PDF24 的 Tesseract 组件。')
 lang={'简体中文和英文':'chi_sim+eng','繁体中文和英文':'chi_tra+eng','英文':'eng'}[c.o['languages']]
 folder=BIN/'tessdata'
 if not all((folder/(x+'.traineddata')).is_file() for x in lang.split('+')):raise ValueError('缺少 PDF24 离线语言文件。')
 pic=c.dir/'page.png';im.save(pic);target=c.dir/'page'
 report=target.with_suffix('.tsv');report.unlink(missing_ok=True)
 c.cmd([P24.parent/'tesseract/tesseract.exe',pic,target,'--tessdata-dir',folder,'-l',lang,'--psm','6','-c','tessedit_create_tsv=1'])
 groups={}
 with report.open(encoding='utf-8-sig') as fp:
  for row in csv.DictReader(fp,delimiter='\t',quoting=csv.QUOTE_NONE):
   if row['level']!='5' or not row['text'].strip():continue
   x,y,w,h=[int(row[k]) for k in ['left','top','width','height']]
   key=tuple(row[k] for k in ['block_num','par_num','line_num'])
   if c.id=='table':key+=(row['word_num'],)
   groups.setdefault(key,[]).append((x,y,x+w,y+h,row['text'],float(row['conf'])/100))
 data=[]
 for line in groups.values():
  x=min(b[0] for b in line);y=min(b[1] for b in line);r=max(b[2] for b in line);z=max(b[3] for b in line)
  s=' '.join(b[4] for b in line)
  s=re.sub(r'(?<=[\u3400-\u9fff]) | (?=[\u3400-\u9fff])','',s)
  data.append(([[x,y],[r,y],[r,z],[x,z]],s,min(b[5] for b in line)))
 c.u['engine']='PDF24 · Tesseract'
 return data
def do24(c):
 id=c.id;o=c.o;mode=o.get('mode','');level=o.get('level','')
 if id=='pdfimg' and o['format'] not in ('JPEG','PNG'):return False
 if id=='standard' and mode.startswith('只校验'):
  if o.get('password'):
   with openpdf(c.f,o) as d:
    if d.needs_pass:raise ValueError('加密 PDF 不能直接校验为 PDF/A，请生成归档副本后校验。')
  audit(c,c.f,o['version'][-2:],True);return True
 if id=='textpdf':
  data=readtxt(c.f)
  if suffix(c.f)=='md' and re.search(r'!\[|<\s*(?:img|script|iframe|object|link|style|video|audio|embed|source)\b|url\s*\(',data,re.I):raise ValueError('Markdown 中含资源引用，请改用纯文字副本。')
  tmp=c.dir/('input.'+('md' if suffix(c.f)=='md' else 'txt'));tmp.write_text(data,encoding='utf8')
  c.cmd([P24,'-convertToPDF','-profile','default/good','-silent','-outputFile',c.dst,tmp]);c.u['engine']='PDF24 Creator';return True
 if id=='papersize':
  toolbox(c,'changePdfPageSize',plainpdf(c),pageSize=o['custom'] if o['paper']=='自定义' else o['paper'],pageOrientation={'自动':'auto','纵向':'portrait','横向':'landscape'}[o['orientation']]);return True
 if id=='layout' and 'PDF24' in mode:
  src=plainpdf(c)
  if mode.startswith('清除'):toolbox(c,'removeBlankPages',src,tolerance={'常规':'normal','严格':'strict','宽松':'tolerant'}[o['tolerance']])
  else:c.cmd([P24,'-autoRotatePages','-outputFile',c.dst,'-silent',src]);c.u['engine']='PDF24 Creator'
  return True
 if id=='compress' and 'PDF24' in level:
  c.cmd([P24,'-webOptimize','-outputFile',c.dst,'-silent',plainpdf(c)]);c.u['engine']='PDF24 Creator';c.note('已调整为快速网页查看，文件大小可能增加。');return True
 if not (id=='export24' or mode.startswith('PDF24') and id in ('word','table','ppt','html') or id in ('pdfimg','text') and o.get('engine')=='PDF24 Creator'):return False
 settings={}
 if id=='word':out='docx';settings['conversionMode']={'PDF24 自动还原':'auto','PDF24 流式文字':'flow','PDF24 固定版面':'fixed'}[mode]
 elif id=='ppt':out='pptx';settings['dpi']=o['dpi']
 elif id=='table':out='xlsx';settings['sheets']='page' if '页面' in mode else 'table';c.note('由 PDF24 直接导出，请核对行列和数字。')
 elif id=='html':out='html';settings['conversionMode']='textOnly' if '纯文字' in mode else 'complete'
 elif id=='text':out='txt'
 elif id=='pdfimg':out='jpg' if o['format']=='JPEG' else 'png';settings['dpi']=o['dpi']
 else:out={'Markdown':'md','EPUB':'epub','逐页 SVG':'svg','图像型 PDF':'securePdf'}[o['kind']]
 toolbox(c,'convertPdfTo',plainpdf(c,subset=True),outputFileType=out,**settings)
 if out in ('md','txt'):
  from checktext import check_text
  check_text(c)
 return True
