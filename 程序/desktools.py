"""Explicit, local screen tools. Capture only runs after the user's command."""
from capture import *
from PySide6.QtWidgets import QLabel,QHBoxLayout,QPushButton
from PySide6.QtCore import QProcess,QFile
import ast,operator,math
def calculate(expr):
 if not expr or len(expr)>180:raise ValueError('请填写不超过 180 个字符的算式。')
 ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.Mod:operator.mod,ast.Pow:math.pow}
 funcs={k:getattr(math,k) for k in ('sqrt','log','log10','sin','cos','tan','exp','floor','ceil')}
 funcs['abs']=abs
 def ev(x):
  if isinstance(x,ast.Constant) and type(x.value) in (int,float):return float(x.value)
  if isinstance(x,ast.Name):return {'pi':math.pi,'e':math.e}[x.id]
  if isinstance(x,ast.BinOp):return ops[type(x.op)](ev(x.left),ev(x.right))
  if isinstance(x,ast.UnaryOp) and type(x.op) in (ast.USub,ast.UAdd):return (-1 if type(x.op)==ast.USub else 1)*ev(x.operand)
  if isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and len(x.args)==1 and not x.keywords:return funcs[x.func.id](ev(x.args[0]))
  raise ValueError()
 try:
  tree=ast.parse(expr.strip().replace('×','*').replace('÷','/').replace('^','**'),'','eval')
  val=ev(tree.body)
  if not math.isfinite(val):raise ValueError()
  return format(val,'.13g')
 except Exception:raise ValueError('请检查括号、运算符和数值范围。')
def png_data(im):
 if im.isNull() or im.width()*im.height()>35000000:raise ValueError('图片无效或尺寸过大。')
 arr=QByteArray();buf=QBuffer(arr);buf.open(QIODevice.WriteOnly);im.save(buf,'PNG');buf.close()
 return 'data:image/png;base64,'+bytes(arr.toBase64()).decode()
