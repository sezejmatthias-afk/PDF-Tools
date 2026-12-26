"""PDF工具 命令接口 / JSON UTF-8"""
import argparse
from service import *
def readreq(path):
 raw=(sys.stdin.buffer.read() if path=='-' else safe_local(path).read_bytes()).decode('utf-8-sig')
 req=json.loads(raw)
 if path!='-' and isinstance(req,dict) and req.get('id') in S:
  if any(q['t']=='password' and req.get('options',{}).get(q['k']) for q in S[req['id']]['opts']):raise ValueError('含敏感参数的请求请用标准输入传递，不要保存到请求文件中。')
 return req
def cli():
 parser=argparse.ArgumentParser(description='PDF工具 · 输出 UTF-8 JSON。预览和执行读取标准输入或 --request 文件。')
 parser.add_argument('action',choices='list match describe doctor preview run start open review status history pause resume stop retry'.split())
 parser.add_argument('value',nargs='?',default='')
 parser.add_argument('--request','-r',default='-')
 a=parser.parse_args();act=a.action;v=a.value
 if act=='list':return [dict(id=k,name=t['n'],group=CATS[t['cat']]['n'],description=t['tag'],desktop=t['desktop']) for k,t in S.items() if not v or v.lower() in (k+t['n']+t['tag']+t['k']+CATS[t['cat']]['n']).lower()]
 if act=='match':
  norm=lambda s:re.sub(r'[\s\-、/]+','',s).casefold().replace('jpeg','jpg').replace('→','转')
  q=norm(v)
  rows=[dict(id=id,name=t['n'],desktop=t['desktop'],original=r['n'],source=r['brand'],options=r['op'],action=r['action'],note=r['desc']) for id,t in S.items() for r in t.get('aliases',[]) if q in norm(r['brand']+r['n']+('OfficeBox' if r['brand']=='万彩办公大师' else '')) or q in norm(t['n'])]
  return sorted(rows,key=lambda r:(norm(r['original'])!=q,r['source'],r['id']))
 if act=='describe':return S[v]|dict(pdf24=ROUTES.get(v,{}))
 if act=='doctor':return dict(components=components(),root=str(ROOT),data=str(DATA),tools=len(S),fileTools=sum(not d['desktop'] for d in S.values()))
 if act=='status':return current(v)
 if act=='history':return listing()
 if act in ('pause','resume','stop'):control(v,act);return dict(key=v,requested=act)
 if act=='retry':return retry_data(v)
 if act=='review':
  j=current(v)
  if j['id']!='ocr' or not j['done']:raise ValueError('请选择已有识别结果的 OCR 任务。')
  subprocess.Popen([str(ROOT/'PDF工具.exe'),'--review',v],cwd=ROOT)
  return dict(key=v,opened=True)
 if act=='open' and v:
  current(v);subprocess.Popen([str(ROOT/'PDF工具.exe'),'--task',v],cwd=ROOT);return dict(key=v)
 req=readreq(a.request);j,o=make(req,'Codex')
 if act=='preview':return j
 if act=='open':
  if o.get('payload'):raise ValueError('编辑内容不保存至草稿。请用 desktop 进入编辑区，或用标准输入直接提交。')
  key=j['key']
  writejson(DATA/'drafts'/(key+'.json'),dict(id=j['id'],files=j['paths'],options=j['opt'],out=j['base'],title=j['title']))
  subprocess.Popen([str(ROOT/'PDF工具.exe'),'--draft',key],cwd=ROOT);return dict(draft=key)
 proc=launch(j,o)
 if act=='start':return dict(key=j['key'],state='running',dir=j['dir'])
 proc.wait();return current(j['key'])
if __name__=='__main__':
 try:
  result=cli()
  ok=not (isinstance(result,dict) and result.get('state') in ['interrupted','failed','partial','stopped'])
  obj=dict(ok=ok,data=result);code=0 if ok else 2
 except Exception as exc:obj=dict(ok=False,error=errtext(exc));code=1
 sys.stdout.buffer.write((json.dumps(obj,ensure_ascii=False)+'\n').encode('utf-8'));sys.exit(code)
