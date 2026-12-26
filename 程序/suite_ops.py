"""Local extensions. The queue handles staging, conflict checks and cleanup."""
from core import *
def add_links(c,d,ids):
 value=c.o['target'].strip()
 dest={'kind':fitz.LINK_URI,'uri':value}
 if c.o['external']:
  other=safe_local(c.o['external'])
  with openpdf(other) as remote:
   if not 1<=int(value)<=len(remote):raise ValueError('目标页码超出链接文档范围。')
  dest={'kind':fitz.LINK_GOTOR,'file':other.as_posix(),'page':int(value)-1,'to':fitz.Point(0,0)}
  c.note('链接保存了本机文件路径。移动目标文件或换电脑后可能失效。')
 elif value.isdigit():
  if not 1<=int(value)<=len(d):raise ValueError('目标页码超出文档范围。')
  dest={'kind':fitz.LINK_GOTO,'page':int(value)-1,'to':fitz.Point(0,0)}
 count=skipped=0
 for i in ids:
  if c.o['parity']=='奇数页' and i%2 or c.o['parity']=='偶数页' and not i%2:continue
  c.check(f'匹配第 {i+1} 页');p=d[i]
  if c.o['mode'].startswith('在指定'):
   from placed import place
   place(p,c.o,dest);count+=1;continue
  taken=[x['from'] for x in p.get_links()]
  for rect in p.search_for(c.o['match'].strip()):
   if any(rect.intersects(r) for r in taken):skipped+=1;continue
   p.insert_link(dict(dest,**{'from':rect}));count+=1;taken.append(rect)
 if not count:raise ValueError('没有找到可添加链接的文字。请检查是否已有链接，扫描件请先识别。')
 c.note(f'已添加 {count} 处链接，跳过 {skipped} 处重叠。')
def mark_image(p,o):
 im=image(safe_local(o['art'])).convert('RGBA')
 im.thumbnail((3000,3000))
 im.putalpha(im.getchannel('A').point(lambda a:round(a*o['alpha']/100)))
 pos=o['pos'];W=p.rect.width;H=p.rect.height
 factor=min(W*o['ratio']/100/im.width,H/im.height);w=im.width*factor;h=im.height*factor
 x=(W-w)/2 if pos=='居中' else min(W-w,W*.035) if '左' in pos else max(W*.965-w,0)
 y=(H-h)/2 if pos=='居中' else min(H-h,H*.035) if '上' in pos else max(H*.965-h,0)
 start=set(p.get_contents())
 p.insert_image(fitz.Rect(x,y,x+w,y+h)*p.derotation_matrix,stream=enc(im),rotate=p.rotation)
 for ref in set(p.get_contents())-start:
  data=p.parent.xref_stream(ref)
  if b'Do' in data:p.parent.update_stream(ref,b'% PDFTOOLS-MARK-V1\n'+data)
def label_time(c,im):
 o=c.o;mode=o['mode'];label=o['label']
 if mode=='文字' and '{date}' not in label:return label
 with Image.open(c.f) as src:
  meta=src.getexif()
  raw=meta.get_ifd(34665).get(36867) or meta.get(36867) or meta.get(306)
 try:t=datetime.datetime.strptime(str(raw).strip(),'%Y:%m:%d %H:%M:%S')
 except Exception:
  t=datetime.datetime.fromtimestamp(c.f.stat().st_mtime)
  if mode!='文件修改时间':c.note('未读取到拍摄时间，已采用文件修改时间。')
 if mode=='文件修改时间':t=datetime.datetime.fromtimestamp(c.f.stat().st_mtime)
 return label.replace('{date}',t.strftime('%Y-%m-%d')) if mode=='文字' else t.strftime('%Y-%m-%d' if mode=='拍摄日期' else '%Y-%m-%d %H:%M:%S')
def effect(im,o):
 from PIL import ImageFilter
 if o['mirror']:im=ImageOps.mirror(im)
 k=o['effect']
 if k=='怀旧':return ImageOps.colorize(im.convert('L'),'#301c15','#fff3cd')
 if k=='反色':return ImageOps.invert(im)
 if k=='自动对比度':return ImageOps.autocontrast(im)
 f={'浮雕':ImageFilter.EMBOSS,'轮廓':ImageFilter.CONTOUR,'柔焦':ImageFilter.GaussianBlur(1.8)}.get(k)
 return im.filter(f) if f else im
