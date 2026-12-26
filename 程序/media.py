from core import *
import math
def limit(w,h):
 if min(w,h)<1 or w*h>90000000:raise ValueError('目标超过 9000 万像素，请调小尺寸或减少图片数量。')
def shrink(c,img):
 o=c.o;fmt=o['format'];cap=o['kb']*1024
 im=rgb(img) if fmt=='JPEG' else img.convert('RGBA')
 im.info.clear()
 while True:
  lo=o['minq'];hi=96;best=None
  for _ in range(8):
   if lo>hi:break
   q=(lo+hi)//2;out=enc(im,fmt,quality=q,optimize=True)
   if len(out)<=cap:best=out;lo=q+1
   else:hi=q-1
  if best:
   c.dst.write_bytes(best);break
  if not o['scale'] or min(im.size)<90:
   c.dst.write_bytes(out);c.note('未达到目标大小。可降低最低画质或允许缩小尺寸。');break
  im=im.resize((max(1,int(im.width*.8)),max(1,int(im.height*.8))),Image.Resampling.LANCZOS);c.check()
 c.note(f'{im.width} × {im.height} 像素，{c.dst.stat().st_size/1024:.1f} KB')
def imagegroup(c):
 op=c.id;o=c.o;dst=c.dst
 if op=='code':
  dst.mkdir()
  if o['mode'].startswith('生成'):
   import qrcode
   qr=qrcode.QRCode(box_size=o['size'],border=4);qr.add_data(o['label']);qr.make(fit=True);qr.make_image().save(dst/'二维码.png')
  else:
   import zxingcpp
   data=[['来源文件','类型','内容']]
   for f in c.files:
    for r in zxingcpp.read_barcodes(rgb(image(f))):data.append([f.name,str(r.format),r.text])
   if len(data)==1:raise ValueError('没有识别到条码。请增大图片或保留码图四周留白。')
   exportbook(dst/'识别结果.xlsx',[('条码清单',data)])
  return
 if op=='tiff' and o['mode'].startswith('拆分'):
  dst.mkdir()
  for f in c.files:
   with Image.open(f) as im:
    for i in range(getattr(im,'n_frames',1)):
     im.seek(i);rgb(im).save(unique(dst/f'{fname(f.stem)}_{i+1:04}.png'))
  return
 ims=[]
 for i,f in enumerate(c.files):
  c.check('读取第 '+str(i+1)+' 张')
  im=rgb(image(f))
  if op=='poster':
   width=o['size'];height=max(1,round(im.height*width/im.width));limit(width,height)
   im=im.resize((width,height),Image.Resampling.LANCZOS)
  if op=='gif':im.thumbnail((o['width'],o['width']*2))
  if sum(k.width*k.height for k in ims)+im.width*im.height>110000000:raise ValueError('单批占用过大，请减少图片数量。')
  ims.append(im)
 if op=='tiff':ims[0].save(dst,save_all=True,append_images=ims[1:],compression='tiff_lzw')
 elif op=='gif':
  if len(ims)<2:raise ValueError('合成动图至少需要两张图片。')
  wh=(max(x.width for x in ims),max(x.height for x in ims));limit(wh[0]*len(ims),wh[1])
  frames=[ImageOps.pad(im,wh,color='white') for im in ims];frames[0].save(dst,save_all=True,append_images=frames[1:],loop=0,duration=o['duration'],disposal=2)
 else:
  gap=o['gap'];cols=min(o['cols'],len(ims));lines=[ims[k:k+cols] for k in range(0,len(ims),cols)]
  heights=[max(i.height for i in line) for line in lines];W=(o['size']+gap)*cols+gap;H=sum(heights)+gap*(len(heights)+1);limit(W,H)
  out=Image.new('RGB',(W,H),'white');y=gap
  for line,h in zip(lines,heights):
   for k,im in enumerate(line):out.paste(im,(gap+k*(o['size']+gap),y+(h-im.height)//2))
   y+=h+gap
  out.save(dst)
def picture(c):
 op=c.id;o=c.o;dst=c.dst
 if op in ('poster','gif','tiff','code'):return imagegroup(c)
 im=image(c.f)
 if op=='shrink':return shrink(c,im)
 if op=='recode':
  if o['format'] in ('JPEG','BMP'):im=rgb(im)
  im.save(dst,format=o['format'],quality=o['quality']);return
 if op=='resize':
  w,h=o['width'],o['height'];limit(w,h);m=o['mode']
  if m=='拉伸':im=im.resize((w,h),Image.Resampling.LANCZOS)
  elif m=='补白':im=ImageOps.pad(rgb(im),(w,h),color='white')
  elif m=='居中裁剪':im=ImageOps.fit(im,(w,h),method=Image.Resampling.LANCZOS)
  else:im.thumbnail((w,h),Image.Resampling.LANCZOS)
  im.save(dst,dpi=(o['dpi'],o['dpi']));return
 if op=='stamp':
  from suite_ops import label_time
  label=label_time(c,im);im=im.convert('RGBA');font=ImageFont.truetype(str(FONT),o['fontsize']);bg=Image.new('RGBA',im.size)
  layer=ImageDraw.Draw(bg);x,y,r,b=layer.textbbox((0,0),label,font=font);W=im.width-r;H=im.height-b;pos=o['pos']
  if min(W,H)<0:raise ValueError('水印超出图片边界，请调小字号。')
  x=10 if '左' in pos else W-10 if '右' in pos else W//2
  y=10 if '上' in pos or '顶' in pos else H//2 if pos=='居中' else H-10
  a=round(o['alpha']*2.55);layer.text((max(x,0),max(y,0)),label,font=font,fill=(255,255,255,a),stroke_width=1,stroke_fill=(30,30,36,a))
  im=Image.alpha_composite(im,bg)
 if op=='photo':
  im=ImageEnhance.Brightness(rgb(im)).enhance(o['light']/100)
  im=ImageEnhance.Contrast(im).enhance(o['contrast']/100)
  im=ImageEnhance.Sharpness(im).enhance(o['sharp']/100)
  if o['gray']:im=im.convert('L')
  from suite_ops import effect
  im=effect(im,o)
 if op=='passport':
  w,h=[int(k) for k in re.findall(r'\d+',o['mode'])];im=ImageOps.fit(rgb(im),(w,h),centering=(.5,.42))
  if o['print']:
   bg=Image.new('RGB',(1800,1200),'white');a,b=1800//(w+10),1200//(h+10)
   for i in range(a):
    for j in range(b):bg.paste(im,((1800-(w+8)*a)//2+i*(w+8),(1200-(h+8)*b)//2+j*(h+8)))
   im=bg
  im.save(dst,quality=96,dpi=(300,300));return
 if op=='exif':
  if o['mode'].startswith('导出'):
   from PIL.ExifTags import TAGS
   exif=im.getexif();fields=[f'{TAGS.get(k,k)}　{str(v)[:500]}' for k,v in exif.items()]
   dst.write_text('\n'.join(fields) or '未找到 EXIF 字段。',encoding='utf-8-sig');return
  im=im.convert('RGBA');im.info.clear()
 im.save(dst)
def ff(c,args,inp=None):
 if not FF or not FF.exists():raise ValueError('FFmpeg 组件缺失。')
 cmd=[FF,'-v','error','-nostdin','-y','-protocol_whitelist','file,pipe']
 cmd+=(['-i',c.f] if inp is None else inp)
 c.cmd(cmd+args,timeout=7200)
def media(c):
 o=c.o;id=c.id;dst=c.dst
 if id=='speech':
  import win32com.client
  voice=win32com.client.Dispatch('SAPI.SpVoice');stream=win32com.client.Dispatch('SAPI.SpFileStream')
  stream.Open(str(dst),3,False)
  try:voice.AudioOutputStream=stream;voice.Rate=o['rate']-10;voice.Speak(readtxt(c.f),16)
  finally:stream.Close()
  return
 if id=='photoShow':
  index=0
  def part(im):
   nonlocal index
   index+=1;c.check('准备图片 '+str(index));ImageOps.pad(rgb(im),(1920,1080),color='white').save(c.dir/f'p{index-1:04}.jpg',quality=95)
  for f in c.files:
   if suffix(f)=='pdf':
    with openpdf(f) as d:
     for page in d:part(render(page,135))
   else:part(image(f))
  vf='fps=25,format=yuv420p'
  if o['motion']!='静态切换':
   frames=25*o['duration'];v=f'mod(on,{frames})/{frames}*0.12'
   z='1+'+v if o['motion']=='缓慢推近' else '1.12-'+v
   vf=f"zoompan=z='{z}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s=1920x1080:fps=25,format=yuv420p"
  ff(c,['-vf',vf,'-c:v','libx264','-threads','3','-preset','veryfast',dst],['-framerate','1/'+str(o['duration']),'-i',c.dir/'p%04d.jpg']);return
 if id=='frames':
  opts=['-ss',o['start'],'-t',o['length']]
  if suffix(dst)=='gif':ff(c,opts+['-vf','fps=8,scale=min(640\\,iw):-2',dst])
  else:dst.mkdir();ff(c,opts+['-vf','fps=1/'+str(o['interval']),dst/'画面_%05d.png'])
  return
 args=[]
 if id=='cutvideo':args+=['-ss',o['start'],'-t',o['length']]
 if id=='sound':args+=['-af',f"volume={o['vol']/100}"+(f",afade=t=in:st=0:d={o['fade']}" if o['fade'] else '')]
 if suffix(dst) in ['mp4','webm','mkv','mov','avi']:
  vf='scale=trunc(iw/2)*2:trunc(ih/2)*2'
  if id=='mvcompress':vf="scale=-2:trunc(min(ih\\,"+o['height']+")/2)*2"
  args+=['-map','0:v:0','-map','0:a:0?','-vf',vf,'-pix_fmt','yuv420p','-threads','3']
  if suffix(dst)=='avi':args+=['-c:v','mpeg4','-q:v','3','-c:a','libmp3lame']
  elif suffix(dst) in ['mp4','mov','mkv']:args+=['-c:v','libx264','-preset','veryfast','-crf',{'均衡':25,'清晰':20,'更小':31}.get(o.get('level'),22),'-c:a','aac']+([] if suffix(dst)=='mkv' else ['-movflags','+faststart'])
  else:args+=['-c:v','libvpx-vp9','-speed','4','-c:a','libopus']
 else:
  args+=['-vn','-map','0:a:0']
  if suffix(dst)=='wma':args+=['-c:a','wmav2','-ar','44100','-ac','2']
  if suffix(dst) in ('m4a','mp3'):args+=['-b:a',str(o.get('kbps',192))+'k']
 ff(c,args+[dst])
def handle(c):
 if S[c.id]['cat']=='image':picture(c)
 else:media(c)
