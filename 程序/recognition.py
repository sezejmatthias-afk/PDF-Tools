from core import *
from pdfops import imgpage,asdoc,pdfa
import numpy as np,cv2,atexit,csv
_api=None;_rapid=None
def umi(im):
 global _api
 if not _api:
  import importlib.util
  spec=importlib.util.spec_from_file_location('rapid_pipe',(UMI.parent/'rapidocr.py'))
  mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
  args=dict(models='models',ensureAscii=1,det='ch_PP-OCRv3_det_infer.onnx',cls='ch_ppocr_mobile_v2.0_cls_infer.onnx',rec='rec_ch_PP-OCRv4_infer.onnx',keys='dict_chinese.txt',doAngle=1,mostAngle=1,maxSideLen=2400,numThread=3)
  cmd=[str(UMI)]+[f'--{k}={v}' for k,v in args.items()]
  proc=subprocess.Popen(cmd,cwd=UMI.parent,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,creationflags=HIDE)
  import threading
  watchdog=threading.Timer(45,lambda:proc.kill() if proc.poll() is None else None);watchdog.start()
  try:
   while True:
    line=proc.stdout.readline()
    if not line:raise ValueError('Umi-OCR 初始化失败。')
    if b'OCR init completed.' in line:break
  finally:watchdog.cancel()
  _api=mod.Rapid_pipe.__new__(mod.Rapid_pipe);_api.ret=proc
  def close():
   if proc.poll() is None:proc.kill();proc.wait()
  atexit.register(close)
 res=_api.runBytes(enc(im))
 if res['code']==101:return []
 if res['code']!=100:raise ValueError('Umi-OCR 识别失败，请尝试内置识别。')
 return [(row['box'],row['text'],float(row['score'])) for row in res['data']]
def scan(im,c):
 global _rapid
 engine=c.o.get('engine','自动选择')
 if engine=='PDF24 · Tesseract':
  from connector24 import tesseract
  return tesseract(im,c)
 if engine!='内置 RapidOCR' and UMI.exists():
  try:
   data=umi(im);c.u['engine']='Umi-OCR · RapidOCR-json';return data
  except Exception as err:
   if engine=='Umi-OCR':raise
   c.note('Umi-OCR 组件未就绪，本次由内置 RapidOCR 识别。')
 elif engine=='Umi-OCR':raise ValueError('缺少 Umi-OCR 文件。')
 if not _rapid:
  from rapidocr_onnxruntime import RapidOCR
  from local_models import options
  models=options()
  if models is None:
   raise ValueError('未配置 OCR 模型。请在工作台右上角「本地处理」中导入 RapidOCR 1.4.4 的 .whl 文件，或配置 Umi-OCR。')
  _rapid=RapidOCR(intra_op_num_threads=3,inter_op_num_threads=1,**models)
 c.u['engine']='内置 RapidOCR'
 return _rapid(np.asarray(im)[:,:,::-1].copy())[0] or []
