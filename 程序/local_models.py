"""Optional offline RapidOCR data. Only verify and copy weights. Never execute a wheel."""
import hashlib
import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from schema import PROFILE, INSTALLED

DIRECTORY = PROFILE / '组件' / 'RapidOCR'
FILES = {
    'det': ('ch_PP-OCRv4_det_infer.onnx', 'd2a7720d45a54257208b1e13e36a8479894cb74155a5efe29462512d42f49da9'),
    'rec': ('ch_PP-OCRv4_rec_infer.onnx', '48fc40f24f6d2a207a2b1091d3437eb3cc3eb6b676dc3ef9c37384005483683b'),
    'cls': ('ch_ppocr_mobile_v2.0_cls_infer.onnx', 'e47acedf663230f8863ff1ab0e64dd2d82b838fceb5957146dab185a89d6215c'),
}

def options():
    if all((DIRECTORY / name).is_file() for name, _ in FILES.values()):
        return {key + '_model_path': str(DIRECTORY / name) for key, (name, _) in FILES.items()}
    if not INSTALLED:
        spec = importlib.util.find_spec('rapidocr_onnxruntime')
        if spec and spec.origin and all((Path(spec.origin).parent / 'models' / name).is_file()
                                       for name, _ in FILES.values()):
            return {}
    return None

def import_weights(file):
    DIRECTORY.mkdir(parents=True, exist_ok=True)
    with ZipFile(file) as wheel, TemporaryDirectory(dir=DIRECTORY) as tmp:
        for name, digest in FILES.values():
            member = wheel.getinfo('rapidocr_onnxruntime/models/' + name)
            if not 0 < member.file_size < 18 * 1024 * 1024:
                raise ValueError('无法验证模型大小。')
            data = wheel.read(member)
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError('模型内容与 RapidOCR 1.4.4 不符，请核对下载的文件。')
            (Path(tmp) / name).write_bytes(data)
        for name, _ in FILES.values():
            (Path(tmp) / name).replace(DIRECTORY / name)
