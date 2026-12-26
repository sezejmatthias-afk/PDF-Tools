"""Bounded previews of existing task results, isolated from the embedded page."""
from service import *
import zipfile
def gathered(base):
 if base.is_file():return [base]
 rows=[]
 for p in base.rglob('*'):
  if p.is_symlink() or p.is_junction() or not p.is_file() or not p.resolve().is_relative_to(base.resolve()):continue
  rows.append(p)
 return sorted(rows,key=lambda f:tuple((1,int(x)) if x.isdecimal() else (0,x.casefold()) for x in re.split(r'(\d+)',str(f.relative_to(base)))))
def source(d,bridge):
 if d['key']=='-local-':
  base=bridge.localtools.last
  if not base:raise ValueError('没有可查看的本次结果。')
 else:
  j=current(d['key']);i=int(d['index'])
  if not 0<=i<len(j['units']) or not j['units'][i].get('output'):raise ValueError('无可用结果。')
  base=safe_local(j['units'][i]['output'])
  if not base.resolve().is_relative_to(safe_local(j['dir']).resolve()):raise ValueError('路径超出任务目录。')
 if not base.exists():raise ValueError('结果已移动，请检查原保存位置。')
 paths=gathered(base)
 if not paths:return base,base,[]
 n=max(0,min(int(d.get('pos',0)),len(paths)-1))
 return base,paths[n],paths
def asjpeg(im,limit=1150):
 im.thumbnail((limit,limit))
 return 'data:image/jpeg;base64,'+base64.b64encode(enc(rgb(im),'JPEG',quality=87)).decode()
def tabulated(rows,cols=35,limit=200):
 def normalize(r):return [str(x)[:600] if x is not None else '' for x in list(r)[:cols]]
 from itertools import islice
 return [normalize(r) for r in islice(rows,limit)]
