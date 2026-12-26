"""Print-ready A4 layouts. Preview and export share the same renderer."""
from core import *
from editor import readpayload,edit,token
from decimal import Decimal,InvalidOperation,ROUND_HALF_UP
from functools import lru_cache
import math

def check_inputs(id,paths,o):
 data=readpayload(o)
 if id in ('editpdf','signpdf'):
  if not data.get('items') and data.get('toc') is None:raise ValueError('请先打开编辑器，添加内容或调整书签。')
  if paths and data.get('version') and token(paths[0])!=data['version']:raise ValueError('原文件已变化，请返回并重新载入。')
 elif id=='application':
  if data.get('labels') and len(data['labels'])!=len(paths):raise ValueError('材料与分节标题不一致，请重新核对。')
 elif o['mode']=='排版账单':
  if paths:raise ValueError('排版账单不需要文件。请移除输入，或选择校验模式。')
  bill_rows(data,True)
 elif not P24:raise ValueError('请检查本机的 PDF24 安装。')
 elif o['mode']=='校验电子发票':
  if len(paths)!=1:raise ValueError('请选择一份电子发票 XML 或 PDF。')
 else:
  if sorted(suffix(p) for p in paths) not in (['xml'],['pdf','xml']):raise ValueError('请添加一份 XML，可搭配一份普通 PDF。')
  if len(paths)==2 and not o['format'].startswith('ZUG'):raise ValueError('配套的 PDF 仅用于 ZUGFeRD 输出。请选择对应格式或移除 PDF。')

INK=(.09,.16,.28);BLUE=(.13,.33,.77);MUTE=(.32,.4,.53);RULE=(.84,.87,.93)
@lru_cache(maxsize=1)
def font():return fitz.Font(fontfile=str(FONT))
def label(p,x,y,s,size=11,col=INK,width=490,right=False):
 s=' '.join(str(s).split())
 if not s:return
 factor=font().text_length(s,fontsize=1)
 z=min(size,width/max(factor,.01))
 if z<5:raise ValueError('有一项文字过长，请缩短后再预览。')
 p.insert_text((x-factor*z if right else x,y),s,fontsize=z,fontname='LocalYaHei',fontfile=str(FONT),color=col)
def line(p,y):p.draw_line((42,y),(553,y),color=RULE,width=.65)
def newpage(doc,heading,subtitle,num,pages):
 p=doc.new_page(width=595,height=842)
 p.draw_rect((42,43,67,49),color=None,fill=BLUE)
 label(p,42,91,heading,26,INK,360);label(p,553,88,subtitle,11,BLUE,135,True)
 line(p,783);label(p,42,807,heading,9,MUTE,370);label(p,553,807,f'{num}  /  {pages}',10,MUTE,110,True)
 return p
def amount(v,hi):
 try:d=Decimal(str(v or 0))
 except InvalidOperation:raise ValueError('请检查数量、单价和税率。')
 if not d.is_finite() or not 0<=d<=hi or d.as_tuple().exponent < -4:raise ValueError('请检查数值范围，最多保留 4 位小数。')
 return d
def money(x):return x.quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
def bill_rows(data,strict):
 rows=data.get('rows',[])
 if not 1<=len(rows)<=300:raise ValueError('请填写 1 到 300 项费用。')
 if strict and not all(str(data.get(k,'')).strip() for k in ('seller','buyer','date')):raise ValueError('请填写日期、提供方和接收方。')
 result=[]
 for idx,r in enumerate(rows):
  qty=amount(r.get('qty'),10**7);price=amount(r.get('price'),10**10);tax=amount(r.get('tax'),100)
  if strict and (not r.get('label','').strip() or qty<=0 or str(r.get('price','')).strip()==''):raise ValueError(f'请补齐第 {idx+1} 行项目、数量和单价。')
  sub=money(qty*price);fee=money(sub*tax/100)
  result.append((r.get('label','') or '待填写项目',qty,price,tax,sub,fee))
 return result
