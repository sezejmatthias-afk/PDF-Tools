"""Local PDF compositing. Coordinates refer to the displayed, rotated crop box."""
from core import *
import math

KINDS='text rect highlight pen signature image redact crop field check fill'.split()
def token(path):
 st=path.stat()
 return str(st.st_mtime_ns)+'-'+str(st.st_size)
def readpayload(o):
 try:
  a=json.loads(o.get('payload') or '{}')
  if isinstance(a,dict):return a
 except ValueError:pass
 raise ValueError('编辑内容格式有误。')
def metadata(path,pwd):
 f=safe_local(path)
 with openpdf(f,dict(password=pwd)) as d:
  return dict(pages=len(d),version=token(f),toc=[[l,t,n,i] for i,(l,t,n) in enumerate(d.get_toc())],encrypted=bool(d.needs_pass))
def pageview(d):
 f=safe_local(d['path']);pno=int(d['page']);pwd=d.get('password','')
 if token(f)!=d.get('version'):raise ValueError('原文件已变化，请返回并重新载入。')
 with openpdf(f,dict(password=pwd)) as doc:
  p=doc[pno];page=p.rect;widgets=[]
  if 'data' in d:
   compose(doc,d['data'],only=pno);p=doc[pno];page=p.rect
  else:
   for w in p.widgets():
    if w.field_type not in (fitz.PDF_WIDGET_TYPE_TEXT,fitz.PDF_WIDGET_TYPE_CHECKBOX) or w.field_flags&1:continue
    r=(w.rect*p.rotation_matrix)&page
    if r.is_empty:continue
    check=w.field_type==fitz.PDF_WIDGET_TYPE_CHECKBOX
    widgets.append(dict(p=pno,k='fill',ref=w.xref,check=check,title=w.field_name,value=w.field_value not in ('Off','',None,False) if check else w.field_value or '',x=r.x0/page.width,y=r.y0/page.height,w=r.width/page.width,h=r.height/page.height))
  z=min(5,1850/max(page.width,page.height))
  pix=p.get_pixmap(matrix=fitz.Matrix(z,z),alpha=False,colorspace=fitz.csRGB)
  return dict(width=page.width,height=page.height,widgets=widgets,url='data:image/png;base64,'+base64.b64encode(pix.tobytes('png')).decode('ascii'))
def artwork(path):
 im=image(safe_local(path))
 im.thumbnail((2200,2200),Image.Resampling.LANCZOS)
 return dict(ratio=im.width/im.height,url='data:image/png;base64,'+base64.b64encode(enc(im.convert('RGBA'))).decode('ascii'))
def number(v,low=0,high=1):
 n=float(v)
 if not math.isfinite(n) or n<low-.00001 or n>high+.00001:raise ValueError('坐标或字号超出有效范围，请调整后重试。')
 return max(low,min(high,n))
def region(a,page):
 x=number(a['x']);y=number(a['y']);r=number(x+number(a['w']));b=number(y+number(a['h']))
 rect=fitz.Rect(x*page.width,y*page.height,r*page.width,b*page.height)
 if rect.width<.2 or rect.height<.2:raise ValueError('标注范围太小，请拖大一些。')
 return rect
def textwrite(p,r,s,size,color):
 if not s.strip():raise ValueError('请填写文字，或删除空的文字框。')
 if len(s)>4000:raise ValueError('一个文字框最多放入 4000 个字符。')
 font=fitz.Font(fontfile=str(FONT));lines=s.replace('\r','').split('\n')
 width=max(font.text_length(i,fontsize=1) for i in lines)
 size=min(size,r.width/max(width,.1),r.height/(len(lines)*1.35))
 if size<2:raise ValueError('文字过密，请加大文字框或手动换行。')
 p.insert_text((r.x0,r.y0+size*1.04),'\n'.join(lines),fontfile=str(FONT),fontname='LocalYaHei',fontsize=size,lineheight=1.35,color=color)