def straighten(im,c=None):
 x=np.asarray(im);gray=cv2.cvtColor(x,cv2.COLOR_RGB2GRAY)
 fac=min(1,1000/max(im.size));sm=cv2.resize(gray,None,fx=fac,fy=fac)
 lines=cv2.HoughLinesP(cv2.Canny(sm,60,180),1,np.pi/360,45,minLineLength=max(sm.shape)//9,maxLineGap=15)
 if lines is not None:
  angles=[np.degrees(np.arctan2(y2-y,x2-x)) for x,y,x2,y2 in lines.reshape(-1,4)]
  a=[ang for ang in angles if abs(ang)<9]
  if a and abs(np.median(a))>.22:
   angle=float(np.median(a))
   if c is not None:c.ocr_angle=angle
   return im.rotate(angle,resample=Image.Resampling.BICUBIC,expand=True,fillcolor='white')
 return im
def table_rows(items):
 if not items:return []
 def cy(t):return (t[1]+t[3])/2
 heights=[t[3]-t[1] for t in items];tol=max(2,np.median(heights)*.58)
 rows=[]
 for t in sorted(items,key=cy):
  if rows and abs(cy(t)-cy(rows[-1][0]))<tol:rows[-1].append(t)
  else:rows.append([t])
 for r in rows:r.sort(key=lambda t:t[0])
 ref=max(rows,key=lambda r:len(r));anchors=[t[0] for t in ref]
 result=[]
 for row in rows:
  line=['']*len(anchors)
  for t in row:
   ix=min(range(len(anchors)),key=lambda a:abs(anchors[a]-t[0]))
   line[ix]=(line[ix]+' '+str(t[4])).strip()
  result.append(line)
 return result
def page_data(page,c,skip=True):
 o=c.o
 c.ocr_angle=0.
 orig=page.get_text('blocks',sort=True) if skip else []
 W,H=page.rect.width,page.rect.height
 margin=o.get('omit',0)/100
 if orig and any(r[4].strip() for r in orig):
  return [(a,b,x,y,s.strip(),1.) for a,b,x,y,s,*_ in orig if s.strip() and b>=margin*H and y<=(1-margin)*H],None
 im=render(page,176)
 if o.get('deskew'):im=straighten(im,c)
 boxes=scan(im,c)
 result=[]
 for box,t,score in boxes:
  pts=np.array(box,dtype=float)
  a,b=pts.min(axis=0)/np.array(im.size)*[W,H];x,y=pts.max(axis=0)/np.array(im.size)*[W,H]
  if b<margin*H or y>(1-margin)*H or not t.strip():continue
  result.append((float(a),float(b),float(x),float(y),str(t),float(score)))
 return result,im
def addhidden(q,rows):
 font=fitz.Font(fontfile=str(FONT))
 for x,y,r,b,t,score in rows:
  t=t.replace('\n',' ');pt=max(1,min((b-y)*.92,(r-x)/max(font.text_length(t,fontsize=1),.1)))
  q.insert_text((max(0,x),min(q.rect.height-1,y+(b-y)*.83)),t,fontname='officecjk',fontfile=str(FONT),fontsize=pt,render_mode=3)
def exportword(dst,parts):
 from docx import Document
 from docx.shared import Pt
 from docx.oxml.ns import qn
 doc=Document()
 style=doc.styles['Normal'];style.font.size=Pt(12);style.font.name='Times New Roman'
 style._element.rPr.rFonts.set(qn('w:eastAsia'),'宋体')
 style.paragraph_format.space_after=Pt(0);style.paragraph_format.space_before=Pt(0)
 for i,t in enumerate(parts):
  if i:doc.add_page_break()
  doc.add_paragraph(t)
 doc.save(dst)
def process(c):
 op=c.id;dst=c.dst;o=c.o;fmt=o.get('format','')
 docs=fitz.open();parts=[];records=[];tables=[];low=[];ocount=0
 c.review_pages=[]
 with asdoc(c) as d:
  for seq,n in enumerate(ranges(o.get('pages'),len(d))):
   c.check(f'第 {n+1} / {len(d)} 页');p=d[n]
   if op=='clean':
    im=render(p,o['dpi'])
    if o['deskew']:im=straighten(im)
    k=o['color']
    if k=='灰度':im=im.convert('L')
    if k=='增强对比度':im=ImageOps.autocontrast(im,cutoff=1)
    if k=='黑白':im=Image.fromarray(cv2.adaptiveThreshold(np.asarray(im.convert('L')),255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY,41,12))
    q=docs.new_page(width=p.rect.width,height=p.rect.height);q.insert_image(q.rect,stream=enc(im));continue
   if op=='table':
    sets=[]
    if '坐标' not in o['mode'] and p.get_text().strip():
     try:sets=[tbl.extract() for tbl in p.find_tables().tables]
     except Exception:pass
    if not sets and '仅提取' not in o['mode']:
     words=p.get_text('words')
     if not words:words,_=page_data(p,c,False)
     rows=table_rows(words)
     if rows:sets=[rows];c.note('已按文字坐标估算行列，请检查合并单元格、编号与金额。')
    for j,rows in enumerate(sets):
     if rows:
      if o['source']:rows=[(['来源文件','页码'] if k==0 else [c.f.name,n+1])+list(row) for k,row in enumerate(rows)]
      tables.append((f'第{n+1}页_{j+1}',rows))
    continue
   if p.rotation:p.remove_rotation()
   rows,im=page_data(p,c,o.get('skip',True))
   if o.get('reading')=='左右双栏':rows.sort(key=lambda t:(t[0]>p.rect.width/2,t[1],t[0]))
   elif o.get('reading')!='保留识别顺序':rows.sort(key=lambda t:(round(t[1]/8),t[0]))
   words='\n'.join(t[4] for t in rows)
   if op=='ocr':
    from ocrreview import packed_page
    entry=packed_page(n+1,rows,p.rect.width,p.rect.height,c.ocr_angle)
    entry['native']=im is None
    c.review_pages.append(entry)
   parts.append(words)
   if not rows:c.note(f'第 {n+1} 页未检测到文字。')
   for a,b,x,y,s,score in rows:
    records.append(dict(page=n+1,text=s,confidence=round(score,4),box=[round(k,2) for k in (a,b,x,y)]))
    if score<.87:low.append(n+1)
   if fmt.startswith('可搜索'):
    if im is None:docs.insert_pdf(d,from_page=n,to_page=n)
    else:
     q=docs.new_page(width=p.rect.width,height=p.rect.height)
     q.insert_image(q.rect,stream=enc(im,'JPEG',quality=94),keep_proportion=False)
     addhidden(q,rows);ocount+=1
 if op=='table':
  if not tables:raise ValueError('未找到表格，请尝试按文字坐标分列。')
  exportbook(dst,tables);c.note(f'提取 {len(tables)} 张表格，请人工对照原件。');return
 if op=='clean':savepdf(docs,dst);docs.close();return
 if op=='batchfield':
  keys=[t.strip() for t in re.split('[,，]',o['fields']) if t.strip()];allrows=[['页码']+keys]
  for i,part in enumerate(parts):
   line=[i+1]
   for k in keys:
    m=re.search(re.escape(k)+r'[^\S\r\n]*[:：]?[^\S\r\n]*([^\r\n]+)',part);line.append(m[1].strip() if m and m[1].strip(' \t:：') else '待核对')
   allrows.append(line)
  exportbook(dst,[('字段',allrows)]);return
 if not any(parts):raise ValueError('未识别到文字，请检查图像清晰度和忽略区域。')
 if op=='ocr' and not c.u.get('engine'):c.u['engine']='原有文字层'
 if low:c.note('请复核识别结果，低置信度页码 '+', '.join(str(n) for n in sorted(set(low))[:30])+'。')
 c.note(f'共 {len(parts)} 页，识别或提取 {sum(len(s) for s in parts)} 个字符。')
 if fmt.startswith('可搜索'):
  if 'PDF/A' in fmt:dst.mkdir();out=dst/'可搜索原版.pdf'
  else:out=dst
  if ocount:docs.subset_fonts()
  savepdf(docs,out);docs.close()
  with openpdf(out) as check:
   if not any(p.get_text().strip() for p in check):raise ValueError('输出文字层复核失败。')
  if 'PDF/A' in fmt:
   try:
    pdfa(c,out,dst/'归档候选.pdf')
    if P24:
     from connector24 import audit
     audit(c,dst/'归档候选.pdf','2b')
   except Exception as exc:c.note('保留可搜索版，归档未成功。'+str(exc)[:150])
 elif fmt=='Word 文档':exportword(dst,parts)
 elif fmt.startswith('CSV'):
  with dst.open('w',encoding='utf-8-sig',newline='') as f:
   w=csv.writer(f);w.writerow(['页码','文字','置信度','左','上','右','下'])
   for t in records:w.writerow([t['page'],plain(t['text']),t['confidence'],*t['box']])
 elif fmt.startswith('JSONL'):dst.write_text('\n'.join(json.dumps(t,ensure_ascii=False) for t in records),encoding='utf8')
 else:dst.write_text('\n\n'.join(parts),encoding='utf-8-sig')
 if low or fmt.startswith('可搜索'):
  c.u['review']=sorted(set(low))[:80]
