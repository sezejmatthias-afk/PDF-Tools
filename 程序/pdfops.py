from core import *
import math,zipfile,collections
def imgpage(d,im,o=None):
 o=o or {};w,h=im.size;pad=o.get('margin',0)*72/25.4
 if w*h>120000000:raise ValueError('图片过大，请先缩小。')
 if o.get('paper','').startswith('A4'):
  a,b=(842,595) if w>h and '自动' in o['paper'] else (595,842)
 else:
  scale=min(.5,13000/max(w,h));a=w*scale+2*pad;b=h*scale+2*pad
 p=d.new_page(width=a,height=b);r=fitz.Rect(pad,pad,a-pad,b-pad)
 p.insert_image(r,stream=enc(rgb(im),'JPEG',quality=95,subsampling=0) if w*h>2500000 else enc(im.convert('RGBA') if im.mode in ('RGBA','P','LA') else rgb(im)))
 return p
def addlabel(page,s,where,pt,alpha=1,angle=0,watermark=False):
 font='helv' if s.isascii() else 'china-s'
 w,h=page.rect.width,page.rect.height
 factor=fitz.get_text_length(s,fontname=font,fontsize=1)
 pt=min(pt,(w-36)/max(factor,1),max(0,h-32)/1.35)
 if angle:
  rad=math.radians(angle);cos=abs(math.cos(rad));sin=abs(math.sin(rad))
  pt=min(pt,(w-38)/(factor*cos+1.5*sin),(h-38)/(factor*sin+1.5*cos))
 width=factor*pt
 if pt<3:raise ValueError('文字太长，请缩短。')
 x=(w-width)/2;y=h-22
 if '左' in where:x=18
 if '右' in where:x=w-width-18
 if '顶' in where or '上' in where:y=pt+15
 if where=='居中':y=(h+pt*.55)/2
 start=set(page.get_contents())
 theta=math.radians(angle)
 bx=(abs(math.cos(theta))*width+abs(math.sin(theta))*pt*1.4)/2
 by=(abs(math.sin(theta))*width+abs(math.cos(theta))*pt*1.4)/2
 cx=max(bx+9,min(x+width/2,w-bx-9));cy=max(by+9,min(y-pt*.36,h-by-9))
 center=fitz.Point(cx,cy)*page.derotation_matrix
 origin=fitz.Point(cx-width/2,cy+pt*.36)*page.derotation_matrix
 page.insert_text(origin,s,fontsize=pt,fontname=font,rotate=page.rotation,color=(.26,.29,.38),fill_opacity=alpha,morph=(center,fitz.Matrix(angle)) if angle else None,overlay=True)
 if watermark:
  for ref in set(page.get_contents())-start:
   data=page.parent.xref_stream(ref)
   if b'Tj' in data or b'TJ' in data:page.parent.update_stream(ref,b'% PDFTOOLS-MARK-V1\n'+data)
def pdfa(ctx,src,dst,ver=2):
 if not GS.exists():raise ValueError('缺少归档转换组件。')
 base=GS.parent.parent;c=ctx.dir/'pdfa';c.mkdir(exist_ok=True)
 shutil.copyfile(base/'iccprofiles'/'srgb.icc',c/'srgb.icc')
 shutil.copyfile(base/'lib'/'PDFA_def.ps',c/'make.ps');shutil.copyfile(src,c/'input.pdf')
 ctx.cmd([GS,'-sDEVICE=pdfwrite',f'-dPDFA={ver}','-dPDFACompatibilityPolicy=1','-dSAFER','--permit-file-read=srgb.icc','-sColorConversionStrategy=RGB','-dBATCH','-dNOPAUSE','-q','-sOutputFile=result.pdf','make.ps','input.pdf'],c)
 def letters(p):return collections.Counter(ch for ch in p.get_text() if '\u3400'<=ch<='\u9fff')
 with openpdf(src) as original,openpdf(c/'result.pdf') as doc:
  if 'pdfaid' not in doc.get_xml_metadata() or len(original)!=len(doc):raise ValueError('未检测到 PDF/A 标记或页数不一致。')
  mismatch=any(letters(a)!=letters(b) for a,b in zip(original,doc))
  if mismatch and src.name!='rebuilt.pdf':
   with fitz.open() as rebuilt:
    for a in original:
     ctx.check('重建中文文字层')
     if a.rotation:a.remove_rotation()
     q=rebuilt.new_page(width=a.rect.width,height=a.rect.height)
     q.insert_image(q.rect,stream=enc(render(a,180),'JPEG',quality=95))
     from recognition import addhidden
     addhidden(q,[(x,y,r,b,s,1.) for x,y,r,b,s,*_ in a.get_text('words')])
    rebuilt.subset_fonts();savepdf(rebuilt,c/'rebuilt.pdf')
  elif mismatch:raise ValueError('归档前后中文文字不一致，未提交候选。请检查原文的嵌入字体。')
 if mismatch:
  ctx.note('原字体不兼容，已用页面图像和可搜索文字层重建候选。请核对图像和版面。')
  return pdfa(ctx,c/'rebuilt.pdf',dst,ver)
 shutil.copyfile(c/'result.pdf',dst)
 ctx.note('已写入 PDF/A 标记，尚未通过独立合规验证器检查。')