def compose(doc,data,progress=lambda s:None,only=None):
 items=data.get('items',[]);toc=data.get('toc');group={}
 if not items and toc is None:raise ValueError('请先添加编辑内容。')
 if len(items)>3000:raise ValueError('单次最多提交 3000 个对象，请分批处理。')
 for a in items:
  if a.get('k') not in KINDS or type(a.get('p'))!=int or not 0<=a['p']<len(doc):raise ValueError('标记类型或页码无效。')
  group.setdefault(a['p'],[]).append(a)
 if toc is not None and only is None:
  prev=0;old=doc.get_toc(False);outline=[]
  for i,row in enumerate(toc):
   l,title,n=row[:3];title=title.strip()
   orig=row[3] if len(row)>3 else -1
   if not title or not 1<=l<=prev+1:raise ValueError(f'第 {i+1} 条书签缺少标题或层级跳跃。')
   if 0<=orig<len(old) and old[orig][2]==n:entry=[l,title,n,old[orig][3]]
   elif not 1<=n<=len(doc):raise ValueError(f'请修正第 {i+1} 条书签的页码。')
   else:entry=[l,title,n]
   outline.append(entry);prev=l
  doc.set_toc(outline,collapse=0)
 names=set()
 if any(i['k'] in ('field','check') for i in items):
  names={w.field_name for p in doc for w in p.widgets()}
 for n,rows in group.items():
  if only is not None and n!=only:continue
  progress(f'处理第 {n+1} 页，共 {len(doc)} 页')
  p=doc[n]
  if p.rotation:p.remove_rotation();p=doc[n]
  page=p.rect
  areas=[(a,region(a,page)) for a in rows]
  red=[r for a,r in areas if a['k']=='redact']
  crop=[r for a,r in areas if a['k']=='crop']
  if red:
   if list(p.annots(types=[fitz.PDF_ANNOT_REDACT])):raise ValueError('该页已有未应用的脱敏标记，请先处理原标记。')
   for old in list(p.widgets()):
    if any(r.intersects(old.rect) for r in red):p.delete_widget(old)
   for old in list(p.annots()):
    if any(r.intersects(old.rect) for r in red):p.delete_annot(old)
   for r in red:p.add_redact_annot(r,fill=(0,0,0),cross_out=False)
   p.apply_redactions(images=2,graphics=2,text=0);p=doc.reload_page(p)
  for a,r in areas:
   k=a['k'];s=a.get('value','');col=a.get('color','#245ac6')
   if not re.fullmatch('#[A-Fa-f0-9]{6}',col):raise ValueError('请选择有效的颜色。')
   color=tuple(q/255 for q in bytes.fromhex(col[1:]));weight=number(a.get('weight',2),.2,40)
   if k=='text':textwrite(p,r,s,number(a.get('size',16),3,180),color)
   if k=='rect':p.draw_rect(r,color=color,width=weight)
   if k=='highlight':p.draw_rect(r,color=None,fill=color,fill_opacity=.37,width=0)
   if k=='pen':
    points=[(r.x0+number(x)*r.width,r.y0+number(y)*r.height) for x,y in a['points']]
    if len(points)<2:raise ValueError('请画出完整笔画。')
    p.draw_polyline(points,color=color,width=weight,lineCap=1,lineJoin=1)
   if k in ('signature','image'):
    if not s.startswith('data:image/png;base64,'):raise ValueError('图像格式不正确。')
    b=base64.b64decode(s.split(',',1)[1],validate=True)
    with Image.open(io.BytesIO(b)) as im:
     if im.format!='PNG' or im.width*im.height>9000000:raise ValueError('请使用 900 万像素以内的 PNG 图片。')
     im.verify()
    p.insert_image(r,stream=b,keep_proportion=True)
   if k=='fill':
    w=p.load_widget(int(a['ref']))
    if not w or w.field_flags&1:raise ValueError('该表单项已移除或只读，请取消对该字段的填写。')
    if w.field_type==fitz.PDF_WIDGET_TYPE_TEXT:w.field_value=str(s)
    elif w.field_type==fitz.PDF_WIDGET_TYPE_CHECKBOX:w.field_value=(w.on_state() or 'Yes') if s else 'Off'
    else:raise ValueError('仅支持填写文本框和复选框。')
    w.update()
   if k in ('field','check'):
    name=a.get('title','').strip()
    if not name or name in names:raise ValueError('新字段名称不能为空或重复，请给每项单独命名。')
    names.add(name);w=fitz.Widget();w.field_name=name;w.rect=r;w.border_width=1;w.border_color=(.28,.48,.77);w.fill_color=(.96,.98,1)
    w.field_type=fitz.PDF_WIDGET_TYPE_CHECKBOX if k=='check' else fitz.PDF_WIDGET_TYPE_TEXT
    w.field_value=('Yes' if s else 'Off') if k=='check' else str(s)
    w.text_fontsize=min(12,r.height*.65);w.text_color=(.08,.14,.28)
    p.add_widget(w)
  if crop:
   r=crop[-1]
   if min(r.width,r.height)<8:raise ValueError('请框选较大的保留区域。')
   p.set_cropbox(r+ (p.cropbox.x0,p.cropbox.y0,p.cropbox.x0,p.cropbox.y0))
def edit(c):
 data=readpayload(c.o)
 if data.get('version') and token(c.f)!=data['version']:raise ValueError('原文件已变化，请重新打开后编辑。')
 with openpdf(c.f,c.o) as doc:
  compose(doc,data,c.check)
  kinds={a['k'] for a in data.get('items',[])}
  if 'text' in kinds:doc.subset_fonts()
  savepdf(doc,c.dst,encryption=fitz.PDF_ENCRYPT_KEEP)
  c.u['engine']='本地编辑器';c.u['encrypted']=bool(doc.needs_pass)
  if 'redact' in kinds:c.note('已应用区域脱敏。请检查搜索结果、附件、批注、书签和文档属性。')
  if 'crop' in kinds:c.note('裁剪仅改变可见边界，隐藏内容仍可恢复。')
  if 'signature' in kinds:c.note('已加入图形签名，不包含数字证书。')
  c.note('编辑内容未写入任务记录。请在退出编辑区前完成位置微调。')
