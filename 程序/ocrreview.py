"""Page-indexed OCR proofing. Batch review data is local and bound to the Windows account."""
from core import *
import zlib
def packed_page(no,rows,w,h,angle=0.0):
 def coord(x,maxval):return round(max(0,min(1,float(x)/maxval)),6)
 return {'no':no,'angle':angle,'rows':[{'box':[coord(x,w),coord(y,h),coord(r,w),coord(b,h)],'s':str(t),'score':round(min(1.,max(0.,float(sc))),4)} for x,y,r,b,t,sc in rows]}
def review_path(key,i):
 if not re.fullmatch('[0-9a-f]{16}',key):raise ValueError('任务编号无效。')
 return DATA/'ocr-reviews'/(key+'_'+str(int(i))+'.bin')
def write_review(c):
 if not getattr(c,'review_pages',None):return
 try:
  import win32crypt
  dst=review_path(c.j['key'],c.u['indices'][0]);dst.parent.mkdir(exist_ok=True,parents=True)
  blob=zlib.compress(json.dumps(c.review_pages,ensure_ascii=False,separators=(',',':')).encode('utf8'))
  dst.write_bytes(win32crypt.CryptProtectData(blob,'PDF工具 · OCR',None,None,None,1))
  c.u['indexed']=True
 except Exception:c.note('校对索引未能保存，仍可在结果上核对全文。')
def clear_review(key):
 if not re.fullmatch('[0-9a-f]{16}',key or ''):return
 for p in (DATA/'ocr-reviews').glob(key+'_*.bin'):p.unlink(missing_ok=True)
def unit_for(key,i):
 from engine import current
 j=current(key);i=int(i)
 if j['id']!='ocr' or not 0<=i<len(j['units']):raise ValueError('请从文字识别任务打开校对。')
 u=j['units'][i]
 if u['state']!='done':raise ValueError('此项还没有可校对的结果。')
 p=safe_local(u['output'])
 if not p.is_relative_to(safe_local(j['dir'])) or not p.exists():raise ValueError('未找到识别结果，请确认文件没有移走。')
 return j,u,p
def get_pages(key,i):
 j,u,p=unit_for(key,i)
 try:
  import win32crypt
  cache=review_path(key,u['indices'][0])
  pages=json.loads(zlib.decompress(win32crypt.CryptUnprotectData(cache.read_bytes(),None,None,None,1)[1]))
  return dict(pages=pages,indexed=True)
 except Exception:pass
 # Older results can still be read without a new OCR pass.
 if p.is_dir():p=p/'可搜索原版.pdf'
 result=[]
 if suffix(p)=='pdf':
  with openpdf(p) as d:
   nos=[int(x)+1 for x in range(len(d))]
   try:
    with openpdf(safe_local(j['paths'][u['indices'][0]])) as source:
     order=ranges(j['opt'].get('pages',''),len(source))
     if len(order)==len(d):nos=[n+1 for n in order]
   except Exception:pass
   for idx,page in enumerate(d):
    result.append(dict(no=nos[idx],rows=[dict(s=t,score=None) for t in page.get_text(sort=True).strip().splitlines()]))
  return dict(pages=result,indexed=False,legacy=True)
 from service import proof
 s=proof(key,i)
 return dict(pages=[dict(no=1,rows=[dict(s=s,score=None)])],indexed=False,legacy=True,whole=True)
def source_path(j,u):
 i=u['indices'][0];p=safe_local(j['paths'][i])
 if not p.is_file():raise ValueError('原件已移走，右侧文字仍可校对。')
 st=p.stat()
 if [st.st_size,st.st_mtime_ns]!=j['inputs'][i]:raise ValueError('原文件已变化，请重新识别。')
 return p
def source_frame(path,no,password='',angle=0,full=False):
 if suffix(path)=='pdf':
  with openpdf(path,dict(password=password)) as d:
   page=d[int(no)-1]
   if page.rotation:page.remove_rotation()
   size=(page.rect.width,page.rect.height)
   im=render(page,176 if full or angle else min(176,1650*72/max(size)))
 else:
  with Image.open(path) as pic:
   pic.seek(int(no)-1);im=rgb(ImageOps.exif_transpose(pic))
  size=(im.width*.5,im.height*.5)
  if angle:im=im.resize(tuple(max(1,round(v*176/72)) for v in size),Image.Resampling.LANCZOS)
 if angle:im=im.rotate(float(angle),resample=Image.Resampling.BICUBIC,expand=True,fillcolor='white')
 return im,size
def frame_url(im):
 im.thumbnail((1800,1800),Image.Resampling.LANCZOS)
 return 'data:image/png;base64,'+base64.b64encode(enc(im)).decode('ascii')