def concat(c):
 o=c.o;items=[];book=[];out=fitz.open()
 for idx,f in enumerate(c.files):
  c.check(f'整理文件 {idx+1} / {len(c.files)}')
  book.append([1,f.stem,out.page_count+1])
  if suffix(f) in imgs:
   d=fitz.open()
   with Image.open(f) as picture:
    for k in range(getattr(picture,'n_frames',1) if suffix(f) in ('tif','tiff') else 1):
     picture.seek(k);imgpage(d,ImageOps.exif_transpose(picture),o)
  else:
   if suffix(f)!='pdf':
    from offices import convert
    f=convert(c,f)
   d=openpdf(f,o)
  if o.get('pad') and idx+1<len(c.files) and len(d)%2:
   size=d[-1].rect;d.new_page(width=size.width,height=size.height);c.note('已在奇数页材料后补空白页。')
  if o.get('engine')=='PDF24 Creator':
   alt=c.dir/f'{idx:05}.pdf';savepdf(d,alt);items.append(alt)
  if o.get('bookmarks'):
   for l,t,n in d.get_toc():
    if 1<=n<=len(d):book.append([l+1,t,len(out)+n])
  out.insert_pdf(d);d.close()
 if items:
  res=c.dir/'joined.pdf';c.cmd([P24,'-join','-profile','special/justAssemble','-outputFile',res,'-silent',*items])
  c.u['engine']='PDF24 Creator'
  cand=openpdf(res)
  if len(cand)!=len(out):raise ValueError('组件合并后的页数与来源不符。')
  out.close();out=cand
 if o.get('bookmarks'):
  for i,row in enumerate(book):row[0]=min(row[0],book[i-1][0]+1) if i else 1
  out.set_toc(book)
 c.note(f'共 {len(out)} 页，按输入顺序合并。')
 savepdf(out,c.dst);out.close()
def asdoc(c):
 f=c.f;ext=suffix(f)
 if ext in S['officepdf']['types']:
  from offices import convert
  f=convert(c,f)
 if ext in imgs:
  if ext in ('tif','tiff') and c.id in ('ocr','virtual'):
   d=fitz.open()
   with Image.open(f) as im:
    for k in range(getattr(im,'n_frames',1)):
     im.seek(k);imgpage(d,ImageOps.exif_transpose(im))
   return d
  d=fitz.open();imgpage(d,image(f));return d
 return openpdf(f,c.o)
def layoutplan(o,total):
 mode=o['mode'];ids=ranges(o.get('pages'),total)
 if mode.startswith('删除'):
  if not o['pages'].strip():raise ValueError('请输入需要删除的页码。')
  removed=set(ids);ids=[n for n in range(total) if n not in removed]
 elif mode=='倒序排列':ids=ids[::-1]
 elif '奇数' in mode:ids=[i for i in ids if not i%2]
 elif '偶数' in mode:ids=[i for i in ids if i%2]
 if not ids:raise ValueError('没有可保留的页。')
 turns=[int(o['rotate'][:-1])]*len(ids)
 for v in o.get('turns','').replace('，',',').split(','):
  if not v.strip():continue
  m=re.fullmatch(r'\s*(\d+)\s*=\s*(0|90|180|270)\s*',v)
  if not m or not 1<=int(m[1])<=len(ids):raise ValueError('单页旋转请按输出页码填写，例如 1=90,3=180。')
  turns[int(m[1])-1]=(turns[int(m[1])-1]+int(m[2]))%360
 return list(zip(ids,turns))