def readpreview(p,page,password):
 ext=suffix(p);page=max(0,int(page))
 if ext in ['pdf','epub','mobi','cbz','xps','fb2']:
  with fitz.open(p) as doc:
   if doc.needs_pass and not doc.authenticate(password):return dict(kind='password',bad=bool(password))
   n=len(doc);a=doc[min(page,n-1)]
   return dict(kind='image',url=asjpeg(render(a,145),1730),pages=n)
 if ext in imgs+['ico','avif','tga','ppm','pgm','pcx','jp2','jfif']:
  if ext=='gif' and p.stat().st_size<15000000:return dict(kind='image',url='data:image/gif;base64,'+base64.b64encode(p.read_bytes()).decode())
  with Image.open(p) as im:
   n=getattr(im,'n_frames',1);im.seek(min(page,n-1))
   return dict(kind='image',url=asjpeg(ImageOps.exif_transpose(im),1800),pages=n)
 if ext in MEDIA.split():return dict(kind='play',video=ext in 'mp4 mkv mov webm avi m4v ts flv wmv mpg mpeg'.split())
 if ext=='zip':
  with zipfile.ZipFile(p) as z:return dict(kind='table',rows=[['文件','字节数']]+[[n.filename,str(n.file_size)] for n in z.infolist()[:300]],tip='压缩包目录，最多显示 300 项')
 if ext in ('docx','xlsx','pptx'):
  with zipfile.ZipFile(p) as z:
   if sum(i.file_size for i in z.infolist())>150*1024**2:return dict(kind='other',tip='文档展开后较大，可用原应用查看。')
 if ext=='docx':
  from docx import Document
  doc=Document(p);blocks=[]
  for para in doc.paragraphs[:400]:
   if para.text.strip():blocks.append(para.text[:3000])
  for t in doc.tables[:20]:
   blocks.extend('　　'.join(x.text[:200] for x in r.cells[:20]) for r in t.rows[:35])
  image=''
  for rel in doc.part.rels.values():
   if not rel.is_external and rel.reltype.endswith('image'):
    try:image=asjpeg(Image.open(io.BytesIO(rel.target_part.blob)),900);break
    except Exception:pass
  return dict(kind='text',body='\n'.join(blocks)[:120000] or '本页无可读段落',url=image,tip='内容预览 · 摘取正文、表格文字和首幅图像，排版以原文档为准')
 if ext=='xlsx':
  import openpyxl
  wb=openpyxl.load_workbook(p,read_only=True,data_only=True,keep_links=False)
  try:
   sh=wb.worksheets[min(page,len(wb.worksheets)-1)]
   rows=tabulated(sh.iter_rows(values_only=True,max_row=min(sh.max_row or 200,200),max_col=min(sh.max_column or 35,35)))
   return dict(kind='table',title=sh.title,pages=len(wb.worksheets),unit='表',rows=rows,tip='每张表显示前 200 行、35 列，公式读取已保存的值')
  finally:wb.close()
 if ext=='pptx':
  from pptx import Presentation
  doc=Presentation(p);sl=doc.slides[min(page,len(doc.slides)-1)]
  texts=[];pic=''
  for shp in sl.shapes:
   if shp.has_text_frame:texts.append(shp.text)
   if shp.has_table:texts.extend('   '.join(cell.text for cell in row.cells) for row in shp.table.rows)
   if not pic and shp.shape_type==13:
    try:pic=asjpeg(Image.open(io.BytesIO(shp.image.blob)),1100)
    except Exception:pass
  return dict(kind='text',body='\n'.join(texts)[:50000],url=pic,pages=len(doc.slides),tip='幻灯片内容预览 · 文字与第一幅图片')
 if ext in ('html','htm','txt','md','log','xml','json','jsonl','csv','srt','vtt','tsv','py','ini','rtf','svg'):
  with p.open('rb') as fp:raw=fp.read(1400000)
  for encoding in ('utf-8-sig','gb18030') if not raw.startswith((b'\xff\xfe',b'\xfe\xff')) else ('utf16',):
   try:body=raw.decode(encoding);break
   except UnicodeError:body=raw.decode(encoding,'replace')
  if ext in ('html','htm'):
   if 'const pages=["data:image/jpeg;base64,' in body and p.stat().st_size<230000000:
    allpages=re.findall(r'data:image/jpeg;base64,[A-Za-z0-9+/=]+',p.read_text('utf8'))
    if allpages:return dict(kind='image',url=allpages[min(page,len(allpages)-1)],pages=len(allpages))
   from bs4 import BeautifulSoup
   soup=BeautifulSoup(body,'html.parser')
   for script in soup.find_all(['style','script','noscript','head','iframe']):script.decompose()
   if soup.find('table',class_='diff'):
    rows=[[c.get_text(' ',strip=True) for c in tr.find_all(['td','th'])][:8] for tr in soup.find('table',class_='diff').find_all('tr')[:250]]
    return dict(kind='table',rows=[['','原行','原文','','新行','新文']]+rows,tip='并排文本内容 · 网页脚本未执行')
   body=soup.get_text('\n',strip=True)
  if ext in ('csv','tsv'):
   import csv
   return dict(kind='table',rows=tabulated(csv.reader(io.StringIO(body),delimiter=',' if ext=='csv' else '\t')),tip='前 200 行、35 列')
  return dict(kind='text',body=body[:150000],tip='纯文字预览 · 最多显示 15 万字符')
 return dict(kind='other',tip='当前格式只能查看文件信息，可手动打开所在目录。')
def inspect_result(d,bridge):
 base,p,files=source(d,bridge)
 if not files:return dict(kind='table',name=base.name,rows=[['子目录']]+[[i.name] for i in base.iterdir() if i.is_dir()][:500],pos=0,count=1,pages=1,tip='新建的文件夹')
 pos=files.index(p);start=max(0,pos-80);n=int(d.get('page',0))
 info=dict(name=p.name,path=str(p),pos=pos,bytes=p.stat().st_size,count=len(files),ext=suffix(p),names=[[i,files[i].name if len(files)==1 else str(files[i].relative_to(base))] for i in range(start,min(len(files),start+180))])
 try:info.update(readpreview(p,n,d.get('password','')))
 except Exception as ex:info.update(kind='other',tip='无法预览此文件。'+str(ex)[:98])
 info['page']=max(0,min(n,info.get('pages',1)-1))
 return info
