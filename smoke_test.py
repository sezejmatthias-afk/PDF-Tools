"""Exercise the installed Skill and PDF engine using only temporary sample files."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import pymupdf

ROOT = Path(__file__).resolve().parent
SKILL = ROOT / 'Codex Skill' / 'pdf-tools' / 'scripts' / 'pdf_tools.py'


def main(work):
    env = dict(os.environ, PDFTOOLS_DATA=str(work / 'data'), PYTHONUTF8='1')

    def call(*args, request=None):
        result = subprocess.run(
            [sys.executable, '-B', '-X', 'utf8', str(SKILL), *args], cwd=work, env=env,
            input=json.dumps(request, ensure_ascii=False), encoding='utf-8',
            capture_output=True, timeout=120)
        if result.returncode:
            raise RuntimeError(result.stdout or result.stderr)
        reply = json.loads(result.stdout)
        assert reply['ok'], reply
        return reply['data']

    info = call('doctor')
    tools = call('list')
    assert info['tools'] == len(tools) == 96 and info['fileTools'] == 88
    assert Path(info['root']).resolve() == ROOT and Path(info['data']).resolve() == work / 'data'
    book = json.loads((ROOT / '程序' / 'guide.json').read_text(encoding='utf-8'))
    assert {item['id'] for item in tools} == set(book['map'])
    assert all((ROOT / f).is_file() for f in ('PDF工具.exe', '使用说明.html', '程序/index.html'))
    print('OK: desktop build, Skill, 96 tools, 88 file tools and guide links.')

    inputs = []
    for i, label in enumerate(['First page', 'Second page'], 1):
        target = work / f'样例 {i}.pdf'
        with pymupdf.open() as doc:
            doc.new_page().insert_text((50, 50), label)
            doc.save(target)
        inputs.append(target)
    original = [p.read_bytes() for p in inputs]
    request = {'id': 'merge', 'files': [str(p) for p in inputs],
               'options': {'name': '合并样例'}, 'out': str(work / 'results')}
    call('preview', '--request', '-', request=request)
    task = call('run', '--request', '-', request=request)
    assert task['state'] == 'done', task
    with pymupdf.open(task['units'][0]['output']) as merged:
        assert [p.get_text().strip() for p in merged] == ['First page', 'Second page']
    assert original == [p.read_bytes() for p in inputs]
    print('OK: preview, merge, page count, text order and original content.')


if __name__ == '__main__':
    with TemporaryDirectory(prefix='pdf-tools-') as folder:
        main(Path(folder).resolve())