def exif_edit(c):
 import piexif as px
 if suffix(c.f) not in ('jpg','jpeg'):raise ValueError('无损修改 EXIF 只适用于 JPEG 照片。')
 m=px.load(str(c.f));o=c.o
 if o['maker']:
  try:m['0th'][315]=o['maker'].encode('ascii')
  except UnicodeError:raise ValueError('EXIF 作者字段需为英文或数字。')
 if o['taken']:
  try:date=datetime.datetime.strptime(o['taken'].strip(),'%Y-%m-%d %H:%M:%S').strftime('%Y:%m:%d %H:%M:%S').encode('ascii')
  except ValueError:raise ValueError('拍摄时间应为 2026-01-08 09:30:00 这样的格式。')
  m['0th'][306]=m['Exif'][36867]=m['Exif'][36868]=date
 if o['nogps']:m['GPS']={}
 px.insert(px.dump(m),str(c.f),str(c.dst))
 with Image.open(c.f) as a,Image.open(c.dst) as b:
  if a.size!=b.size or a.tobytes()!=b.tobytes():raise ValueError('编辑前后图像像素不一致。')
 c.note('画面像素已逐一核对。仅修改 EXIF 字段。')
def code_image(c):
 import zxingcpp as z,numpy as np
 o=c.o;k=o['linear'] if '一维' in o['mode'] else o['matrix'];content=o['label'].strip()
 if len(content.encode('utf8'))>2000:raise ValueError('条码内容过长，请缩短后重试。')
 try:
  b=z.create_barcode(content,getattr(z.BarcodeFormat,k))
  raw=np.asarray(z.write_barcode_to_image(b,scale=1))
  scale=o['size']
  if raw.size*scale**2>60000000 or max(raw.shape)*scale>25000:raise ValueError('码图太大，请减小放大倍数。')
  im=Image.fromarray(np.asarray(z.write_barcode_to_image(b,scale=scale,add_hrt=k in ('EAN8','EAN13','UPCA'))))
  decoded=z.read_barcodes(im)
  if not decoded:raise ValueError('未能回读，请调整码制。')
 except Exception as ex:raise ValueError(f'{k} 无法生成，请检查长度、字符和校验位。'+str(ex)[:95])
 c.dst.mkdir();im.save(c.dst/(k+'.png'));c.note(k+' 已生成并回读。')
def dicom(c,frame):
 import pydicom as pd,numpy as np
 from pydicom.pixels import apply_modality_lut,apply_voi_lut,pixel_array
 ds=pd.dcmread(str(c.f),stop_before_pixels=True)
 if not hasattr(ds,'Rows') or ds.Rows*ds.Columns>50000000:raise ValueError('找不到有效图像或单帧尺寸过大。')
 if frame>=int(getattr(ds,'NumberOfFrames',1)):raise ValueError('所选帧超出范围。')
 try:a=pixel_array(str(c.f),index=frame)
 except Exception:raise ValueError('当前组件不能解码此 DICOM 图像。请使用未压缩图像重试。')
 if a.ndim==2:
  a=apply_voi_lut(apply_modality_lut(a,ds),ds).astype(float)
  lo,hi=float(a.min()),float(a.max());a=np.clip((a-lo)*255/max(hi-lo,1e-10),0,255)
  if ds.PhotometricInterpretation=='MONOCHROME1':a=255-a
 elif a.ndim!=3 or a.shape[2]!=3 or a.dtype!=np.uint8:raise ValueError('不支持此 DICOM 像素格式。')
 c.note('仅导出图像预览。分享前请检查画面中的个人信息。')
 return Image.fromarray(a.astype('uint8'))
