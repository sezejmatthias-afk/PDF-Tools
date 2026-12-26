"""An on-demand local recognition process. Images and text travel through pipes."""
from core import *
def recognize(png,settings):
 from recognition import scan
 from ocrreview import packed_page
 with Image.open(io.BytesIO(png)) as pic:im=rgb(pic)
 if max(im.size)<800:im=im.resize((im.width*2,im.height*2),Image.Resampling.LANCZOS)
 # Tiny margins help the text detector at the edges of a tight screen selection.
 gap=12;pic=ImageOps.expand(im,border=gap,fill='white')
 opts=parse('ocr',{k:v for k,v in settings.items() if k in ('engine','languages','reading')})
 with tempfile.TemporaryDirectory(prefix='PDFTools-OCR-') as tmp:
  ctx=Context(dict(id='ocr',paths=[]),opts,dict(indices=[],name='quick.txt'),Path(tmp),lambda s:None)
  rows=[]
  for box,t,score in scan(pic,ctx):
   x,y=zip(*box)
   if str(t).strip():rows.append((min(x)-gap,min(y)-gap,max(x)-gap,max(y)-gap,str(t),float(score)))
  if opts['reading']=='左右双栏':rows.sort(key=lambda r:(r[0]>im.width/2,r[1],r[0]))
  elif opts['reading']!='保留识别顺序':rows.sort(key=lambda r:(round(r[1]/10),r[0]))
  if not rows:raise ValueError('没有识别到文字，请扩大选区或换一张清晰的图片。')
  return dict(pages=[packed_page(1,rows,*im.size)],engine=ctx.u.get('engine','本地识别'),indexed=True,notes=ctx.notes)
if __name__=='__main__':
 src=sys.stdin.buffer;dest=sys.stdout.buffer
 while True:
  line=src.readline()
  if not line:break
  try:
   req=json.loads(line);b=src.read(req['size'])
   if len(b)!=req['size']:break
   res=recognize(b,req['options'])
  except Exception as err:res=dict(error=str(err)[:220] or '识别组件暂时无法使用。')
  dest.write(('OCR_RESULT '+json.dumps(res,ensure_ascii=True)+'\n').encode('ascii'));dest.flush()