def bill(doc,data):
 rows=bill_rows(data,False);pages=math.ceil(len(rows)/11)
 currency=data.get('currency','CNY')
 sub=sum(t[4] for t in rows);tax=sum(t[5] for t in rows)
 for idx in range(pages):
  p=newpage(doc,data.get('title') or '费用明细',currency,idx+1,pages)
  for x,k,s in [(42,'seller','提供方'),(302,'buyer','接收方')]:
   label(p,x,136,s,10,MUTE);label(p,x,160,data.get(k) or '待填写',14,INK,243)
  label(p,42,201,'编号   '+(data.get('code') or '—'),11,MUTE,250);label(p,553,201,data.get('date',''),11,MUTE,200,True)
  p.draw_rect((42,222,553,253),color=None,fill=(.92,.95,1))
  for i,x in enumerate([52,285,375,438,543]):
   label(p,x,242,['项目','数量','未税单价','税率','含税金额'][i],10,BLUE,90,i>0)
  for j,(title,q,price,rate,net,fee) in enumerate(rows[11*idx:11*idx+11]):
   y=275+30*j
   for i,(x,width,s) in enumerate([(52,158,title),(285,65,q),(375,80,price),(438,52,str(rate)+'%'),(543,98,f'{net+fee:,.2f}')]):
    label(p,x,y,s,10,INK,width,i>0)
   line(p,y+10)
  if idx==pages-1:
   for y,txt,value in [(625,'未税小计',sub),(649,'税额',tax),(685,'合计  '+currency,sub+tax)]:
    label(p,322,y,txt,12 if y==685 else 10,MUTE,90);label(p,543,y,f'{value:,.2f}',17 if y==685 else 11,BLUE if y==685 else INK,150,True)
   label(p,42,722,data.get('note',''),10,MUTE,511)
  label(p,42,761,'费用记录单，仅供核对。',9,MUTE)
 return currency+' '+f'{sub+tax:,.2f}'
def cover(doc,data,starts=None):
 titles=data.get('labels') or ['申请信','个人简历','证明材料']
 pages=math.ceil(len(titles)/14)
 for i in range(pages):
  p=newpage(doc,data.get('title') or '申请材料','目  录',i+1,pages)
  label(p,42,159,data.get('author') or '',19,BLUE,510)
  label(p,42,190,data.get('contact') or '',11,MUTE,510)
  label(p,42,246,'材料清单',12,INK);label(p,553,246,'起始页' if starts else '顺序预览',10,MUTE,100,True)
  line(p,260)
  for j,s in enumerate(titles[i*14:i*14+14]):
   n=j+i*14;y=286+35*j
   label(p,42,y,f'{n+1:02d}',11,BLUE,42);label(p,86,y,s or f'材料 {n+1}',12,INK,405)
   label(p,553,y,starts[n] if starts else '—',10,MUTE,45,True);line(p,y+10)
 return str(len(titles))+' 份材料'
def paper_preview(d):
 with fitz.open() as doc:
  total=(bill if d['id']=='invoice' else cover)(doc,d['data'])
  page=max(0,min(int(d.get('page',0)),len(doc)-1))
  pix=doc[page].get_pixmap(matrix=fitz.Matrix(1.5,1.5))
  return dict(url='data:image/png;base64,'+base64.b64encode(pix.tobytes('png')).decode('ascii'),total=total,page=page,pages=len(doc))
