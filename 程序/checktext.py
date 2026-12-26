from core import *
from collections import Counter
def norm(s):return ''.join(ch for ch in s if ch.isalnum()).casefold()
def check_text(c):
 # Render a local, ordered alternative only for files where the export lost text.
 with openpdf(c.f,c.o) as doc:
  ids=ranges(c.o.get('pages'),len(doc));original=[doc[n].get_text(sort=True) for n in ids]
  target=readtxt(c.dst) if c.dst.is_file() else ''
  missing=Counter(norm(''.join(original)))-Counter(norm(target))
  if not missing and target.strip():return
  if not any(t.strip() for t in original):
   if not target.strip():raise ValueError('没有可提取的文字。扫描页请先用文字识别 OCR。')
   return
  markdown=c.o.get('kind')=='Markdown'
  output=[]
  for n,plain in zip(ids,original):
   c.check('复核文字 · 第 '+str(n+1)+' 页')
   if not markdown:output.append(plain);continue
   page=doc[n];groups=[]
   try:
    found=page.find_tables()
    areas=[]
    for t in found.tables:
     cells=t.extract()
     if not cells or len(cells[0])<2:continue
     rows=['| '+' | '.join((str(v or '').strip().replace('|',r'\|').replace('\n','<br>')) for v in row)+' |' for row in cells]
     rows.insert(1,'| '+' | '.join(['---']*len(cells[0]))+' |')
     areas.append(fitz.Rect(t.bbox));groups.append((t.bbox[1],t.bbox[0],'\n'.join(rows)))
    for x,y,r,b,body,_,typ in page.get_text('blocks'):
     if typ or not body.strip() or any(fitz.Point((x+r)/2,(y+b)/2) in a for a in areas):continue
     groups.append((y,x,body.strip().replace('<','&lt;').replace('>','&gt;')))
    text='\n\n'.join(x[2] for x in sorted(groups))
    if Counter(norm(plain))-Counter(norm(text)):raise ValueError()
   except Exception:text=re.sub(r'\n\s*\n','\n\n',plain).replace('<','&lt;').replace('>','&gt;')
   output.append(text)
  rebuilt='\n\n'.join(output)
  if Counter(norm(''.join(original)))-Counter(norm(rebuilt)):raise ValueError('导出内容与原文字层不符，请检查字体或改用 OCR。')
  c.dst.write_text(rebuilt,encoding='utf8')
  c.u['engine']='内置文字复核';c.note('检测到转换时文字缺失，已用原文字层重建并复核。复杂表格请核对。')
