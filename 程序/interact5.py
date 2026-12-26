from core import *
from PySide6.QtCore import QObject,QProcess,QTimer,QUrl,QBuffer,QIODevice,QByteArray
class Interactive(QObject):
 def __init__(self,api):
  super().__init__(api);self.api=api;self.scan=None;self.player=None;self.lastFrame=0;self.playerKey=''
 def scanner(self,d):
  if self.scan:raise ValueError('设备正在响应，请等待。')
  if d['cmd'] not in ['list','check','scan']:raise ValueError('扫描操作无效。')
  self.scan=p=QProcess(self);p.setProgram(sys.executable);p.setArguments(['-B','-X','utf8',str(APP/'devices5.py')])
  token=d.get('token','');p.setProperty('actualScan',d['cmd']=='scan')
  def finish(*args):
   if self.scan is not p:return
   try:
    data=json.loads(bytes(p.readAllStandardOutput()))
    if data.get('file'):self.api.localtools.last=Path(data['file'])
   except Exception:data=dict(error='设备没有响应。请检查扫描仪电源、网络与驱动后重试。')
   self.scan=None;p.deleteLater()
   self.api.notify(action='wia5',token=token,cmd=d['cmd'],data=data)
  p.finished.connect(finish);p.start()
  if not p.waitForStarted(2000):self.scan=None;p.deleteLater();raise ValueError('未能启动本机扫描组件。')
  p.write(json.dumps(d).encode('utf8'));p.closeWriteChannel()
  QTimer.singleShot(200000 if d['cmd']=='scan' else 24000,lambda:p.kill() if self.scan is p else None)
  return True
 def stop(self):
  self.playerKey=''
  if self.player:
   player=self.player;self.player=None;player.stop();player.setSource(QUrl());player.deleteLater()
 def play(self,d):
  op=d['cmd']
  if op=='close':self.stop();return True
  if op=='load':
   from look5 import source
   _,file,_=source(d,self.api)
   if suffix(file) not in MEDIA.split():raise ValueError('请选择音频或视频。')
   self.stop()
   from PySide6.QtMultimedia import QMediaPlayer,QAudioOutput,QVideoSink
   self.player=p=QMediaPlayer(self);self.playerKey=key=d['token']
   self.audio=QAudioOutput(p);self.audio.setVolume(.6);p.setAudioOutput(self.audio)
   self.sink=QVideoSink(p);p.setVideoSink(self.sink)
   self.sink.videoFrameChanged.connect(self.frame)
   self.intent=False;self.recovered=False
   def on_error(*args):
    def recover():
     if p is not self.player or p.isPlaying():return
     if self.intent and not self.recovered and p.duration()>0 and p.position()==0:
      self.recovered=True;p.play()
     elif self.intent:self.api.notify(action='film5',token=key,error='本机播放器未能打开此文件，请先用音视频转码。')
    QTimer.singleShot(220,recover)
   p.errorOccurred.connect(on_error)
   p.setSource(QUrl.fromLocalFile(str(file)))
  p=self.player
  if not p or d['token']!=self.playerKey:return {}
  if op=='play':self.intent=True;p.play()
  if op=='pause':self.intent=False;p.pause()
  if op=='seek':p.setPosition(max(0,int(d['ms'])))
  if op=='volume':self.audio.setVolume(max(0,min(float(d['value']),1)))
  return dict(total=p.duration(),ms=p.position(),playing=p.isPlaying())
 def frame(self,frame):
  if not self.player or not frame.isValid() or time.monotonic()-self.lastFrame<.052:return
  self.lastFrame=time.monotonic();im=frame.toImage()
  if im.isNull():return
  if im.width()>1050:im=im.scaledToWidth(1050)
  arr=QByteArray();buf=QBuffer(arr);buf.open(QIODevice.WriteOnly);im.save(buf,'JPG',82);buf.close()
  self.api.notify(action='film5',token=self.playerKey,url='data:image/jpeg;base64,'+bytes(arr.toBase64()).decode())