def recode(c):
 o=c.o;frame=o['frame']-1
 if suffix(c.f) in ('dcm','dicom'):im=dicom(c,frame)
 else:
  with Image.open(c.f) as src:
   try:src.seek(frame)
   except EOFError:raise ValueError('指定帧超出实际范围，静态图请选第 1 帧。')
   im=ImageOps.exif_transpose(src).copy()
 fmt=o['format']
 if fmt=='ICO':
  im=ImageOps.pad(im.convert('RGBA'),(256,256),color=(0,0,0,0))
  im.save(c.dst,sizes=[(i,i) for i in (16,24,32,48,64,128,256)]);return
 if fmt in ('JPEG','BMP','PPM'):im=rgb(im)
 if fmt in ('PNG','WebP','AVIF','GIF') and im.mode not in ('RGB','RGBA','L','P','I;16'):im=im.convert('RGBA')
 im.save(c.dst,format=fmt,quality=o['quality'])
 with Image.open(c.dst) as out:out.verify()
def lossless(c):
 with Image.open(c.f) as src:
  if getattr(src,'n_frames',1)>1:raise ValueError('请先拆分多帧图像，避免丢失其他帧。')
  if src.mode not in ('L','LA','P','1','RGB','RGBA'):raise ValueError('此模式仅支持常见 8 位通道图像。')
  im=ImageOps.exif_transpose(src).convert('RGBA')
 im.info.clear()
 if im.getchannel('A').getextrema()==(255,255):im=im.convert('RGB')
 im.save(c.dst,optimize=True,lossless=True,exact=True,method=6)
 with Image.open(c.dst) as chk:
  if chk.convert('RGBA').tobytes()!=im.convert('RGBA').tobytes():raise ValueError('无损校验失败，请选 PNG。')
 c.note('像素一致。文件大小为原图的 %.1f%%。'%(100*c.dst.stat().st_size/c.f.stat().st_size))
def audio_dups(c):
 import av,collections
 groups=collections.defaultdict(list)
 for f in c.files:
  c.check('比较声音 '+f.name);h=hashlib.sha256();samples=0
  try:
   with av.open(str(f),options={'protocol_whitelist':'file,pipe'}) as stream:
    tool=av.AudioResampler(format='s16',layout='stereo',rate=44100)
    for i,frame in enumerate(stream.decode(audio=0)):
     if i%100==0:c.check()
     for a in tool.resample(frame):h.update(a.to_ndarray().tobytes());samples+=a.samples
    for a in tool.resample(None):h.update(a.to_ndarray().tobytes());samples+=a.samples
  except Halt:raise
  except Exception:raise ValueError('无法读取音轨，请仅加入音频或带有声音的视频。'+f.name)
  if samples:groups[h.hexdigest()].append([f.name,str(f),round(samples/44100,4),h.hexdigest()])
 rows=[['文件名','完整路径','秒数','音频 SHA-256']]
 for items in groups.values():
  if len(items)>1:rows.extend(items)
 exportbook(c.dst,[('重复音频',rows)])
 c.note(f'找到 {sum(len(x)>1 for x in groups.values())} 组采样一致的音频。未删除文件。')
def special(c):
 k,o=c.id,c.o
 if k=='virtual':
  from devices5 import print_pdf
  print_pdf(c)
 elif k=='export24' and o['kind']=='EPUB':
  from reflow import epub
  epub(c)
 elif k=='recode':recode(c)
 elif k=='code' and o['mode'] in ('生成一维条码','生成二维条码'):code_image(c)
 elif k=='shrink' and o['format'].startswith('无损'):lossless(c)
 elif k=='exif' and o['mode'].startswith('修改'):exif_edit(c)
 elif k=='dedup' and o['mode'].startswith('音频'):audio_dups(c)
 elif k=='word' and o['format']=='DOC':
  from pdfops import handle
  from offices import convert
  dest=c.dst;c.dst=c.dir/'converted.docx'
  handle(c)
  c.f=c.dst;c.dst=dest;c.id='legacy'
  try:convert(c,c.f)
  finally:c.id='word'
  if dest.read_bytes()[:4]!=b'\xd0\xcf\x11\xe0':raise ValueError('旧版 Word 格式校验失败。')
 elif (k=='ebook' and (suffix(c.dst)=='mobi' or suffix(c.f)=='chm')) or (k=='html' and o['mode']=='离线翻页书') or (k=='export24' and o['kind'].startswith('SWF')) or (k=='zip' and o['mode'].startswith('分别解压 ZIP、')):
  from suite_books import convert as convert_book
  convert_book(c)
 else:return False
 return True
