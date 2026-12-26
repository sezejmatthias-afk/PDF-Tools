"""Loaded only by the per-user Windows installation's isolated interpreter."""
import ctypes
import os
from pathlib import Path
import sys

runtime = Path(sys.executable).resolve().parent
sys.path.insert(0, str(runtime.parent / '程序'))
sys.dont_write_bytecode = True
os.environ['PATH'] = str(runtime) + os.pathsep + os.environ.get('PATH', '')
os.environ.setdefault('HF_HUB_OFFLINE', '1')
os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS', '--disable-background-networking')
# Hold an installation-specific handle while the GUI or any job uses the runtime.
create_mutex = ctypes.WinDLL('kernel32', use_last_error=True).CreateMutexW
create_mutex.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
create_mutex.restype = ctypes.c_void_p
busy_handle = create_mutex(None, 0, r'Local\PDFToolsDesktopRuntime41')
