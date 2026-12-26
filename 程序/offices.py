from core import *
import zipfile,csv,collections,uuid
# A fresh placeholder avoids Office password dialogs during unattended read-only export.
def plain_slides(file):
 if suffix(file)!='pptx' or file.stat().st_size>256*1024**2:return False
 import re
 from defusedxml.ElementTree import fromstring
 with zipfile.ZipFile(file) as package:
  members=package.infolist()
  if len(members)>25000 or sum(x.file_size for x in members)>650*1024**2:return False
  seen=set();main=False
  for ent in members:
   item=ent.filename.lower()
   if any(x in item for x in ('vba','macro','activex','embeddings/','oleobject','customui','..','%','\\',':')) or item in seen:return False
   seen.add(item)
   if item.endswith('/') or re.fullmatch(r'ppt/printersettings/printersettings[0-9]+\.bin',item):continue
   if not item.endswith(('.xml','.rels','.png','.jpg','.jpeg','.bmp','.gif','.emf','.wmf','.tiff','.tif','.webp')):return False
   if item=='[content_types].xml' or item.endswith('.rels'):
    if ent.file_size>4000000:return False
    for node in fromstring(package.read(ent)):
     mime=node.attrib.get('ContentType','').lower();target=node.attrib.get('Target','').lower()
     if node.attrib.get('PartName')=='/ppt/presentation.xml' and mime=='application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml':main=True
     if any(n in mime+node.attrib.get('Type','').lower() for n in ('macro','activex','vba','oleobject','customui')):return False
     if node.attrib.get('TargetMode','Internal').casefold()!='internal' or ':' in target or target.startswith('//'):return False
  return main and 'ppt/presentation.xml' in seen

def presentation_pdf(c,f,out):
 # WPS support for AutomationSecurity varies. Give it only a checked static presentation copy.
 if suffix(f)!='pptx':raise ValueError('仅支持普通 PPTX')
 copy=c.dir/(uuid.uuid4().hex+'.pptx')
 shutil.copyfile(f,copy)
 if not plain_slides(copy):raise ValueError('请使用 PowerPoint 转换此演示文稿。')
 f=copy
 # Work with a private, empty application instance only. Never quit an interactive session.
 import win32com.client
 app=deck=None;owned=False;security=None
 try:
  app=win32com.client.DispatchEx('KWPP.Application')
  if app.Visible or app.Windows.Count or app.Presentations.Count:raise ValueError('演示程序正在使用。')
  owned=True
  security=app.AutomationSecurity;app.AutomationSecurity=3
  deck=app.Presentations.Open(str(f),True,False,False)
  n=deck.Slides.Count
  with tempfile.TemporaryDirectory(dir=c.dir,ignore_cleanup_errors=True) as td:
   fmt=24 if c.id=='legacy' else 32
   temp=Path(td)/('copy.pptx' if fmt==24 else 'pages.pdf')
   deck.SaveAs(str(temp),fmt)
   if fmt==32:
    with fitz.open(temp) as result:
     if len(result)<1 or len(result)>n:raise ValueError('演示文稿页数不符。')
   else:
    with zipfile.ZipFile(temp) as z:
     if 'ppt/presentation.xml' not in z.namelist():raise ValueError('演示文稿格式不符。')
   deck.Close();deck=None
   temp.rename(out)
  c.note('已在后台用本机 WPS 演示转换。若版式与原稿不同，可在高级选项中另选 PowerPoint。')
  return out
 finally:
  if deck is not None:
   try:deck.Close()
   except Exception:pass
  if app is not None and owned:
   try:
    if security is not None:app.AutomationSecurity=security
   except Exception:pass
   try:
    if not app.Visible and not app.Windows.Count and not app.Presentations.Count:app.Quit()
   except Exception:pass

