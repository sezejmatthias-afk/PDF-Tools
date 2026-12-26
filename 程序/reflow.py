"""Reflowable EPUB 3, including rendered fallbacks for image-only pages."""
from core import *
import zipfile
def epub(c):
 filename=html.escape(c.f.stem)
 xhtml='<?xml version="1.0" encoding="utf-8"?><html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="zh-CN"><head><title>'+filename+'</title><style>p{font-size:1em;line-height:1.7}img{max-width:100%;height:auto}</style></head><body>'
 manifest=['<item id="nav" properties="nav" href="nav.xhtml" media-type="application/xhtml+xml"/>'];spine=[];links=[];expected=[]
 with openpdf(c.f,c.o) as d,zipfile.ZipFile(c.dst,'w',compression=zipfile.ZIP_DEFLATED) as z:
  z.writestr('mimetype','application/epub+zip',compress_type=zipfile.ZIP_STORED)
  z.writestr('META-INF/container.xml','<?xml version="1.0" encoding="UTF-8"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OPS/book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
  for i,n in enumerate(ranges(c.o['pages'],len(d))):
   c.check(f'制作第 {i+1} 节');pg=d[n];body=[];key='p'+str(i+1);label=f'第 {n+1} 页'
   text=re.sub('[\x00-\x08\x0b\x0c\x0e-\x1f]','',pg.get_text(sort=True)).strip()
   if text:
    body=['<p>'+html.escape(p.strip()).replace('\n','<br/>')+'</p>' for p in re.split('\n\\s*\n',text) if p.strip()]
    expected.append(re.sub(r'\s','',text)[:30])
   if not text or pg.get_images() or pg.get_drawings():
    im=render(pg,130);im.thumbnail((1400,1800))
    z.writestr('OPS/'+key+'.jpg',enc(im,'JPEG',quality=90))
    manifest.append(f'<item id="img{key}" href="{key}.jpg" media-type="image/jpeg"/>')
    body.append(f'<p><img src="{key}.jpg" alt="{label}原图"/></p>')
   z.writestr('OPS/'+key+'.xhtml',xhtml+''.join(body)+'</body></html>')
   manifest.append(f'<item id="{key}" href="{key}.xhtml" media-type="application/xhtml+xml"/>')
   spine.append(f'<itemref idref="{key}"/>');links.append(f'<li><a href="{key}.xhtml">{label}</a></li>')
  z.writestr('OPS/nav.xhtml',xhtml+'<nav epub:type="toc"><h1>目录</h1><ol>'+''.join(links)+'</ol></nav></body></html>')
  now=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
  z.writestr('OPS/book.opf','<?xml version="1.0" encoding="UTF-8"?><package xmlns="http://www.idpf.org/2007/opf" unique-identifier="uid" version="3.0"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">urn:uuid:'+str(uuid.uuid4())+'</dc:identifier><dc:language>zh-CN</dc:language><dc:title>'+filename+'</dc:title><meta property="dcterms:modified">'+now+'</meta></metadata><manifest>'+''.join(manifest)+'</manifest><spine>'+''.join(spine)+'</spine></package>')
 with openpdf(c.dst) as book:
  if expected and not any(p.get_text().strip() for p in book):raise ValueError('EPUB 回读未找到正文，请尝试离线翻页书。')
 c.u['engine']='内置处理';c.note('已生成并回读 EPUB 3。正文重新排版，含图形的页面附原图。')
