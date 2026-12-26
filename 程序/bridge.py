from service import *
from PySide6.QtCore import QObject,Signal,Slot,QUrl,QEvent,QTimer,Qt
from PySide6.QtWidgets import QApplication,QFileDialog,QColorDialog,QMessageBox
from PySide6.QtGui import QClipboard
class Bridge(QObject):
 incoming=Signal(str)
 def __init__(self,window,args=None):
  super().__init__(window)
  self.win=window;self.args=args or [];self.ready=False;self.pending=None;self.workers=[];self.watch=None
  from capture import CaptureSession
  self.ocr=CaptureSession(self)
  from desktools import DeskTools
  self.localtools=DeskTools(self)
  from interact5 import Interactive
  self.interactive=Interactive(self)
  self.timer=QTimer(self);self.timer.timeout.connect(self.pulse);self.timer.start(2500)
 def eventFilter(self,ob,event):
  typ=event.type()
  if self.ready and typ in (QEvent.DragEnter,QEvent.DragMove,QEvent.Drop,QEvent.DragLeave):
   if typ==QEvent.DragLeave:self.notify(action='leave')
   elif event.mimeData().hasUrls():
    paths=[i.toLocalFile() for i in event.mimeData().urls() if i.isLocalFile()]
    if paths:
     event.setDropAction(Qt.CopyAction);event.accept()
     if typ==QEvent.DragEnter:self.notify(action='over')
     if typ==QEvent.Drop:self.notify(action='add',files=paths)
     return True
  return False
 def notify(self,**d):self.incoming.emit(json.dumps(d,ensure_ascii=False))
 def pulse(self):
  self.workers=[p for p in self.workers if p.poll() is None]
  if not self.watch:return
  try:
   w=self.watch
   now=self.scan()
   w['done'].intersection_update(now.items())
   stable=[p for p,s in now.items() if w['last'].get(p)==s and (p,s) not in w['done']]
   w['last']=now
   if stable and not self.workers:
    j,o=make(dict(id=w['id'],files=stable,out=w['out']),'自动处理')
    self.workers.append(launch(j,o));w['done'].update((p,now[p]) for p in stable)
    self.notify(action='auto',text='已接收 '+str(len(stable))+' 份新文件，进度见任务记录。')
  except Exception as ex:
   self.watch=None;self.notify(action='auto',text='自动处理已关闭。'+errtext(ex))
 def scan(self):
  w=self.watch;result={}
  for f in Path(w['dir']).iterdir():
   if not f.name.startswith(('.','~')) and not f.is_symlink() and f.is_file() and ('*' in S[w['id']]['types'] or suffix(f) in S[w['id']]['types']):
    stat=f.stat()
    if stat.st_size:result[str(f)]=(stat.st_size,stat.st_mtime_ns)
  return result
 def browse(self,d,folder=False):
  if folder:return QFileDialog.getExistingDirectory(self.win,'选择文件夹',d.get('dir',''))
  kinds=S.get(d.get('id'),{}).get('types',['*'])
  filt='所有文件 (*)' if not kinds or '*' in kinds else '支持的文件 ('+' '.join('*.'+i for i in kinds)+');;所有文件 (*)'
  return QFileDialog.getOpenFileNames(self.win,'选择本机文件','',filt)[0]
 def initial(self):
  args=self.args;self.args=[];self.ready=True
  result=dict(jobs=listing(),prefs=readjson(PREFS,{}),comp=components(),root=str(PROFILE))
  if result['prefs'].get('captureKey') and not self.win.setCaptureKey(result['prefs']['captureKey']):result['keyConflict']=True
  if args[:1]==['--task'] and len(args)==2:result['key']=args[1]
  elif args[:1]==['--review'] and len(args)==2:result['review']=args[1]
  elif args[:1]==['--tool'] and len(args)>=2 and args[1] in S:result['draft']=dict(id=args[1],files=args[2:])
  elif args[:1]==['--draft'] and len(args)==2:
   statefile(args[1]);f=DATA/'drafts'/(args[1]+'.json');result['draft']=readjson(f);f.unlink(missing_ok=True)
  elif args:result['files']=args
  return result
 def native(self,id):
  sysdir=Path(os.environ['SystemRoot'])/'System32'
  if id=='pick':
   col=QColorDialog.getColor(parent=self.win,title='选择颜色或拾取屏幕颜色')
   if col.isValid():
    value=col.name().upper();QApplication.clipboard().setText(value);return '颜色值已复制 '+value
   return ''
  if id=='record':
   import ctypes
   def sendkeys():
    keys=[0x5b,0x10,0x52]
    for k in keys:ctypes.windll.user32.keybd_event(k,0,0,0)
    for k in reversed(keys):ctypes.windll.user32.keybd_event(k,0,2,0)
   self.win.showMinimized();QTimer.singleShot(400,sendkeys)
  elif id=='snap':self.win.showMinimized();QTimer.singleShot(350,lambda:os.startfile('ms-screenclip:'))
  elif id=='virtual':os.startfile('ms-settings:printers')
  elif id=='mic':subprocess.Popen([str(Path(os.environ['WINDIR'])/'explorer.exe'),r'shell:AppsFolder\Microsoft.WindowsSoundRecorder_8wekyb3d8bbwe!App'])
  elif id=='umi':os.startfile(str(BIN/'Umi-OCR'/'Umi-OCR.exe'),cwd=str(BIN/'Umi-OCR'))
  elif id in ('calc','device','chalk'):os.startfile(str(sysdir/{'calc':'calc.exe','device':'wiaacmgr.exe','chalk':'Magnify.exe'}[id]))
  else:raise ValueError('无法启动。')
  return ''
 def process(self,d):
  act=d['action'];id=d.get('id','');key=d.get('key','')
  if act=='initial':return self.initial()
  if act=='look5':
   from look5 import inspect_result
   return inspect_result(d,self)
  if act=='film':return self.interactive.play(d)
  if act=='wia5':return self.interactive.scanner(d)
  if act=='marks':
   from placed import list_images
   return list_images(d)
  if act in ('grab4','calc4','canvas4','open4'):return self.localtools.handle(d)
  if act=='ocrGrab' and (self.localtools.capturing or self.localtools.busy):raise ValueError('请先结束当前录制。')
  if act.startswith('ocr'):return self.ocr.handle(act,d)
  if act=='editorState':
   self.editing=bool(d['active'])
   return True
  if act=='editorMeta':
   from editor import metadata
   return metadata(d['path'],d.get('password',''))
  if act=='editorPage':
   from editor import pageview
   return pageview(d)
  if act=='artwork':
   from editor import artwork
   f=QFileDialog.getOpenFileName(self.win,'选择签名或图片','','图片 (*.png *.jpg *.jpeg *.bmp *.webp)')[0]
   return artwork(f) if f else None
  if act=='paperPreview':
   from paperforms import paper_preview
   return paper_preview(d)
  if act=='guideData':
   book=readjson(APP/'guide.json')
   if not book:raise ValueError('未找到配套的图文教程，请确认程序目录完整。')
   return book
  if act=='guidePicture':
   if not re.fullmatch('[a-zA-Z][a-zA-Z0-9]{1,25}',id):raise ValueError('未登记的配图。')
   picture=ROOT/'教程配图'/(id+'.png')
   return 'data:image/png;base64,'+base64.b64encode(picture.read_bytes()).decode('ascii')
  if act=='prefs':
   pref=d['prefs']
   if not self.win.setCaptureKey(pref.get('captureKey','')) and d.get('explicit'):
    raise ValueError('该快捷键已被其他窗口或软件占用。请换一个组合，或选择关闭。')
   writejson(PREFS,{k:v for k,v in pref.items() if k in ('out','pins','history','zoom','quick','captureKey')})
   self.win.setZoomFactor(max(.8,min(1.5,float(pref.get('zoom',1)))));return True
  if act=='folder':return self.browse(d,True)
  if act=='files':return self.browse(d)
  if act=='meta':return info(d['files'],id)
  if act=='layoutplan':
   from pdfops import layoutplan
   with openpdf(safe_local(d['path']),d['options']) as doc:return layoutplan(d['options'],len(doc))
  if act=='image':return preview(d['path'],d.get('page',0),d.get('small',False),d.get('password',''))
  if act=='plan':
   self.pending=None
   j,o=make(d);self.pending=(j,o);return j
  if act=='forget':self.pending=None;return True
  if act=='start':
   if not self.pending or self.pending[0]['key']!=key:raise ValueError('请重新预览任务。')
   j,o=self.pending;self.pending=None
   self.workers.append(launch(j,o));return key
  if act=='jobs':return listing()
  if act=='status':return current(key)
  if act=='retry':return retry_data(key,d.get('all',False))
  if act=='control':return control(key,d['cmd'])
  if act=='clear':
   for file in (DATA/'tasks').glob('*.json'):
    if not re.fullmatch('[a-f0-9]{16}',file.stem):continue
    if current(file.stem)['state'] not in ['running','paused']:
     from ocrreview import clear_review
     clear_review(file.stem);file.unlink(missing_ok=True)
   return listing()
  if act=='open':
   j=current(key)
   if d.get('index') is None:p=safe_local(j['dir'])
   else:p=safe_local(j['units'][int(d['index'])]['output'])
   if not p.exists():raise ValueError('结果文件已被移走。')
   if not p.is_dir() and (suffix(p) not in 'pdf png jpg jpeg webp bmp tiff gif docx xlsx pptx txt mp3 mp4 wav flac m4a webm html'.split() or id in ['time','rename'] or j['id'] in ['time','rename']):p=p.parent
   os.startfile(str(p));return True
  if act=='proof':return proof(key,d['index'],d.get('text'))
  if act=='clipboard':
   c=QApplication.clipboard();md=c.mimeData()
   if md and md.hasUrls():return [x.toLocalFile() for x in md.urls() if x.isLocalFile()]
   im=c.image()
   if im.isNull():raise ValueError('先复制文件或截图，再按 Ctrl + V。')
   folder=DATA/'imports';folder.mkdir(exist_ok=True,parents=True);f=folder/('粘贴图片_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:4]+'.png')
   if not im.save(str(f)):raise ValueError('无法保存剪贴板图片。')
   return [str(f)]
  if act=='copy':QApplication.clipboard().setText(d['text']);return True
  if act=='native':return self.native(id)
  if act=='handoff':return handoff(id,d['verb'],d.get('files',[]))
  if act=='shortcut':
   import win32com.client
   shell=win32com.client.Dispatch('WScript.Shell')
   link=Path(shell.SpecialFolders('Desktop'))/'PDF工具.lnk'
   if link.exists():raise ValueError('桌面已有同名快捷方式，保留原有快捷方式。')
   sc=shell.CreateShortcut(str(link));sc.TargetPath=str(ROOT/'PDF工具.exe');sc.WorkingDirectory=str(ROOT);sc.IconLocation=str(ROOT/'PDF工具.exe')+',0';sc.Save()
   return str(link)
  if act=='ocrModelImport':
   from local_models import import_weights
   f=QFileDialog.getOpenFileName(self.win,'导入 RapidOCR 1.4.4 离线模型','','RapidOCR 1.4.4 (*.whl)')[0]
   if not f:return False
   try:import_weights(safe_local(f))
   except Exception as error:raise ValueError('模型导入失败，请选择原始 rapidocr_onnxruntime-1.4.4-py3-none-any.whl 文件。') from error
   return components()
  if act=='profileDir':
   PROFILE.mkdir(exist_ok=True,parents=True)
   os.startfile(str(PROFILE))
   return True
  if act in ('manual','skilldir','imports'):
   target={'manual':ROOT/'使用说明.html','skilldir':ROOT/'Codex Skill'/'pdf-tools','imports':DATA/'imports'}[act]
   if act=='imports':target.mkdir(exist_ok=True,parents=True)
   os.startfile(str(target))
   return True
  if act=='watch':
   if id=='stop':self.watch=None
   elif id:
    if id not in ['ocr','shrink','compress','pdfimg','recode','backup']:raise ValueError('此工具暂不支持自动处理。')
    folder=safe_local(d['dir']);out=safe_local(d['out']) if d.get('out') else folder/'PDF工具结果'
    if folder.resolve()==out.resolve():raise ValueError('输入和输出位置请分开。')
    self.watch=dict(id=id,dir=str(folder),out=str(out))
    try:
     now=self.scan();self.watch.update(last=now,done=set(now.items()))
    except Exception:self.watch=None;raise
   if self.watch:return {k:self.watch[k] for k in ('id','dir','out')}
   return None
  raise ValueError('操作不可用。')
 @Slot(str,result=str)
 def call(self,raw):
  try:return json.dumps(dict(ok=True,data=self.process(json.loads(raw))),ensure_ascii=False)
  except Exception as ex:return json.dumps(dict(ok=False,error=errtext(ex)),ensure_ascii=False)
