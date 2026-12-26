"""Build an approved-file list, digest manifest and exact uninstall list."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SRC = HERE.parent
stage = Path(sys.argv[1]).resolve()
work = stage.parent
assert (stage/'runtime/python.exe').is_file()
names = subprocess.check_output(['git','ls-files','-z'],cwd=SRC).decode('utf8').strip('\0').split('\0')
allow = [n for n in names if n.startswith(('程序/','教程配图/','Codex Skill/')) or
         (n.startswith('packaging/') and n.endswith('.txt')) or
         n in ('LICENSE','README.md','THIRD-PARTY.md','96项实测报告.html','使用说明.md','功能与验证.md','功能对照.md','smoke_test.py')]
for name in allow+['使用说明.html','PDF工具.exe','程序/index.html']:
    src=SRC/name
    assert src.resolve().is_relative_to(SRC) and not src.is_symlink()
    target=stage/name
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(src,target)
(stage/'PDF-Tools.version').write_bytes(b'4.1.0\n')
for text in ('NOTICE.txt','AGPL-3.0.txt'):
    (work/text).write_text((HERE/text).read_text('utf8'),encoding='utf-16')
files={}
dirs=set()
for f in sorted(stage.rglob('*')):
    name=f.relative_to(stage).as_posix()
    assert not f.is_symlink() and f.resolve().is_relative_to(stage)
    assert not (set(f.relative_to(stage).parts) & {'.git','.venv','用户数据','PDF工具结果','__pycache__','组件'})
    if not f.is_file():
        dirs.add(name)
        continue
    assert '$' not in name and '"' not in name and len(name)<183, name
    assert f.suffix.lower() not in {'.onnx','.pt','.ckpt','.weights','.safetensors','.traineddata','.gguf','.tflite','.env','.log','.key','.db','.sqlite','.dcm','.pkl','.pfx','.pem'},name
    if f.suffix.lower()=='.bin': assert name.endswith('PySide6/resources/v8_context_snapshot.bin')
    with f.open('rb') as handle:
        files[name]=hashlib.file_digest(handle,'sha256').hexdigest()
assert len({n.casefold() for n in files})==len(files)
(work/'manifest.json').write_text(json.dumps({'file_count':len(files),'files':files},ensure_ascii=False,indent=2),encoding='utf-8')
with (work/'owned.nsh').open('w',encoding='utf-8-sig',newline='\n') as out:
    out.write('!macro CleanFiles SLOT\n')
    for name in files:
        out.write('  Delete "$INSTDIR\\${SLOT}\\'+name.replace('/','\\')+'"\n')
    for name in sorted(dirs,reverse=True):
        out.write('  RMDir "$INSTDIR\\${SLOT}\\'+name.replace('/','\\')+'"\n')
    out.write('  RMDir "$INSTDIR\\${SLOT}"\n!macroend\n')
print('Validated',len(files),'files. Longest relative path:',max(map(len,files)))