def bundle(c,data):
 from pdfops import concat
 # Keep the original input order and nested bookmarks.
 tmp=c.dir/'materials.pdf';dst=c.dst;c.dst=tmp;c.o.update(bookmarks=True,paper='A4 自动',margin=8)
 try:concat(c)
 finally:c.dst=dst
 with openpdf(tmp) as d:
  toc=d.get_toc();roots=[a for a in toc if a[0]==1]
  titles=data.get('labels') or [p.stem for p in c.files]
  titles=[s.strip() or p.stem for s,p in zip(titles,c.files)]
  for row,title in zip(roots,titles):row[1]=title
  if c.o['cover']:
   offset=math.ceil(len(titles)/14)
   for a in toc:a[2]+=offset
   with fitz.open() as front:
    cover(front,dict(data,labels=titles),[a[2] for a in roots]);front.subset_fonts()
    d.insert_pdf(front,start_at=0)
   for idx,a in enumerate(roots):
    y=286+35*(idx%14);page=d[idx//14]
    page.insert_link(dict(kind=fitz.LINK_GOTO,**{'from':fitz.Rect(40,y-21,555,y+8)},page=a[2]-1,to=fitz.Point(0,0)))
   toc.insert(0,[1,'材料目录',1])
  d.set_toc(toc);savepdf(d,dst)
  c.notes=[s for s in c.notes if '按输入顺序合并' not in s];c.note(f'共 {len(d)} 页，正文 {len(c.files)} 份。已按分节标题设置书签。')
  c.u['engine']='本地材料编排'
def validate_invoice(c,exe):
 report=c.dir/'invoice.json'
 r=subprocess.run([str(exe),'-validateInvoice',str(c.f),'-report',str(report),'-langCode','en'],capture_output=True,timeout=300,creationflags=HIDE,cwd=c.dir)
 info=readjson(report,{})
 if r.returncode not in (0,1) or not info.get('files'):raise ValueError('PDF24 无法执行校验，请检查文件类型或本机组件。')
 item=info['files'][0];passed=bool(info.get('valid')) and r.returncode==0
 state=('通过格式校验' if passed else '未通过格式校验') if item.get('invoice') else '未找到支持的电子发票'
 if item.get('notRun') and not item.get('errors') and item.get('invoice'):state='部分规则未执行，无法确认通过'
 c.u['invoiceCheck']=dict(passed=passed,status=state,errors=item.get('errors',0),warnings=item.get('warnings',0),notRun=item.get('notRun',0))
 c.note(state+'。仅检查电子发票数据格式，详见报告。')
 rows=[state,'来源文件  '+c.f.name,'格式  '+str(item.get('format') or '—'),f"错误 {item.get('errors',0)} 项    警告 {item.get('warnings',0)} 项",'PDF24 本机校验  ·  '+stamp(),'仅检查电子发票结构与规则，不能核验真伪。']
 if item.get('notRun'):rows+=['未执行的规则集数量  '+str(item['notRun'])]
 for issue in item.get('findings',[]):
  s='  '.join(str(issue.get(k,'') or '') for k in ('id','severity','text','message','where'))
  rows.extend(s[i:i+83] for i in range(0,len(s),83))
 with fitz.open() as d:
  n=math.ceil(len(rows)/26)
  for i in range(n):
   p=newpage(d,'电子发票校验报告','PDF24 Creator',i+1,n)
   for j,s in enumerate(rows[i*26:i*26+26]):label(p,42,142+24*j,s,14 if j==0 and i==0 else 10,BLUE if not j else INK,510)
  d.subset_fonts();savepdf(d,c.dst)
def convert_invoice(c,exe):
 import xml.etree.ElementTree as ET
 xml=next(p for p in c.files if suffix(p)=='xml')
 if xml.stat().st_size>30000000:raise ValueError('XML 最大支持 30 MB。')
 b=xml.read_bytes()
 if b'\0' in b or re.search(br'<!DOCTYPE|<!ENTITY',b,re.I):raise ValueError('请选择不含外部实体或 DTD 的 UTF-8 电子发票 XML。')
 try:root=ET.fromstring(b)
 except Exception:raise ValueError('无法读取电子发票 XML。')
 if root.tag.split('}')[-1] not in ('CrossIndustryInvoice','Invoice','CreditNote'):raise ValueError('请选择 CII 或 UBL 电子发票 XML。')
 mode={'普通 PDF':'pdf','ZUGFeRD EN16931':'zugferd:en16931','XRechnung CII':'xrechnung:cii','XRechnung UBL':'xrechnung:ubl'}[c.o['format']]
 args=[exe,'-createInvoice',xml,c.dst,'-outputType',mode,'-langCode','en']
 if len(c.files)==2:args.extend(['-pdfFile',next(p for p in c.files if suffix(p)=='pdf')])
 try:c.cmd(args,timeout=300)
 except ValueError:raise ValueError('PDF24 无法用当前材料生成所选格式。请先校验 XML，检查标准和必填项目。')
 if suffix(c.dst)=='xml':ET.parse(c.dst)
 c.note('已导出，请再用“校验电子发票”检查结果。')
def handle(c):
 data=readpayload(c.o)
 if c.id in ('editpdf','signpdf'):return edit(c)
 if c.id=='application':return bundle(c,data)
 if c.o['mode']=='排版账单':
  with fitz.open() as d:
   bill(d,data);d.subset_fonts();savepdf(d,c.dst)
  c.u['engine']='本地排版';c.note('费用明细已保存。任务记录不保留表单输入值。')
 else:
  c.u['engine']='PDF24 Creator'
  exe=P24.parent/'pdf24-Toolbox.exe'
  (validate_invoice if c.o['mode']=='校验电子发票' else convert_invoice)(c,exe)
