"""Local entry point for PDF工具."""
import os,sys,json,subprocess
from pathlib import Path
own=Path(__file__).resolve()
base=own.parents[3]
if not (base/'程序/cli.py').is_file():
 home=os.environ.get('PDFTOOLS_HOME')
 if not home or not Path(home).is_absolute():
  raise SystemExit('请将 PDFTOOLS_HOME 设为 PDF工具 项目的绝对路径。')
 base=Path(home).resolve()
python=base/'runtime/python.exe'
if not python.is_file():python=base/'.venv/Scripts/python.exe'
if not (base/'程序/cli.py').is_file() or not python.is_file():
 raise SystemExit('请检查 PDFTOOLS_HOME ，确认指向安装版的 app 目录或已运行 setup.cmd 的源码目录。')
args=sys.argv[1:]
if args[:1]==['desktop']:
 args=args[1:]
 if args and not args[0].isalnum():raise SystemExit('请输入工具 ID。')
 files=[str(Path(f).absolute()) for f in args[1:]]
 subprocess.Popen([str(base/'PDF工具.exe')]+(['--tool',args[0],*files] if args else []),cwd=base)
 print(json.dumps({'ok':True,'data':{'opened':True}}))
else:
 sys.exit(subprocess.call([str(python),'-B','-X','utf8',str(base/'程序/cli.py'),*args]))
