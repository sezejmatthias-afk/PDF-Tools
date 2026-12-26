"""Create an isolated CPython runtime from the official embed ZIP and verified wheel records."""
import base64
import hashlib
import importlib.metadata as meta
from pathlib import Path, PurePosixPath
import re
import shutil
import sys
import zipfile

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / '.venv/Lib/site-packages'
EMBED_SHA256 = '4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3'
QT = set('Core Gui Widgets Network PrintSupport Xml Svg OpenGL OpenGLWidgets Multimedia MultimediaWidgets Qml QmlModels QmlMeta QmlWorkerScript Quick QuickWidgets QuickControls2 QuickTemplates2 Positioning WebChannel WebEngineCore WebEngineWidgets WebEngineQuick WebSockets Concurrent Sql Test'.split())
PLUGINS = set('platforms imageformats styles iconengines multimedia networkinformation tls'.split())
EXCLUDE = {'__pycache__', 'test', 'tests', 'demos', 'demo', 'examples', 'samples', 'test_files',
           'test_data', 'testdata', 'models', 'datasets', 'benchmarks', 'testing', 'sboms'}
WEIGHTS = {'.onnx','.pt','.pth.tar','.ckpt','.weights','.safetensors','.tflite','.traineddata',
           '.ggml','.gguf','.pdmodel','.caffemodel','.pb','.h5','.ptl','.pkl','.dcm','.dicom'}


def include(path):
    name, first, suffix = path.name, path.parts[0], path.suffix.lower()
    if path.parts[:2] in {('pydicom','examples'),('ctranslate2','models'),('tokenizers','models')} and suffix=='.py':
        return True
    if set(path.parts) & EXCLUDE or suffix in WEIGHTS | {'.pyc', '.pyo', '.pyi', '.pdb', '.lib', '.obj', '.exp', '.a', '.bak', '.log'}:
        return False
    if name in {'INSTALLER','REQUESTED','direct_url.json','RECORD'}:
        return False
    if suffix=='.bin' and path.as_posix()!='PySide6/resources/v8_context_snapshot.bin':
        return False
    if first.endswith('.dist-info'):
        return True
    if first == 'PySide6':
        if len(path.parts)==2:
            if name.startswith('Qt6') and suffix=='.dll':
                return path.stem[3:] in QT
            if suffix=='.pyd':
                return path.stem[2:] in QT
            return suffix in {'.dll','.py'} or name=='QtWebEngineProcess.exe'
        group=path.parts[1]
        if group=='plugins':
            return path.parts[2] in PLUGINS and suffix=='.dll'
        if group=='translations':
            return name in {'zh-CN.pak','zh-TW.pak','en-US.pak','qtbase_zh_CN.qm','qt_zh_CN.qm','qtmultimedia_zh_CN.qm'}
        if group=='resources':
            return '.debug.' not in name
        return group in {'support','_support'}
    if first in {'pydicom','win32com','win32','pythonwin','win32comext'} and suffix in {'.zip','.dat','.doc','.docx','.xls','.pdf','.bmp','.txt.gz','.gz','.html','.vbs','.wav','.rtf','.xml','.chm'}:
        return False
    if first=='cv2' and (name.startswith('opencv_videoio_ffmpeg') or 'data' in path.parts):
        return False
    if first=='onnxruntime' and len(path.parts)>1 and path.parts[1] in {'tools','quantization','transformers','backend'}:
        return False
    if first=='babel' and path.parent.name=='locale-data':
        return name.startswith(('zh','en','root'))
    if suffix=='.exe':
        return first=='imageio_ffmpeg' and name.startswith('ffmpeg-')
    return True


def assemble(out, embed):
    if hashlib.sha256(embed.read_bytes()).hexdigest()!=EMBED_SHA256:
        raise SystemExit('Unexpected CPython embed SHA-256')
    dest=out/'runtime'
    dest.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(embed) as package:
        for entry in package.namelist():
            if Path(entry).name!=entry:
                raise RuntimeError(entry)
        package.extractall(dest)
    (dest/'python312._pth').write_text('python312.zip\n.\nLib/site-packages\nimport site\n',encoding='ascii')
    shutil.copyfile(HERE/'sitecustomize.py',dest/'sitecustomize.py')
    packages=dest/'Lib/site-packages'
    expected=set((HERE/'versions.txt').read_text('utf8').splitlines())
    found=set()
    for dist in meta.distributions(path=[str(SOURCE)]):
        label=dist.name+'=='+dist.version
        if label not in expected:
            continue
        found.add(label)
        for record in dist.files or []:
            rel=PurePosixPath(record.as_posix())
            if '..' in rel.parts or rel.is_absolute() or not include(rel):
                continue
            path=Path(record.locate())
            if not path.resolve().is_relative_to(SOURCE.resolve()) or path.is_symlink():
                raise ValueError(rel)
            if not record.hash or record.hash.mode!='sha256':
                raise RuntimeError('Unverified input: '+str(rel))
            with path.open('rb') as file:
                digest=hashlib.file_digest(file,'sha256').digest()
            if base64.urlsafe_b64encode(digest).decode().rstrip('=')!=record.hash.value:
                # Both OpenCV packages write cv2. Use the record that matches the final file.
                if rel.parts[0]=='cv2':
                    continue
                raise ValueError(f'Wheel content mismatch: {rel}')
            target=packages/rel
            target.parent.mkdir(parents=True,exist_ok=True)
            if not target.exists():
                shutil.copyfile(path,target)
    if expected!=found:
        raise RuntimeError(sorted(expected-found))
    for pattern in ('msvcp140*.dll','concrt140.dll','vcruntime140*.dll','vcomp140.dll'):
        for f in (packages/'PySide6').glob(pattern):
            shutil.copyfile(f,dest/f.name)
    assert (packages/'cv2/cv2.pyd').is_file()
    assert (packages/'PySide6/QtWebEngineProcess.exe').is_file()
    print('Prepared',len(found),'packages. Model files excluded.')


if __name__=='__main__':
    assemble(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