def convert(c,f):
 import pythoncom,win32com.client
 ext=suffix(f);kind={'odt':'doc','rtf':'doc','ods':'xls','odp':'ppt'}.get(ext,ext[:3]);old=c.id=='legacy';out=c.dst if old or c.id=='officepdf' else c.dir/(uuid.uuid4().hex+'.pdf')
 if kind not in ['doc','xls','ppt']:raise ValueError('请选择本机支持的 Office 文档。')
 pythoncom.CoInitialize()
 app=doc=None;own=True;update=None
 try:
  if kind=='ppt':
   method=c.o.get('presentation','自动（优先 WPS 演示）')
   if ext=='pptx' and method!='Microsoft PowerPoint':
    try:return presentation_pdf(c,f,out)
    except Exception as ex:
     if method=='仅用 WPS 演示':raise ValueError('无法在后台读取演示文稿。请检查 WPS 是否可用、文件能否打开，或切换 PowerPoint。') from ex
     c.note('WPS 演示无法后台处理此文件，已改用 PowerPoint。转换时可能短暂显示 Office 窗口。')
   import psutil
   own=not any((pr.info.get('name') or '').lower()=='powerpnt.exe' for pr in psutil.process_iter(['name']))
  prog={'doc':'Word','xls':'Excel','ppt':'PowerPoint'}[kind]
  app=win32com.client.DispatchEx(prog+'.Application')
  security=app.AutomationSecurity
  app.AutomationSecurity=3
  if kind=='doc':
   app.Visible=False;app.DisplayAlerts=0
   update=app.Options.UpdateLinksAtOpen
   app.Options.UpdateLinksAtOpen=False
   doc=app.Documents.Open(str(f),ConfirmConversions=False,ReadOnly=True,AddToRecentFiles=False,PasswordDocument=uuid.uuid4().hex[:15],Visible=False)
   if old:doc.SaveAs2(str(out),FileFormat=0 if suffix(out)=='doc' else 16,AddToRecentFiles=False)
   else:doc.ExportAsFixedFormat(str(out),17,OpenAfterExport=False,CreateBookmarks=1 if c.o.get('bookmarks',True) else 0)
  elif kind=='xls':
   app.Visible=False;app.EnableEvents=False;app.DisplayAlerts=False;app.AskToUpdateLinks=False
   doc=app.Workbooks.Open(str(f),UpdateLinks=0,ReadOnly=True,Password=uuid.uuid4().hex[:15],AddToMru=False)
   if old:doc.SaveAs(str(out),FileFormat=51)
   else:doc.ExportAsFixedFormat(0,str(out),0,True,False)
  else:
   doc=app.Presentations.Open(str(f),True,False,False)
   doc.SaveAs(str(out),24 if old else 32)
  if not out.is_file():raise ValueError('未生成有效文档。')
  return out
 except Exception as ex:raise ValueError('Office 无法打开或导出文件。检查是否受密码保护、处于保护视图或缺少桌面组件。'+str(ex)[:180]) from ex
 finally:
  if doc is not None:
   try:doc.Close() if kind=='ppt' else doc.Close(False)
   except Exception:pass
  if app is not None:
   if update is not None:
    try:app.Options.UpdateLinksAtOpen=update
    except Exception:pass
   try:app.AutomationSecurity=security
   except Exception:pass
   if own:
    try:
     if kind!='ppt' or app.Presentations.Count==0:app.Quit()
    except Exception:pass
  doc=app=None;pythoncom.CoUninitialize()

