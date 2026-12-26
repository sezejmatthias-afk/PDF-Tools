"""Explicit, one-monitor region capture and a memory-only quick OCR queue."""
from core import *
from PySide6.QtCore import Qt,QRect,QPoint,QTimer,QProcess,QIODevice,QBuffer,QByteArray,QEvent,QObject
from PySide6.QtGui import QPainter,QColor,QPen,QGuiApplication,QCursor,QImage,QFont
from PySide6.QtWidgets import QWidget,QApplication
from ocrreview import get_pages,get_frame,export_data

class ScreenMask(QWidget):
 def __init__(self,owner,display):
  super().__init__(None,Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint|Qt.NoDropShadowWindowHint)
  self.owner=owner;self.display=display;self.start=None;self.box=QRect()
  self.setAttribute(Qt.WA_TranslucentBackground);self.setCursor(Qt.CrossCursor)
  self.setMouseTracking(True);self.setFocusPolicy(Qt.StrongFocus)
  self.setGeometry(display.geometry())
 def mousePressEvent(self,ev):
  if ev.button()==Qt.RightButton:self.owner.finish();return
  if ev.button()==Qt.LeftButton:
   self.start=ev.position().toPoint();self.box=QRect(self.start,self.start);self.update()
 def mouseMoveEvent(self,ev):
  if self.start is not None:
   self.box=QRect(self.start,ev.position().toPoint()).normalized().intersected(self.rect());self.update()
 def mouseReleaseEvent(self,ev):
  if self.start is None or ev.button()!=Qt.LeftButton:return
  self.mouseMoveEvent(ev)
  if min(self.box.width(),self.box.height())<5:
   self.start=None;self.box=QRect();self.update();return
  self.owner.finish(self.display,QRect(self.box))
 def keyPressEvent(self,ev):
  if ev.key()==Qt.Key_Escape:self.owner.finish()
 def paintEvent(self,ev):
  q=QPainter(self)
  q.fillRect(self.rect(),QColor(8,24,52,86))
  if self.start is None:
   rect=QRect((self.width()-402)//2,30,402,46)
   txt=getattr(self.owner,'hint','拖动框选文字区域    ·    松开识别    ·    Esc 取消')
  else:
   b=self.box
   q.setCompositionMode(QPainter.CompositionMode_Source);q.fillRect(b,QColor(255,255,255,1))
   q.setCompositionMode(QPainter.CompositionMode_SourceOver);q.setPen(QPen(QColor('#3876ff'),2));q.drawRect(b)
   rect=QRect(max(0,min(b.x(),self.width()-195)),b.y()-39 if b.y()>42 else min(b.bottom()+6,self.height()-35),192,32)
   txt=f'{b.width()} × {b.height()}    {getattr(self.owner,"verb","松开识别")}'
  q.setRenderHint(QPainter.Antialiasing);q.setPen(Qt.NoPen);q.setBrush(QColor('#17345e'));q.drawRoundedRect(rect,9,9)
  q.setPen(Qt.white);q.setFont(QFont('Microsoft YaHei UI',10));q.drawText(rect,Qt.AlignCenter,txt)
  q.end()
class CaptureSession(QObject):
 def __init__(self,bridge):
  super().__init__(bridge);self.api=bridge;self.win=bridge.win;self.windows=[]
  self.capturing=False;self.pool={};self.pending=[];self.busy='';self.proc=None;self.counter=0;self.saved=set();self.began=0
  self.writer=None;self.written=None
  self.idle=QTimer(self);self.idle.setSingleShot(True);self.idle.timeout.connect(self.stop)
  self.timeout=QTimer(self);self.timeout.setSingleShot(True);self.timeout.timeout.connect(self.stalled)
  QApplication.instance().aboutToQuit.connect(self.stop)
 def start(self,options):
  if self.capturing:return
  self.capturing=True;self.opts=options;self.wasMax=self.win.isMaximized();self.wasMini=self.win.isMinimized()
  self.began=time.monotonic();self.win.hide();QTimer.singleShot(135,self.show_masks)
 def show_masks(self):
  if not self.capturing:return
  try:
   self.windows=[ScreenMask(self,screen) for screen in QGuiApplication.screens()]
   if not self.windows:raise RuntimeError('未找到可用显示器。')
   for mask in self.windows:mask.show();mask.raise_()
   active=next((mask for mask in self.windows if mask.geometry().contains(QCursor.pos())),self.windows[0])
   active.activateWindow();active.setFocus()
   QApplication.instance().installEventFilter(self)
   QTimer.singleShot(120000,self.expire)
  except Exception as ex:self.finish(error=str(ex))
 def expire(self):
  if self.windows and time.monotonic()-self.began>=119:self.finish()
 def eventFilter(self,obj,ev):
  if self.windows and ev.type()==QEvent.KeyPress and ev.key()==Qt.Key_Escape:self.finish();return True
  return False
 def grab(self,display,rect):
  return display.grabWindow(0,rect.x(),rect.y(),rect.width(),rect.height()).toImage()
 def finish(self,display=None,rect=None,error=''):
  if not self.capturing:return
  QApplication.instance().removeEventFilter(self)
  for mask in self.windows:mask.hide();mask.deleteLater()
  self.windows=[]
  def restore():
   im=None;err=error
   try:
    if display is not None:im=self.grab(display,rect)
   except Exception as ex:err=str(ex)
   finally:
    self.capturing=False
    if self.wasMini and im is None and not err:self.win.showMinimized()
    else:
     if self.wasMax:self.win.showMaximized()
     else:self.win.showNormal()
     self.win.raise_();self.win.activateWindow();self.win.setFocus()
   if err:self.api.notify(action='ocrError',text=err)
   elif im is not None:
    try:self.add_image(im,'截图',self.opts)
    except Exception as ex:self.api.notify(action='ocrError',text=str(ex))
   else:self.api.notify(action='ocrCancel')
  QTimer.singleShot(110 if display is not None else 0,restore)
 def add_image(self,im,source,options):
  if im.isNull():raise ValueError('未能读取图片，请重新截图或粘贴图片。')
  if im.width()*im.height()>35000000:raise ValueError('图片很大，请改用批量文件识别。')
  if len(self.pool)>=50:raise ValueError('本次已加入 50 张图片，请先保存需要的内容并结束校对。')
  im.setDevicePixelRatio(1)
  arr=QByteArray();buf=QBuffer(arr);buf.open(QIODevice.WriteOnly)
  if not im.save(buf,'PNG'):raise ValueError('无法读取截图数据。')
  buf.close();png=bytes(arr)
  if sum(len(t['png']) for t in self.pool.values())+len(png)>240000000:raise ValueError('本次临时图片已较多，请先保存并结束校对。')
  self.counter+=1;sid=uuid.uuid4().hex[:14]
  record=dict(name=f'{source} {self.counter:02}',png=png,opts=options,state='waiting')
  self.pool[sid]=record
  self.api.notify(action='ocrAdded',id=sid,name=record['name'])
  self.pending.append(sid);self.run_next()
  return sid
 def run_next(self):
  if self.busy:return
  self.idle.stop()
  while self.pending and self.pending[0] not in self.pool:self.pending.pop(0)
  if not self.pending:self.idle.start(90000);return
  if self.proc is None or self.proc.state()==QProcess.NotRunning:
   self.proc=QProcess(self);p=self.proc
   p.setProgram(sys.executable);p.setArguments(['-B','-X','utf8',str(APP/'shotworker.py')])
   p.setWorkingDirectory(str(APP));p.readyReadStandardOutput.connect(lambda:self.receive(p))
   p.readyReadStandardError.connect(lambda:p.readAllStandardError())
   p.finished.connect(lambda *args:self.died(p))
   p.errorOccurred.connect(lambda code:self.died(p) if code==QProcess.FailedToStart else None)
   p.start()
  self.busy=self.pending.pop(0);rec=self.pool[self.busy];rec['state']='running'
  self.api.notify(action='ocrUpdate',id=self.busy,state='running')
  head=json.dumps(dict(size=len(rec['png']),options=rec['opts'])).encode('ascii')+b'\n'
  self.proc.write(head+rec['png']);self.timeout.start(95000)
 def receive(self,proc):
  while proc.canReadLine():
   line=bytes(proc.readLine())
   if not self.busy or proc!=self.proc or not line.startswith(b'OCR_RESULT '):continue
   try:answer=json.loads(line[11:])
   except Exception:answer=dict(error='识别结果不完整，请重新识别。')
   self.completed(answer)
 def completed(self,answer):
  self.timeout.stop();sid=self.busy;self.busy=''
  if sid in self.pool:
   state='failed' if answer.get('error') else 'done';self.pool[sid].update(answer,state=state)
   self.api.notify(action='ocrUpdate',id=sid,state=state,engine=answer.get('engine',''),error=answer.get('error',''))
  QTimer.singleShot(0,self.run_next)
 def died(self,p):
  if self.proc==p:
   self.proc=None
   if self.busy:self.completed(dict(error='识别组件意外停止，请重新识别。'))
  p.deleteLater()
 def stalled(self):
  if self.proc:self.proc.kill()
 def stop(self):
  self.idle.stop();self.timeout.stop();self.pending.clear();self.busy=''
  p=self.proc;self.proc=None
  if p:
   p.closeWriteChannel()
   if p.state()!=QProcess.NotRunning and not p.waitForFinished(1700):p.kill();p.waitForFinished(800)
 def write_pdf(self,d):
  if self.writer:raise ValueError('请等待上一份校对稿保存完成。')
  self.written=None;proc=QProcess(self);self.writer=proc
  proc.setProgram(sys.executable)
  proc.setArguments(['-B','-X','utf8',str(APP/'ocrreview.py')]);proc.setWorkingDirectory(str(APP))
  def finish(*args):
   if self.writer!=proc:return
   self.writer=None
   try:
    self.written=json.loads(bytes(proc.readAllStandardOutput()))
    if self.written.get('folder'):self.saved.add(self.written['folder'])
   except Exception:self.written={'error':'未能导出校对 PDF，请检查文件与保存目录。'}
   proc.deleteLater()
  proc.finished.connect(finish)
  proc.errorOccurred.connect(lambda code:finish() if code==QProcess.FailedToStart else None)
  proc.start();proc.write(json.dumps(d,ensure_ascii=False).encode('utf8'));proc.closeWriteChannel()
  return dict(writing=True)
 def handle(self,act,d):
  options={k:v for k,v in d.get('options',{}).items() if k in ('engine','languages','reading')}
  sid=d.get('shot')
  if act=='ocrGrab':
   self.start(options);return True
  if act=='ocrPaste':
   clip=QApplication.clipboard();mime=clip.mimeData()
   if mime and mime.hasUrls():return {'files':[x.toLocalFile() for x in mime.urls() if x.isLocalFile()]}
   self.add_image(clip.image(),'粘贴',options);return {}
  if act=='ocrRetry':
   rec=self.pool[sid]
   if rec['state'] in ('running','waiting'):return False
   rec.update(state='waiting',opts=options);self.pending.append(sid);self.run_next();return True
  if act=='ocrText':
   if sid:
    rec=self.pool[sid]
    return {k:rec[k] for k in ('pages','engine','indexed','notes') if k in rec}
   return get_pages(d['key'],d['i'])
  if act=='ocrFrame':
   if sid:return 'data:image/png;base64,'+base64.b64encode(self.pool[sid]['png']).decode('ascii')
   return get_frame(d)
  if act=='ocrSave':
   if d['kind']=='pdf' and d['entries'] and not d['entries'][0].get('shot'):return self.write_pdf(d)
   res=export_data(d,self.pool)
   if 'text' in res:QApplication.clipboard().setText(res['text']);return True
   self.saved.add(res['folder']);return res
  if act=='ocrWritten':
   if self.writer:return dict(writing=True)
   if not self.written or 'error' in self.written:raise ValueError((self.written or {}).get('error','未找到保存结果。'))
   return self.written
  if act=='ocrImage':
   QApplication.clipboard().setImage(QImage.fromData(self.pool[sid]['png']));return True
  if act=='ocrFolder':
   if d.get('folder') not in self.saved:raise ValueError('请先另存校对稿。')
   os.startfile(d['folder']);return True
  if act=='ocrLeave':
   self.pool.clear();self.pending.clear();self.counter=0;self.saved.clear()
   if self.busy:self.stop()
   return True
  raise ValueError('没有这个识别动作。')