class DeskTools(QObject):
 start=CaptureSession.start
 show_masks=CaptureSession.show_masks
 eventFilter=CaptureSession.eventFilter
 expire=CaptureSession.expire
 grab=CaptureSession.grab
 def __init__(self,api):
  super().__init__(api);self.api=api;self.win=api.win;self.windows=[];self.capturing=False;self.last=None
  self.hud=self.proc=self.mic=self.audioFile=self.source=self.tmp=None
  self.timer=QTimer(self);self.timer.setTimerType(Qt.PreciseTimer);self.timer.timeout.connect(self.tick)
  self.running=self.paused=self.busy=False;self.sound=None
  QApplication.instance().aboutToQuit.connect(self.cleanup)
 def handle(self,d):
  act=d['action']
  if act=='calc4':return calculate(d['expr'])
  if act=='open4':
   if not self.last or not self.last.is_file():raise ValueError('结果已移动。')
   os.startfile(str(self.last.parent));return True
  if self.busy or self.capturing or self.api.ocr.capturing:raise ValueError('请先完成当前录制或截图。')
  if act=='canvas4':
   src=d['png'].split(',',1)[1]
   if len(src)>95000000:raise ValueError('图片过大，请缩小选区。')
   im=QImage.fromData(base64.b64decode(src,validate=True),'PNG')
   if im.isNull():raise ValueError('没有可用图像。')
   if d['mode']=='ocr':self.api.ocr.add_image(im,'标注',d.get('options',{}));return True
   if d['mode']=='copy':QApplication.clipboard().setImage(im);return True
   self.dest(d,'标注','png')
   if not im.save(str(self.output),'PNG'):raise ValueError('保存失败，请检查输出位置。')
   self.last=self.output;return str(self.last)
  if act=='grab4':
   self.kind=d.get('kind')
   if self.kind not in ('mp4','gif','wav','board','zoom','color'):raise ValueError('请选择工具。')
   self.audio=self.kind=='wav' or (self.kind=='mp4' and bool(d.get('audio')))
   self.isMovie=self.kind in ('gif','mp4','wav')
   if self.isMovie:
    if not FF or not FF.exists():raise ValueError('缺少本地录制组件。')
    self.dest(d,'录音' if self.kind=='wav' else '录屏',self.kind)
   self.hint='拖动框选录制区域    ·    松开开始    ·    Esc 取消' if self.isMovie else '拖动框选画面    ·    松开返回编辑    ·    Esc 取消'
   self.verb='松开录制' if self.isMovie else '松开截取'
   if self.kind=='wav':
    self.wasMax=self.win.isMaximized();self.win.hide();self.display=QGuiApplication.primaryScreen();self.rect=QRect()
    self.begin()
   else:self.start({'pointer':bool(d.get('pointer',True))})
   return True
  raise ValueError('未知桌面操作。')
 def dest(self,d,name,ext):
  folder=safe_local(d['out']) if d.get('out') else PROFILE/'PDF工具结果'
  folder.mkdir(exist_ok=True,parents=True)
  self.output=unique(folder/(name+datetime.datetime.now().strftime('_%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:4]+'.'+ext))
 def restore(self,**kw):
  self.capturing=False;self.busy=False
  if self.wasMax:self.win.showMaximized()
  else:self.win.showNormal()
  self.win.raise_();self.win.activateWindow();self.win.setFocus()
  self.api.notify(action='desk4',kind=self.kind,**kw)
 def finish(self,display=None,rect=None,error=''):
  if not self.capturing:return
  QApplication.instance().removeEventFilter(self)
  for m in self.windows:m.hide();m.deleteLater()
  self.windows=[]
  if display is None:self.restore(error=error,cancel=True);return
  self.display=display;self.rect=rect
  QTimer.singleShot(140,self.after_mask)
 def after_mask(self):
  if self.isMovie:self.begin();return
  try:
   im=self.grab(self.display,self.rect);self.restore(png=png_data(im))
  except Exception as ex:self.restore(error=str(ex))
 def command(self,args,callback):
  p=QProcess(self);self.proc=p
  p.setProgram(str(FF));p.setArguments(['-nostdin','-y','-hide_banner','-v','error']+[str(a) for a in args])
  p.finished.connect(lambda code,status:callback(code) if self.proc is p else None)
  p.start()
  if not p.waitForStarted(4000):raise ValueError('无法启动本地编码器。')
 def record_audio(self):
  from PySide6.QtMultimedia import QAudioSource,QAudioFormat,QMediaDevices
  dev=QMediaDevices.defaultAudioInput()
  if dev.isNull():raise ValueError('未找到默认麦克风，请连接设备并检查 Windows 麦克风权限。')
  fmt=dev.preferredFormat();f=QAudioFormat.SampleFormat
  fmtkey={f.Float:'f32le',f.Int32:'s32le',f.Int16:'s16le',f.UInt8:'u8'}.get(fmt.sampleFormat())
  if not fmtkey:raise ValueError('不支持当前麦克风的采样格式。')
  self.sound=self.stage/'voice.raw'
  self.sound_args=['-f',fmtkey,'-ar',fmt.sampleRate(),'-ac',fmt.channelCount(),'-i',self.sound]
  self.audioFile=QFile(str(self.sound))
  if not self.audioFile.open(QIODevice.WriteOnly):raise ValueError('无法写入录音临时文件。')
  self.mic=QAudioSource(dev,fmt,self);self.mic.start(self.audioFile)
  if self.mic.error().value:raise ValueError('麦克风不可用，请检查设备和权限。')
 def begin(self):
  self.capturing=False;self.busy=True;self.paused=False;self.finished=False;self.frames=0;self.err=''
  try:
   self.tmp=tempfile.TemporaryDirectory(prefix='.record-',dir=self.output.parent,ignore_cleanup_errors=True)
   self.stage=Path(self.tmp.name);self.sound=None;self.sound_args=[]
   self.fps=10 if self.kind=='gif' else 15
   self.rendered=self.stage/('capture.'+self.kind)
   if self.kind!='wav':
    self.first=self.grab(self.display,self.rect)
    if self.first.isNull():raise ValueError('没有取到画面，请重新选择。')
    scale=min(1,(960 if self.kind=='gif' else 2560)/max(self.first.width(),self.first.height()))
    self.W=max(2,int(self.first.width()*scale)//2*2);self.H=max(2,int(self.first.height()*scale)//2*2)
    opts=['-vf','split[s0][s1];[s0]palettegen=stats_mode=single[p];[s1][p]paletteuse=new=1','-loop','0'] if self.kind=='gif' else ['-c:v','libx264','-pix_fmt','yuv420p','-preset','veryfast','-crf','19','-threads','3','-movflags','+faststart']
    self.command(['-f','rawvideo','-pix_fmt','bgra','-s',f'{self.W}x{self.H}','-r',self.fps,'-i','pipe:0',*opts,self.rendered],self.encoded)
   if self.audio:self.record_audio()
   self.startTime=time.monotonic();self.running=True;self.make_hud();self.timer.start(30);self.tick()
  except Exception as ex:self.fail(str(ex))
 def make_hud(self):
  self.hud=QWidget(None,Qt.Tool|Qt.FramelessWindowHint|Qt.WindowStaysOnTopHint)
  self.hud.setObjectName('toolsRecord');self.hud.setWindowTitle('PDF工具 · 录制')
  self.hud.setStyleSheet('#toolsRecord{background:#172a47} QLabel,QPushButton{font:14px "Microsoft YaHei";color:white;padding:5px 10px} QPushButton{border:0;background:#304866;border-radius:5px} QPushButton:hover{background:#2563da} QPushButton#finish{background:#d84457}')
  box=QHBoxLayout(self.hud);box.setContentsMargins(9,7,9,7);self.elapsed=QLabel('●  MP4 + 话筒  00:00');box.addWidget(self.elapsed)
  self.pause=QPushButton('暂停');self.pause.clicked.connect(self.toggle);box.addWidget(self.pause)
  end=QPushButton('停止并保存');end.setObjectName('finish');end.clicked.connect(self.end);box.addWidget(end)
  self.hud.adjustSize();screen=self.display.availableGeometry();pos=self.display.geometry().topLeft()
  x=min(max(screen.left(),pos.x()+self.rect.x()),screen.right()-self.hud.width())
  y=pos.y()+self.rect.y()-self.hud.height()-6
  if y<screen.top():y=min(screen.bottom()-self.hud.height()-8,pos.y()+self.rect.bottom()+6)
  if self.kind=='wav':x=screen.center().x()-self.hud.width()//2;y=screen.top()+40
  self.hud.move(x,y);self.hud.show();self.hud.raise_()
  try:
   import ctypes
   ctypes.windll.user32.SetWindowDisplayAffinity(ctypes.c_void_p(int(self.hud.winId())),0x11)
  except Exception:pass
 def toggle(self):
  if not self.running:return
  if self.paused:
   self.startTime+=time.monotonic()-self.frozen;self.pause.setText('暂停')
   if self.mic:self.mic.resume()
  else:
   self.frozen=time.monotonic();self.pause.setText('继续')
   if self.mic:self.mic.suspend()
  self.paused=not self.paused
 def tick(self):
  if not self.running:return
  if not self.hud.isVisible():self.end();return
  if self.paused:return
  try:
   seconds=time.monotonic()-self.startTime
   title=self.kind.upper()+(' + 话筒' if self.audio and self.kind=='mp4' else '')
   self.elapsed.setText(f'●  {title}  {int(seconds)//60:02}:{int(seconds)%60:02}')
   if self.kind!='wav' and self.frames<=seconds*self.fps and self.proc.bytesToWrite()<self.W*self.H*12:
    im=self.first if self.frames==0 else self.grab(self.display,self.rect)
    if im.isNull():raise ValueError('屏幕已断开。')
    im=im.scaled(self.W,self.H,Qt.IgnoreAspectRatio,Qt.SmoothTransformation).convertToFormat(QImage.Format_ARGB32)
    im.setDevicePixelRatio(1)
    cursor=QCursor.pos()-self.display.geometry().topLeft()-self.rect.topLeft()
    if self.opts.get('pointer',True) and 0<=cursor.x()<self.rect.width() and 0<=cursor.y()<self.rect.height():
     q=QPainter(im);q.setPen(QPen(QColor('white'),2));q.setBrush(QColor(30,90,238,190));q.setRenderHint(QPainter.Antialiasing);q.drawEllipse(QPoint(int(cursor.x()*self.W/self.rect.width()),int(cursor.y()*self.H/self.rect.height())),6,6);q.end()
    buf=im.constBits().tobytes()
    for i in range(min(3,int(seconds*self.fps)+1-self.frames)):
     if self.proc.write(buf)<0:raise ValueError('写入画面失败。')
     self.frames+=1
   if int(seconds)%5==0 and shutil.disk_usage(self.stage).free<200000000:self.end()
  except Exception as ex:self.fail(str(ex))
 def stop_audio(self):
  if self.mic:self.mic.stop();self.mic.deleteLater();self.mic=None
  if self.audioFile:self.audioFile.close();self.audioFile=None
 def end(self):
  if not self.running:return
  self.running=False;self.timer.stop();self.stop_audio()
  self.hud.hide()
  if self.kind=='wav':self.encoded(0)
  else:self.proc.closeWriteChannel()
 def encoded(self,code):
  if self.running or code:return self.fail('未能完成录制，请检查存储空间或缩小录制区域。')
  try:
   if self.sound and self.sound.stat().st_size>0:
    if self.proc:self.proc.deleteLater();self.proc=None
    self.ready=self.stage/('done.'+self.kind)
    cmd=[*self.sound_args,'-c:a','pcm_s16le'] if self.kind=='wav' else ['-i',self.rendered,*self.sound_args,'-c:v','copy','-c:a','aac','-movflags','+faststart']
    self.command([*cmd,self.ready],self.commit)
   elif self.kind=='wav':self.fail('没有收到麦克风声音数据，请检查输入设备。')
   else:
    if self.audio:self.err='麦克风没有返回数据，已经保存无声视频。'
    self.ready=self.rendered;self.commit(0)
  except Exception as ex:self.fail(str(ex))
 def commit(self,code):
  try:
   import av
   if code and self.kind=='mp4' and self.rendered.is_file():self.ready=self.rendered;self.err='音轨合并失败，已保留无声视频。';code=0
   if code or not self.ready.is_file():raise ValueError('编码未完成，请重试。')
   with av.open(str(self.ready)) as stream:
    if next(stream.decode(),None) is None:raise ValueError('录制结果无法读取。')
   self.output=unique(self.output);self.ready.rename(self.output);self.last=self.output
   self.cleanup();self.restore(file=str(self.output),msg=self.err)
  except Exception as ex:self.fail(str(ex))
 def fail(self,err):
  self.cleanup();self.restore(error=err)
 def cleanup(self):
  self.running=False;self.timer.stop();self.stop_audio()
  if self.proc:
   p=self.proc;self.proc=None
   if p.state()!=QProcess.NotRunning:p.kill();p.waitForFinished(1500)
   p.deleteLater()
  if self.hud:self.hud.hide();self.hud.deleteLater();self.hud=None
  if self.tmp:self.tmp.cleanup();self.tmp=None
  self.first=None
