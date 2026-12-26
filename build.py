"""Build the local web interface, the offline guide and the Windows launcher."""
import base64
import json
import os
from pathlib import Path
import subprocess
import sys

from PySide6.QtCore import QFile, QIODevice
from PySide6.QtWebChannel import QWebChannel  # Registers the qwebchannel.js resource.

ROOT = Path(__file__).resolve().parent
APP = ROOT / '程序'
UI = ROOT / 'ui'
sys.path.insert(0, str(APP))
from more import CATS, S

CSS = ('base app dialogs advanced mobile live panel24 workspace ocr suiteui '
       'desktools look5 comfort').split()
JS = ('init live ui organize panel24 workspace edit inspect paper ocrhub ocrops '
      'guide manualhost suiteui diagram desktools look5 comfort control').split()


def read(path):
    return path.read_text(encoding='utf-8')


def js_value(data):
    return json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')


def desktop():
    channel = QFile(':/qtwebchannel/qwebchannel.js')
    if not channel.open(QIODevice.ReadOnly):
        raise RuntimeError('PySide6.QtWebChannel is missing qwebchannel.js')
    lib = bytes(channel.readAll()).decode('utf-8')
    channel.close()
    styles = '\n'.join(read(UI / f'{name}.css') for name in CSS)
    code = '\n'.join(read(UI / f'{name}.js') for name in JS)
    script = f'{lib}\n;const cats={js_value(CATS)},tools={js_value(S)};\n{code}'
    page = read(UI / 'desktop.html').replace('@@CSS@@', styles).replace('@@JS@@', script)
    (APP / 'index.html').write_text(page, encoding='utf-8', newline='\n')


def manual():
    book = json.loads(read(APP / 'guide.json'))
    names = {p['img'] for chapter in book['chapters'] for p in chapter['parts'] if p.get('img')}
    images = {}
    for name in sorted(names):
        if not name.isascii() or not name.isalnum():
            raise ValueError(f'Invalid illustration name: {name!r}')
        data = (ROOT / '教程配图' / (name + '.png')).read_bytes()
        images[name] = 'data:image/png;base64,' + base64.b64encode(data).decode('ascii')
    script = (read(UI / 'guide.js') + '\nconst pages=' + js_value(book)
              + ',images=' + js_value(images) + ';\n'
              + 'mountGuide(document.querySelector("#guide"),pages,async name=>images[name]);')
    page = read(UI / 'manual.html').replace('@@GUIDE@@', script)
    (ROOT / '使用说明.html').write_text(page, encoding='utf-8', newline='\n')
    print(f'{len(S)} tools, {len(book["chapters"])} chapters, {len(images)} illustrations')


def launcher():
    dotnet = Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Microsoft.NET'
    csc = next((p for arch in ('Framework64', 'Framework')
                if (p := dotnet / arch / 'v4.0.30319' / 'csc.exe').is_file()), None)
    if not csc:
        raise RuntimeError('找不到 .NET Framework 4.x 的 csc.exe，请检查 Windows 组件。')
    subprocess.run([str(csc), '/nologo', '/target:winexe', '/optimize+', '/codepage:65001',
                    '/win32icon:' + str(APP / 'app.ico'), '/out:' + str(ROOT / 'PDF工具.exe'),
                    str(APP / 'launcher.cs')], check=True, cwd=ROOT)


if __name__ == '__main__':
    desktop()
    manual()
    launcher()
    print('Build complete.')
