"""In-app device actions with no changes to the user's default printer."""
from core import *
VIRTUAL='Microsoft Print to PDF'
def pdf_queue():
 import win32print
 h=win32print.OpenPrinter(VIRTUAL)
 try:
  p=win32print.GetPrinter(h,2)
  if p['pDriverName'].casefold()!='microsoft print to pdf' or p['pPortName'].upper()!='PORTPROMPT:':raise ValueError('未找到标准虚拟打印端口。')
  return True
 finally:win32print.ClosePrinter(h)
def print_pdf(c):
 from pdfops import asdoc
 import ctypes,win32ui,win32con
 from ctypes import wintypes
 from PIL import ImageWin
 try:pdf_queue()
 except Exception:raise ValueError('未启用 Microsoft Print to PDF。请使用「图片转 PDF」或「Office 转 PDF」。')
 class DocInfo(ctypes.Structure):
  _fields_=[('cbSize',ctypes.c_int),('docName',wintypes.LPCWSTR),('output',wintypes.LPCWSTR),('dataType',wintypes.LPCWSTR),('flags',wintypes.DWORD)]
 gdi=ctypes.WinDLL('gdi32',use_last_error=True)
 gdi.StartDocW.argtypes=[wintypes.HDC,ctypes.POINTER(DocInfo)];gdi.StartDocW.restype=ctypes.c_int
 with asdoc(c) as doc:
  selected=ranges(c.o['pages'],len(doc));dc=win32ui.CreateDC();dc.CreatePrinterDC(VIRTUAL);printing=False
  try:
   w=dc.GetDeviceCaps(win32con.HORZRES);h=dc.GetDeviceCaps(win32con.VERTRES);handle=dc.GetHandleOutput()
   if min(w,h)<=0:raise ValueError('虚拟打印机没有可用纸张。')
   info=DocInfo(ctypes.sizeof(DocInfo),'PDF工具 '+c.j['key'],str(c.dst),None,0)
   if gdi.StartDocW(handle,ctypes.byref(info))<=0:raise ValueError('虚拟打印机无法开始打印，请检查打印后台服务。')
   printing=True
   for i in selected:
    c.check('打印第 '+str(i+1)+' 页')
    im=render(doc[i],c.o['dpi'])
    if c.o['turn'] and ((im.width>im.height)!=(w>h)):im=im.transpose(Image.Transpose.ROTATE_90)
    k=min(w/im.width,h/im.height);a=round((w-im.width*k)/2);b=round((h-im.height*k)/2)
    dc.StartPage();ImageWin.Dib(im).draw(handle,(a,b,w-a,h-b));dc.EndPage()
   dc.EndDoc();printing=False
  finally:
   if printing:
    try:dc.AbortDoc()
    except Exception:pass
   dc.DeleteDC()
  for n in range(80):
   try:
    with fitz.open(c.dst) as check:
     if len(check)==len(selected):break
   except Exception:pass
   time.sleep(.15);c.check()
  else:raise ValueError('打印未完成，请检查 Windows 打印队列。')
  c.u['engine']=VIRTUAL;c.note('已直接保存打印图像，不保留文字层、书签和表单。使用虚拟队列的当前纸张设置。')
def wia(action,d):
 import win32com.client,pythoncom
 pythoncom.CoInitialize()
 try:
  manager=win32com.client.Dispatch('WIA.DeviceManager')
  devices=[v for v in manager.DeviceInfos if int(v.Type)==1]
  if action=='list':
   return dict(devices=[dict(name=str(v.Properties('Name').Value),key=str(v.DeviceID)) for v in devices])
  dev=next((v for v in devices if str(v.DeviceID)==d['key']),None)
  if not dev:raise ValueError('设备已断开，请刷新列表或导入已有图片。')
  try:connection=dev.Connect()
  except Exception:raise ValueError('扫描仪未联机或暂时不可用。请检查电源、连接及占用情况，再点「检测连接」。')
  if not connection.Items.Count:raise ValueError('设备没有可用的扫描源。')
  item=connection.Items(1)
  if action=='check':return dict(connected=True,items=connection.Items.Count)
  if action!='scan':raise ValueError('未知操作。')
  notes=[];dpi=int(d.get('dpi',200));color=d.get('mode','彩色')
  if dpi not in (150,200,300,600):raise ValueError('分辨率不受支持。')
  def setprop(no,value):
   try:item.Properties(str(no)).Value=value;return True
   except Exception:return False
  if not setprop(6146,{'彩色':1,'灰度':2,'黑白':4}[color]):notes.append('颜色采用设备默认值')
  if not (setprop(6147,dpi) and setprop(6148,dpi)):notes.append('分辨率采用设备默认值')
  try:imfile=item.Transfer('{B96B3CAF-0728-11D3-9D7B-0000F81EF32E}')
  except Exception:raise ValueError('设备没有返回扫描图像，请检查是否放入纸张，或换用较低的分辨率。')
  target=safe_local(d.get('out') or PROFILE/'PDF工具结果');target.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=target,prefix='.scan-') as td:
   tmp=Path(td)/'page.png';imfile.SaveFile(str(tmp))
   with Image.open(tmp) as im:
    dest=unique(target/('扫描_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')+'.png'))
    rgb(im).save(Path(td)/'saved.png',dpi=im.info.get('dpi',(dpi,dpi)))
    (Path(td)/'saved.png').rename(dest)
  return dict(file=str(dest),notes=notes)
 finally:pythoncom.CoUninitialize()
if __name__=='__main__':
 try:
  req=json.loads(sys.stdin.buffer.read().decode('utf8'));result=wia(req['cmd'],req)
 except Exception as ex:result=dict(error=str(ex)[:180])
 sys.stdout.buffer.write(json.dumps(result,ensure_ascii=False).encode('utf8'))