def handle(c):
 op=c.id;o=c.o;dst=c.dst;mode=o.get('mode','')
 from connector24 import do24,audit,plainpdf
 if do24(c):return
 if op in ('merge','imgpdf'):return concat(c)
 if op=='standard':
  src=c.f
  with openpdf(src,o) as d:
   if d.needs_pass:src=c.dir/'plain.pdf';savepdf(d,src,encryption=fitz.PDF_ENCRYPT_NONE)
  pdfa(c,src,dst,int(o['version'][-2]))
  if mode.startswith('生成'):audit(c,dst,o['version'][-2:])
  return
 if op in ['ocr','table','batchfield','clean']:
  from recognition import process
  return process(c)
 if op=='ebook':
  with openpdf(c.f) as src:
   if src.is_reflowable:src.layout(width=595,height=842,fontsize=12)
   dst.write_bytes(src.convert_to_pdf());return
 with asdoc(c) as d:
  ids=ranges(o.get('pages'),len(d))
  if op=='split':
   dst.mkdir();chapters={}
   if mode=='按一级书签':
    chapters={n-1:fname(s,50) for lev,s,n in d.get_toc() if lev==1 and 1<=n<=len(d)}
    if not chapters:raise ValueError('PDF 没有指向页面的一级书签，请改用页码范围。')
    chapters.setdefault(0,'前置页');starts=sorted(chapters)+[len(d)]
    groups=[list(range(a,b)) for a,b in zip(starts,starts[1:])]
   else:groups=[ranges(g,len(d)) for g in re.split(r'[,，;；]+',o['groups']) if g.strip()] if o['groups'].strip() else [ids[i:i+o['step']] for i in range(0,len(d),o['step'])]
   for i,grp in enumerate(groups,1):
    c.check(f'拆分 {i} / {len(groups)}')
    with fitz.open() as a:
     for n in grp:a.insert_pdf(d,from_page=n,to_page=n)
     label=chapters.get(grp[0],f'第{grp[0]+1}-{grp[-1]+1}页');savepdf(a,dst/f'{i:04}_{label}.pdf')
   return
  if op=='layout':
   plan=layoutplan(o,len(d));ids=[x[0] for x in plan]
   if len(set(ids))!=len(ids):
    with fitz.open() as dup:
     for n,turn in plan:
      dup.insert_pdf(d,from_page=n,to_page=n);p=dup[-1];p.set_rotation((p.rotation+turn)%360)
     savepdf(dup,dst)
    c.note('重复页面已独立复制，请检查书签与跨页链接。');return
   d.select(ids)
   for p,(_,turn) in zip(d,plan):p.set_rotation((p.rotation+turn)%360)
  elif op=='compress':
   a,b={'均衡':(150,76),'清晰':(220,88),'精简':(96,55),'无损':(0,100)}[o['level'][:2]]
   if o.get('engine')=='PDF24 Creator' and a:
    c.cmd([P24,'-compress','-dpi',a,'-imageQuality',b,'-outputFile',dst,'-silent',plainpdf(c)])
    c.u['engine']='PDF24 Creator'
   else:
    if a:d.rewrite_images(dpi_threshold=a+15,dpi_target=a,quality=b)
    savepdf(d,dst)
   if dst.stat().st_size>=c.f.stat().st_size and o['keep']:
    shutil.copyfile(c.f,dst);c.note('原件已经较小，保留原始质量。')
   delta=1-dst.stat().st_size/max(c.f.stat().st_size,1)
   c.note(f'体积减少 {delta:.1%}。' if delta>=0 else f'体积增加 {-delta:.1%}。')
   return
  elif op=='unmark' and mode=='指定嵌入图片':
   from placed import strip_image
   strip_image(c,d)
  elif op in ['number','mark','read','redact','unmark','crop']:
   hits=0
   if op=='unmark':
    marked={ref for n in ids for ref in d[n].get_contents() if d.xref_stream(ref).startswith(b'% PDFTOOLS-MARK-V1\n')}
   for i,n in enumerate(ids):
    p=d[n];c.check(f'第 {n+1} 页')
    if op=='number':
     label=o['pattern'].replace('{n}',str(o['first']+i)).replace('{total}',str(len(ids)))
     addlabel(p,label,o['pos'],o['fontsize'])
    elif op=='mark' and o['mode']=='图片':
     from suite_ops import mark_image
     mark_image(p,o)
    elif op=='mark':addlabel(p,o['label'],o['pos'],o['fontsize'],o['alpha']/100,32 if o['diagonal'] else 0,True)
    elif op=='unmark':
     before=hits
     for ref in p.get_contents():
      if ref in marked:d.update_stream(ref,b' ');hits+=1
     if hits!=before:p.clean_contents(sanitize=True)
    elif op=='crop':
     a=p.cropbox;k=72/25.4;b=fitz.Rect(a.x0+k*o['left'],a.y0+k*o['top'],a.x1-k*o['right'],a.y1-k*o['bottom'])
     if b.is_empty:raise ValueError('裁剪量大于页面尺寸。')
     p.set_cropbox(b)
    elif op=='read' and mode.startswith('添加'):
     p.add_text_annot((24,24),o['label']);hits+=1
    else:
     found=p.search_for(o['label'])
     for r in found:
      if op=='redact':p.add_redact_annot(r,fill=(0,0,0))
      else:p.add_highlight_annot(r)
     hits+=len(found)
     if op=='redact' and found:p.apply_redactions()
   if op in ('read','redact','unmark') and not hits:raise ValueError('没有匹配的文字或可识别的自有水印。')
   if hits:c.note(f'处理了 {hits} 处。')
   if op=='redact':
    d.set_metadata({});d.del_xml_metadata();d.set_toc([])
    for name in d.embfile_names():d.embfile_del(name)
    for n in ids:
     if d[n].search_for(o['label']):raise ValueError('仍检索到目标文字，本次结果未提交。')
    c.note('仅检查了指定页可检索文字。图片、批注、其他图层与文字变体请人工复核。')
  elif op=='lock':
   if mode.startswith('移除'):
    if not d.needs_pass:raise ValueError('文档未设置打开密码。')
    savepdf(d,dst,encryption=fitz.PDF_ENCRYPT_NONE)
   else:
    pw=o['newpass']
    if len(pw.encode('utf8'))>39:raise ValueError('密码 UTF-8 编码后不能超过 39 字节。')
    owner=o['owner'] or pw
    if len(owner.encode('utf8'))>39:raise ValueError('权限密码过长。')
    perm=fitz.PDF_PERM_ACCESSIBILITY
    if o['printing']:perm|=fitz.PDF_PERM_PRINT|fitz.PDF_PERM_PRINT_HQ
    if o['copying']:perm|=fitz.PDF_PERM_COPY
    if o['changing']:perm|=fitz.PDF_PERM_MODIFY|fitz.PDF_PERM_ANNOTATE|fitz.PDF_PERM_FORM|fitz.PDF_PERM_ASSEMBLE
    savepdf(d,dst,encryption=fitz.PDF_ENCRYPT_AES_256,user_pw=pw,owner_pw=owner,permissions=perm)
   return
  elif op in ('cut','print'):
   with fitz.open() as out:
    if op=='cut':
     for p in d:
      a=p.rect;f=o['ratio']/100;w=a.width;h=a.height
      parts=[(0,0,w*f,h),(w*f,0,w,h)] if mode=='左右' else [(0,0,w,h*f),(0,h*f,w,h)]
      for r in parts[::-1] if o['backward'] else parts:
       clip=fitz.Rect(r);page=out.new_page(width=clip.width,height=clip.height);page.show_pdf_page(page.rect,d,p.number,clip=clip)
    else:
     count=int(o['grid'][0]);cols=3 if count==9 else 2;rows=count//cols
     W,H=(842,595) if count==2 else (595,842);g=o['gap']
     for n in ids:
      if n%count==0:q=out.new_page(width=W,height=H)
      i=n%cols;j=n%count//cols
      q.show_pdf_page(fitz.Rect(W*i/cols+g,H*j/rows+g,W*(i+1)/cols-g,H*(j+1)/rows-g),d,n)
    savepdf(out,dst);return
  elif op=='link' and not mode.startswith('按清单'):
   from suite_ops import add_links
   add_links(c,d,ids)
  elif op=='link':
   toc=d.get_toc() if o['keep'] else []
   for s in re.split(r'[,，;；]',o['list']):
    a,b=s.strip().split(maxsplit=1)
    if int(a)<1 or int(a)>len(d):raise ValueError('书签页码越界。')
    toc.append([1,b,int(a)])
   d.set_toc(toc)
  elif op=='diffpdf':
   import numpy as np
   dst.mkdir();rows=[]
   with openpdf(c.files[1],o) as other:
    for i in range(max(len(d),len(other))):
     c.check(f'对照第 {i+1} 页')
     if i>=min(len(d),len(other)):rows.append(f'第 {i+1} 页只在第 {1 if i<len(d) else 2} 份出现');continue
     a,b=render(d[i],110),render(other[i],110)
     if a.size!=b.size:rows.append(f'第 {i+1} 页尺寸不同');b=b.resize(a.size)
     old=np.asarray(a).astype(np.int16);new=np.asarray(b).astype(np.int16)
     mask=np.max(abs(old-new),axis=2)>o['threshold']
     if mask.any():
      new[mask]=[240,36,46];Image.fromarray(new.astype('uint8')).save(dst/f'差异_{i+1:04}.png')
      rows.append(f'第 {i+1} 页差异面积 {mask.mean():.3%}')
   (dst/'说明.txt').write_text('\n'.join(rows) or '在当前容差下未发现差异。',encoding='utf8');return
  elif op=='form':
   kv=dict(v.split('=',1) for v in re.split('[;；]',o['label']) if '=' in v);matches=[]
   for page in d:
    for a in page.widgets():
     if a.field_type==fitz.PDF_WIDGET_TYPE_TEXT and a.field_name in kv:
      a.field_value=kv[a.field_name];a.update();matches.append(a.field_name)
   if not matches:raise ValueError('没有符合名称的文本字段。')
   if o['bake']:d.bake(annots=False,widgets=True)
   c.note(f'已填写 {len(matches)} 个字段。')
  elif op=='properties':
   meta={} if o['clear'] else d.metadata
   if o['clear']:d.del_xml_metadata()
   for k in ['title','author']:
    if o[k]:meta[k]=o[k]
   d.set_metadata(meta)
  elif op=='attach':
   dst.mkdir()
   for k in d.embfile_names():unique(dst/fname(d.embfile_info(k).get('filename') or k)).write_bytes(d.embfile_get(k))
   for page in d:
    for a in page.annots(types=[fitz.PDF_ANNOT_FILE_ATTACHMENT]):unique(dst/fname(a.file_info['filename'])).write_bytes(a.get_file())
   if not any(dst.iterdir()):raise ValueError('此 PDF 没有可提取的附件。')
   c.note('附件未经安全检查，打开前请确认来源。');return
  elif op=='overlay':
   with openpdf(c.files[1],o) as other:
    for p in d:p.show_pdf_page(p.rect,other,0 if o['repeat'] else p.number%len(other),overlay=o['layer'].startswith('覆盖'))
  elif op=='flatten':d.bake(annots=o['annots'],widgets=o['widgets'])
  elif op=='fig':
   dst.mkdir();seen=set();rows=[['图片','来源页','宽度','高度']]
   for pno in ids:
    c.check(f'提取第 {pno+1} 页')
    for xr,sm,w,h,*_ in d[pno].get_images():
     if xr in seen or not xr or min(w,h)<o['minside']:continue
     seen.add(xr);a=d.extract_image(xr)
     if not a:continue
     file=dst/f"第{pno+1:04}页_{len(rows):03}.{a['ext']}"
     file.write_bytes(a['image']);rows.append([file.name,pno+1,w,h])
   if len(rows)==1:raise ValueError('未找到符合尺寸的内嵌图片，可调低限制或使用 PDF 转图片。')
   if o['index']:exportbook(dst/'图片清单.xlsx',[('内嵌图片',rows)])
   return
  elif op in ('pdfimg','offimg'):
   dst.mkdir()
   for n in ids:
    c.check('渲染第 '+str(n+1)+' 页')
    im=render(d[n],o['dpi']);im.save(dst/f"第{n+1:04}页.{o['format'].lower()}",quality=94,dpi=(o['dpi'],o['dpi']))
   return
  elif op=='text':
   txt='\n\n'.join(d[n].get_text(sort=True) for n in ids)
   if not txt.strip():raise ValueError('没有可提取文字，请使用文字识别 OCR。')
   dst.write_text(txt,encoding='utf-8-sig');return
  elif op=='html':
   parts=['<!doctype html><html lang="zh"><meta charset="utf-8"><title>本地文档</title><style>body{background:#ddd}div{position:relative;background:white;margin:20px auto;overflow:hidden}</style>']
   for n in ids:parts.append(d[n].get_text('html'))
   dst.write_text(''.join(parts)+'</html>',encoding='utf8');return
  elif op in ('word','ppt'):
   from offices import frompdf
   return frompdf(c,d,ids)
  elif op!='repair':raise ValueError('不支持此操作。')
  if op=='repair':c.note('文件结构已重建，缺失内容无法自动恢复。')
  savepdf(d,dst)
