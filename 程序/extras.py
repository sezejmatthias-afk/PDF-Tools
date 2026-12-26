from core import *
import zipfile
def whispermodel(large=False):
 root=Path(os.environ.get('HF_HOME',Path.home()/'.cache'/'huggingface'))/'hub'
 for which in (['large-v3-turbo'] if large else ['small','large-v3-turbo']):
  for folder in root.glob('models--*--faster-whisper-'+which+'/snapshots/*'):
   if all((folder/name).is_file() for name in ('model.bin','config.json','tokenizer.json')):return folder
 return None
_whisper={}
def seconds(t):
 val=round(t*1000);return '%02d:%02d:%02d,%03d'%(val//3600000,val//60000%60,val//1000%60,val%1000)
def transcribe(c):
 os.environ['HF_HUB_OFFLINE']='1'
 path=whispermodel(c.o['model'].startswith('精细'))
 if path is None:raise ValueError('未找到本地 Whisper 模型，请在设置中查看组件状态。')
 c.check('加载本机语音模型')
 from faster_whisper import WhisperModel
 if c.o['vad']:
  from faster_whisper.utils import get_assets_path
  if not (Path(get_assets_path())/'silero_vad_v6.onnx').is_file():
   raise ValueError('此安装未附带语音活动检测模型，请取消「过滤静音片段」后再试。')
 if path not in _whisper:_whisper[path]=WhisperModel(str(path),device='cpu',compute_type='int8',cpu_threads=4,local_files_only=True)
 from media import ff
 audio=c.dir/'sound.wav'
 ff(c,['-map','0:a:0','-ac','1','-ar','16000',audio])
 lang={'中文':'zh','英文':'en'}.get(c.o['lang'])
 import numpy as np,wave
 with wave.open(str(audio),'rb') as wf:samples=np.frombuffer(wf.readframes(wf.getnframes()),dtype='<i2').astype('float32')/32768
 segs,info=_whisper[path].transcribe(samples,language=lang,beam_size=3,initial_prompt='以下是简体中文普通话的转写。' if lang=='zh' else None,vad_filter=c.o['vad'])
 txt=[];srt=[]
 for item in segs:
  c.check(f'转写至 {round(item.end)} / {round(info.duration)} 秒')
  t=item.text.strip()
  if t:txt.append(t);srt.append(f'{len(txt)}\n{seconds(item.start)} --> {seconds(item.end)}\n{t}\n')
 if not srt:raise ValueError('未检测到可用人声。短录音可关闭静音过滤再试。')
 c.dst.mkdir()
 (c.dst/'字幕.srt').write_text('\n'.join(srt),encoding='utf-8-sig')
 (c.dst/'字幕.vtt').write_text('WEBVTT\n\n'+'\n'.join(x.split('\n',1)[1].replace(',','.',2) for x in srt),encoding='utf-8')
 (c.dst/'文字稿.txt').write_text('\n'.join(txt),encoding='utf-8-sig')
 c.note('自动转写，请对照录音复核人名、数字和时间码。')
def apple(c):
 with zipfile.ZipFile(c.f) as z:
  items=sorted([x for x in z.infolist() if x.filename.lower() in ['quicklook/preview.pdf','preview.jpg','preview.jpeg','preview.png'] or (x.filename.lower().startswith('data/') and suffix(Path(x.filename)) in ['jpg','jpeg','png','heic','tiff','pdf'] and c.o['parts'])],key=lambda x:x.filename)
  if not items:raise ValueError('此文件未包含可读取的预览或图片。请从原应用另存为 PDF。')
  if sum(i.file_size for i in items)>1024**3:raise ValueError('内嵌预览和图片共超过 1 GB。')
  c.dst.mkdir()
  for i,x in enumerate(items):
   c.check()
   p=c.dst/(f'{i+1:03}_'+fname(Path(x.filename).stem)+'.'+suffix(Path(x.filename)))
   with z.open(x) as src,p.open('xb') as out:shutil.copyfileobj(src,out)
  c.note('仅提取文件中已有的预览或图片，可能只有首页。')
