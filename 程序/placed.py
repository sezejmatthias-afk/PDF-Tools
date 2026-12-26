from core import *
def place(page,o,dest):
 s=o['match'].strip();font='helv' if s.isascii() else 'china-s';size=o['pt'];label=o['pos'];W=page.rect.width;H=page.rect.height
 w=fitz.get_text_length(s,fontname=font,fontsize=size);h=size*1.45;gap=18
 if label=='自定位置':x=o['x']*72/25.4;y=o['y']*72/25.4
 else:
  x=gap if '左' in label else W-gap-w if '右' in label else (W-w)/2
  y=gap if '上' in label or '顶' in label else (H-h)/2 if label=='居中' else H-gap-h
 if x<0 or y<0 or x+w>W or y+h>H:raise ValueError('链接文字超出页面，缩小字号或调整边距。')
 color={'黑色':(0,0,0),'红色':(.79,.13,.18),'蓝色':(.07,.32,.8),'绿色':(0,.45,.3)}[o['tone']]
 r=page.derotation_matrix
 page.insert_text(fitz.Point(x,y+size)*r,s,fontname=font,fontsize=size,color=color,rotate=page.rotation)
 if o['underline']:page.draw_line(fitz.Point(x,y+size*1.2)*r,fitz.Point(x+w,y+size*1.2)*r,width=.7,color=color)
 page.insert_link(dict(dest,**{'from':fitz.Rect(x,y,x+w,y+h)*r}))
def small_images(doc):
 seen=set()
 for p in doc:
  for x in p.get_images(full=True):
   if not x[0] or x[0] in seen or max(x[2:4])>8000 or x[2]*x[3]>18000000:continue
   seen.add(x[0]);yield p.number,x
def key_for(doc,x):
 h=hashlib.sha256(doc.extract_image(x[0])['image'])
 if x[1]:h.update(doc.extract_image(x[1])['image'])
 return h.hexdigest()
def list_images(d):
 rows=[];seen=set()
 with openpdf(safe_local(d['path']),d) as doc:
  for n,x in small_images(doc):
   key=key_for(doc,x)
   if key in seen:continue
   seen.add(key)
   with Image.open(io.BytesIO(doc.extract_image(x[0])['image'])) as im:
    im.thumbnail((190,124))
    url='data:image/png;base64,'+base64.b64encode(enc(rgb(im))).decode('ascii')
   rows.append(dict(key=key,page=n+1,url=url,px=f'{x[2]} × {x[3]}'))
   if len(rows)>=90:break
 return rows
def strip_image(c,d):
 refs=[]
 for n,x in small_images(d):
  c.check('检查第 '+str(n+1)+' 页的图片')
  if key_for(d,x)==c.o['fingerprint']:
   if any(r.get_area()>.80*d[n].rect.get_area() for r in d[n].get_image_rects(x[0])):raise ValueError('图片覆盖了大部分页面，为避免清空正文已停止。')
   refs.append((n,x[0]))
 if not refs:raise ValueError('未匹配嵌入图片，请重新选择或检查图片编码。')
 for n,x in refs:d[n].delete_image(x)
 c.note('已移除匹配图片的所有引用，请检查每页内容。')