def get_frame(d):
 j,u,p=unit_for(d['key'],d['i']);path=source_path(j,u)
 im,_=source_frame(path,d['no'],d.get('password',''),d.get('angle',0))
 return frame_url(im)
def transcript(pages):
 return '\n\n'.join('\n'.join(str(t['s']) for t in page['rows']) for page in pages)
def twin_pdf(dst,pages,frame):
 from recognition import addhidden
 with fitz.open() as doc:
  for page in pages:
   im,(w,h)=frame(page)
   p=doc.new_page(width=w,height=h);p.insert_image(p.rect,stream=enc(rgb(im),'JPEG',quality=95),keep_proportion=False)
   rows=[]
   for row in page['rows']:
    if not row['s'].strip():continue
    if not row.get('box'):raise ValueError('旧版记录缺少坐标，请用新版 OCR 重新识别后再导出校对 PDF。')
    a,b,x,y=row['box']
    rows.append((a*w,b*h,x*w,y*h,row['s'],1))
   addhidden(p,rows)
  doc.subset_fonts();savepdf(doc,dst)
 with openpdf(dst) as check:
  if len(check)!=len(pages):raise ValueError('校对稿页数异常。')
def draft_pages(source,changes):
 pages=source['pages']
 for pg,items in changes.items():
  page=pages[int(pg)]
  for ix,value in items.items():
   if not isinstance(value,str):raise ValueError('文字内容不符合要求。')
   page['rows'][int(ix)]['s']=value
 return pages
def export_data(d,shots=None):
 """Only named OCR sources from the current session or completed jobs, never overwrite."""
 shots=shots or {};kind=d['kind']
 if kind not in ('txt','md','pdf','png','copy'):raise ValueError('请选择有效的导出格式。')
 batch=d['entries'];alltext=[];paths=[]
 if not batch:raise ValueError('没有可保存的内容。')
 if len(batch)>1 and kind in ('png','pdf'):raise ValueError('图片和可搜索 PDF 请逐份保存。')
 directory=None
 for spec in batch:
  if spec.get('shot'):
   sample=shots[spec['shot']]
   name=sample['name'];base=PROFILE/'PDF工具结果';source={'pages':[{**p,'rows':[dict(t) for t in p['rows']]} for p in sample.get('pages',[])]}
   def frame(page):
    im=Image.open(io.BytesIO(sample['png']));im.load()
    return im,(max(10,im.width*.5),max(10,im.height*.5))
  else:
   j,u,p=unit_for(spec['key'],spec['i']);name=Path(u['source']).stem;base=safe_local(j['dir'])
   if kind=='png':raise ValueError('此项是文件，请直接使用原图。')
   source=get_pages(spec['key'],spec['i'])
   def frame(page):
    return source_frame(source_path(j,u),page['no'],spec.get('password',''),page.get('angle',0),True)
  pages=draft_pages(source,spec.get('changes',{}))
  name=fname(name,85)
  if kind!='png' and not pages:raise ValueError('尚未完成识别。')
  if kind=='copy':
   alltext.append((name+'\n' if len(batch)>1 else '')+transcript(pages));continue
  if not directory:
   directory=safe_local(d['out']) if d.get('out') else base
   if len(batch)>1:directory=unique(directory/('校对稿_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')))
   directory.mkdir(exist_ok=True,parents=True)
  dst=unique(directory/(name+('' if kind=='png' else '_校对稿')+'.'+kind))
  if kind=='pdf':
   with tempfile.TemporaryDirectory(dir=directory) as temp:
    stage=Path(temp)/dst.name;twin_pdf(stage,pages,frame);stage.rename(dst)
  elif kind=='png':
   with dst.open('xb') as f:f.write(sample['png'])
  else:
   content=transcript(pages) if kind=='txt' else '\n\n'.join('## 第 '+str(p['no'])+' 页\n\n'+transcript([p]) for p in pages)
   with dst.open('x',encoding='utf-8-sig') as f:f.write(content)
  paths.append(str(dst))
 if kind=='copy':return dict(text='\n\n'.join(alltext))
 return dict(count=len(paths),path=str(directory if len(paths)>1 else paths[0]),folder=str(directory))

if __name__=='__main__':
 # Rebuilding a multi-page text layer can take time. Run it outside the UI process.
 try:answer=export_data(json.loads(sys.stdin.buffer.read().decode('utf8')))
 except Exception as ex:answer={'error':str(ex)[:280] or '校对稿生成失败。'}
 sys.stdout.buffer.write(json.dumps(answer,ensure_ascii=True).encode('ascii'))
