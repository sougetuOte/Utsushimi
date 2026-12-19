"""プロセス番号のコンソールへ Ctrl+C を送る（そのコンソールに付いて、自分は無視する）。drive.py が別プロセスで呼ぶ。"""
import ctypes
import sys
import time

k = ctypes.windll.kernel32
k.FreeConsole()
if not k.AttachConsole(int(sys.argv[1])):
    sys.exit(f"attach failed {ctypes.GetLastError()}")
k.SetConsoleCtrlHandler(None, True)
k.GenerateConsoleCtrlEvent(0, 0)
time.sleep(1)  # 合図が届く前に離れると、合図が消えることがある
k.FreeConsole()
