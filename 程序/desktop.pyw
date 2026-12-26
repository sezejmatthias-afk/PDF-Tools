import sys,os,traceback,ctypes
from ctypes import wintypes
from pathlib import Path
os.environ.setdefault('QT_LOGGING_RULES','qt.webenginecontext.debug=false')
def fail(error):
 import ctypes
 ctypes.windll.user32.MessageBoxW(0,'PDF工具启动出现问题，请检查本机运行环境。\n'+str(error)[:500],'PDF工具',0x10)
try:
 from PySide6.QtCore import QUrl,QLocale
 from PySide6.QtGui import QIcon,QKeySequence,QShortcut
 from PySide6.QtWidgets import QApplication,QMessageBox
 from PySide6.QtWebEngineWidgets import QWebEngineView
 from PySide6.QtWebEngineCore import QWebEnginePage,QWebEngineSettings,QWebEngineProfile
 from PySide6.QtWebChannel import QWebChannel
 from bridge import *
except Exception as error:
 if __name__=='__main__':fail(error)
 raise
class Page(QWebEnginePage):
 def acceptNavigationRequest(self,url,kind,main):
  return main and url==QUrl.fromLocalFile(str(APP/'index.html'))
 def createWindow(self,typ):return None
 def javaScriptConsoleMessage(self,lev,msg,line,src):
  if sys.stderr and lev!=QWebEnginePage.JavaScriptConsoleMessageLevel.InfoMessageLevel:print(line,msg[:340],file=sys.stderr)
class Window(QWebEngineView):
 hotkeyHandle=None
 keyChoice=''
 keyOptions={'J':(0x4f34,0x4003),'I':(0x4f35,0x4003),'O':(0x4f36,0x4007)}
 def setCaptureKey(self,key):
  key=key or ''
  if self.keyChoice==key:return True
  user=ctypes.windll.user32
  handle=None
  if key:
   if key not in self.keyOptions:return False
   handle=wintypes.HWND(int(self.winId()))
   ident,mods=self.keyOptions[key]
   if not user.RegisterHotKey(handle,ident,mods,ord(key)):return False
  if self.hotkeyHandle:user.UnregisterHotKey(self.hotkeyHandle,self.keyOptions[self.keyChoice][0])
  self.hotkeyHandle=handle;self.keyChoice=key
  return True
 def nativeEvent(self,eventType,message):
  if self.hotkeyHandle and bytes(eventType)==b'windows_generic_MSG':
   msg=wintypes.MSG.from_address(int(message))
   if msg.message==0x0312 and msg.wParam==self.keyOptions[self.keyChoice][0]:
    if not QApplication.activeModalWidget():QTimer.singleShot(0,lambda:self.api.notify(action='ocrHotkey'))
    return True,0
  return super().nativeEvent(eventType,message)
 def __init__(self,args):
  super().__init__()
  self.setWindowTitle('PDF工具');self.setWindowIcon(QIcon(str(APP/'app.ico')))
  self.setMinimumSize(760,515)
  geo=QApplication.primaryScreen().availableGeometry()
  self.resize(min(1410,int(geo.width()*.92)),min(940,int(geo.height()*.91)))
  self.move(geo.center()-self.rect().center())
  self.setContextMenuPolicy(Qt.NoContextMenu)
  profile=QWebEngineProfile.defaultProfile()
  self.pg=Page(profile,self);self.setPage(self.pg)
  settings=self.settings()
  for name in ('LocalContentCanAccessRemoteUrls','LocalContentCanAccessFileUrls','JavascriptCanOpenWindows','AllowRunningInsecureContent','PluginsEnabled','LocalStorageEnabled','HyperlinkAuditingEnabled','DnsPrefetchEnabled','NavigateOnDrop'):
   option=getattr(QWebEngineSettings.WebAttribute,name,None)
   if option is not None:settings.setAttribute(option,False)
  self.channel=QWebChannel(self);self.api=Bridge(self,args)
  self.channel.registerObject('api',self.api);self.pg.setWebChannel(self.channel)
  self.setAcceptDrops(True);self.install()
  self.setZoomFactor(max(.8,min(1.5,float(readjson(PREFS,{}).get('zoom',1)))))
  self.setUrl(QUrl.fromLocalFile(str(APP/'index.html')))
 def install(self):QApplication.instance().installEventFilter(self.api)
 def closeEvent(self,ev):
  if self.api.localtools.busy or self.api.localtools.capturing:
   ev.ignore();return
  if self.api.interactive.scan is not None and self.api.interactive.scan.property('actualScan'):
   ev.ignore();QMessageBox.information(self,'正在扫描','请等本次扫描保存后再关闭。');return
  if self.api.ocr.writer:
   ev.ignore();QMessageBox.information(self,'正在另存校对稿','请等校对 PDF 保存完成后再关闭。');return
  if getattr(self.api,'editing',False):
   resp=QMessageBox.question(self,'退出 PDF工具','正在编辑的内容尚未保存。要放弃编辑并退出吗？',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)
   if resp!=QMessageBox.Yes:ev.ignore();return
  paused=[j for j in listing() if j['state']=='paused']
  if self.api.watch or paused:
   resp=QMessageBox.question(self,'退出 PDF工具','关闭会结束本窗口的文件夹自动处理。已提交的任务会在后台继续，暂停的任务可再次打开软件恢复。确认退出？',QMessageBox.Yes|QMessageBox.No,QMessageBox.No)
   if resp!=QMessageBox.Yes:ev.ignore();return
  self.api.interactive.stop()
  self.setCaptureKey(False)
  super().closeEvent(ev)
def run():
 import ctypes
 ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Local.PDFTools.Desktop.v1')
 QApplication.setApplicationName('PDF工具')
 app=QApplication([sys.argv[0]]);app.setOrganizationName('PDF工具')
 QLocale.setDefault(QLocale(QLocale.Chinese,QLocale.China))
 w=Window(sys.argv[1:]);w.show()
 return app.exec()
if __name__=='__main__':
 try:sys.exit(run())
 except Exception as ex:fail(ex)