def frompdf(c,d,ids):
 o=c.o;dst=c.dst
 if c.id=='ppt':
  from pptx import Presentation
  from pptx.util import Inches
  pres=Presentation();w,h=d[ids[0]].rect.width,d[ids[0]].rect.height
  pres.slide_width=Inches(12);pres.slide_height=Inches(min(48,max(1,12*h/w)))
  for i,n in enumerate(ids):
   c.check('转换幻灯片 '+str(i+1));slide=pres.slides.add_slide(pres.slide_layouts[6])
   im=render(d[n],o['dpi']);scale=min(pres.slide_width/im.width,pres.slide_height/im.height)
   a,b=round(im.width*scale),round(im.height*scale)
   slide.shapes.add_picture(io.BytesIO(enc(im)),(pres.slide_width-a)//2,(pres.slide_height-b)//2,a,b)
  pres.save(dst);return
 if '图片' in o['mode']:
  import docx
  from docx.shared import Inches
  doc=docx.Document()
  for i,n in enumerate(ids):
   if i:doc.add_page_break()
   im=render(d[n],150)
   doc.add_picture(io.BytesIO(enc(im,'JPEG',quality=94)),width=Inches(min(6,8.4*im.width/im.height)))
  doc.save(dst);return
 if not any(d[n].get_text().strip() for n in ids):raise ValueError('扫描文件没有文字层，请从文字识别 OCR 中选择 Word 文档。')
 if '可编辑' in o['mode']:
  from recognition import exportword
  exportword(dst,[d[n].get_text(sort=True) for n in ids]);return
 from pdf2docx import Converter
 cv=Converter(str(c.f),password=o.get('password',''))
 try:cv.convert(str(dst),pages=ids,multi_processing=False)
 finally:cv.close()
 c.note('可编辑版可能重排，请抽查表格、页眉和分栏。')

def book(p):
 import openpyxl
 b=openpyxl.load_workbook(p,read_only=True,data_only=True,keep_links=False)
 try:return [(s.title,[list(row) for row in s.iter_rows(values_only=True)]) for s in b.worksheets]
 finally:b.close()

def docops(c):
 from docx import Document
 o=c.o;dst=c.dst
 if c.id=='docmix':
  from docxcompose.composer import Composer
  doc=Document(c.files[0]);comp=Composer(doc)
  for f in c.files[1:]:
   if o['break']:doc.add_page_break()
   comp.append(Document(f))
  comp.save(str(dst));c.note('合并时使用首文档页眉与样式，请核对分页。')
 elif c.id=='docstyle':
  from docx.shared import Pt,RGBColor
  from docx.oxml.ns import qn
  doc=Document(c.f);cnt=0
  for p in doc.paragraphs:
   if p.style.name not in ('Normal','Body Text','正文','Body Text First Indent'):continue
   p.paragraph_format.space_before=Pt(0);p.paragraph_format.space_after=Pt(0);p.paragraph_format.line_spacing=o['space']/100
   for r in p.runs:
    r.font.name='Times New Roman';r.font.size=Pt(o['fontsize']);r.font.color.rgb=RGBColor(0,0,0)
    r._element.rPr.rFonts.set(qn('w:eastAsia'),o['font'])
   cnt+=1
  if not cnt:raise ValueError('没有找到适用的正文样式。')
  doc.save(dst);c.note('已统一 '+str(cnt)+' 个正文段落。')
 elif c.id=='fill':
  m={suffix(f):f for f in c.files}
  if len(m)!=2:raise ValueError('需要一个 Word 模板和一个 Excel 表。')
  dst.mkdir();data=book(m['xlsx'])[0][1];head=data[0]
  for i,row in enumerate(data[1:],1):
   if not any(v is not None for v in row):continue
   c.check('填写第 '+str(i)+' 份')
   vals={'{{'+str(h)+'}}':str(v if v is not None else '') for h,v in zip(head,row) if h is not None}
   doc=Document(m['docx']);changed=0
   for p in list(doc.paragraphs)+[p for t in doc.tables for r in t.rows for cell in r.cells for p in cell.paragraphs]:
    s=p.text
    for key,val in vals.items():s=s.replace(key,val)
    if s!=p.text:
     if p.runs:
      p.runs[0].text=s
      for run in p.runs[1:]:run.text=''
     else:p.text=s
     changed+=1
   if not changed:raise ValueError('未匹配模板占位符，例如 {{姓名}}。')
   doc.save(dst/f'{i:03}_{fname(row[0],48)}.docx')
def sheets(c):
 o=c.o;op=c.id;dst=c.dst
 if op=='csv':
  if suffix(c.f)=='xlsx':
   encod={'UTF-8 BOM':'utf-8-sig','GB18030':'gb18030','UTF-8':'utf8'}[o['enc']]
   with dst.open('w',encoding=encod,newline='') as f:
    w=csv.writer(f)
    for r in book(c.f)[0][1]:w.writerow([plain(v) if isinstance(v,str) else v for v in r])
  else:
   lines=io.StringIO(readtxt(c.f));rows=list(csv.reader(lines,delimiter='\t' if suffix(c.f)=='tsv' else ','))
   exportbook(dst,[('数据',rows)])
  return
 if op=='cleanxls':
  result=[]
  for name,rows in book(c.f):
   seen=set();new=[]
   for row in rows:
    r=[v.strip() if isinstance(v,str) and o['strip'] else v for v in row]
    if o['blank'] and all(v in (None,'') for v in r):continue
    if o['unique'] and tuple(r) in seen:continue
    seen.add(tuple(r));new.append(r)
   result.append((name,new))
  exportbook(dst,result);return
 if op=='diffxls':
  a,b=[book(f)[0][1] for f in c.files];idx=o['key']-1
  if not a or not b or idx>=min(len(a[0]),len(b[0])):raise ValueError('主键列不存在。')
  result=[['主键','状态','所在列','原表','新表']];maps=[]
  for rows in (a,b):
   data={}
   for r in rows[1:]:
    k=str(r[idx])
    if k in data or r[idx] in (None,''):result.append([k,'重复或空键','整行',str(r),'请复核']);continue
    data[k]=r
   maps.append(data)
  m,n=maps
  for k in sorted(set(m)|set(n)):
   if k not in m or k not in n:result.append([k,'新增' if k in n else '缺少','整行',str(m.get(k,'')),str(n.get(k,''))]);continue
   left=dict(zip(a[0],m[k]));right=dict(zip(b[0],n[k]))
   for col in set(left)|set(right):
    if left.get(col)!=right.get(col):result.append([k,'变更',col,left.get(col),right.get(col)])
  exportbook(dst,[('差异清单',result)]);return
 parts=[];fields=[];items=[]
 for i,f in enumerate(c.files):
  c.check('读取 '+f.name)
  for name,rows in book(f):
   if not rows:continue
   if o['mode'].startswith('每个'):
    parts.append((f'{i+1}_{name}',rows));continue
   header=[];counts=collections.Counter()
   for col,h in enumerate(rows[0]):
    key=str(h) if h not in (None,'') else '列'+str(col+1)
    counts[key]+=1
    if counts[key]>1:key+='_'+str(counts[key])
    if key not in fields:fields.append(key)
    header.append(key)
   items.extend((dict(zip(header,row)),f.name,name) for row in rows[1:] if any(v is not None for v in row))
 if items:
  data=[fields+(['来源文件','来源表'] if o['source'] else [])]
  data.extend([[d.get(k) for k in fields]+([f,name] if o['source'] else []) for d,f,name in items])
  parts=[('汇总',data)];c.note(f'汇总 {len(items)} 行。')
 exportbook(dst,parts)
def assets(c):
 with zipfile.ZipFile(c.f) as z:
  if sum(f.file_size for f in z.infolist())>2500000000:raise ValueError('解包体积过大。')
  if c.id=='docexam':
   lines=['文档检查　'+c.f.name,'检测范围为 Office XML 和嵌入对象。原件没有改动。']
   for entry in z.namelist():
    if any(k in entry.lower() for k in ['comment','vbaproject','embedding','notesslides/notes','externallink']):lines.append('需审核　'+entry)
    if entry.endswith(('.xml','.rels')):
     raw=z.read(entry)
     for k,pat in [('作者',b'<dc:creator>'),('外部引用',b'TargetMode="External"'),('历史修订',b'<w:ins '),('删除痕迹',b'<w:del '),('隐藏内容',b'state="hidden"')]:
      if pat in raw:lines.append(k+'　'+entry)
   if len(lines)==2:lines.append('在检查范围内未发现常见标记。')
   c.dst.write_text('\n'.join(lines),encoding='utf-8-sig');return
  if c.id=='assets':
   c.dst.mkdir()
   for entry in z.namelist():
    if '/media/' in entry and not entry.endswith('/'):unique(c.dst/fname(Path(entry).name)).write_bytes(z.read(entry))
   if not list(c.dst.iterdir()):raise ValueError('没有找到内嵌素材。')
   return
  count=0
  with zipfile.ZipFile(c.dst,'w',zipfile.ZIP_DEFLATED) as out:
   for e in z.infolist():
    data=z.read(e)
    if '/media/' in e.filename and e.filename.lower().endswith(('.jpg','.jpeg')):
     im=Image.open(io.BytesIO(data));new=enc(rgb(im),'JPEG',quality=c.o['quality'],optimize=True)
     if len(new)<len(data):data=new;count+=1
    out.writestr(e,data)
  c.note(f'压缩了 {count} 张 JPEG 图片。')
def handle(c):
 if c.id in ('officepdf','legacy'):convert(c,c.f)
 elif c.id in ('docmix','docstyle','fill'):docops(c)
 elif c.id in ('sheets','diffxls','cleanxls','csv'):sheets(c)
 elif c.id=='slides':
  from pptx import Presentation
  p=Presentation(str(c.f));ids=ranges(c.o['pages'],len(p.slides))
  if len(ids)!=len(set(ids)):raise ValueError('当前仅支持选页与重排，请去掉重复页码。')
  sl=p.slides._sldIdLst;lst=list(sl)
  for i,v in enumerate(lst):
   sl.remove(v)
   if i not in ids:p.part.drop_rel(v.rId)
  for i in ids:sl.append(lst[i])
  p.save(c.dst);c.note('已重排可见幻灯片，提交前请核对动画与链接。')
 else:assets(c)
