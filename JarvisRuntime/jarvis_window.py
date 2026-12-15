"""A dedicated app window keeps sleep and wake separate from ordinary browser tabs."""
import ctypes as ct
from ctypes import wintypes as wt
import os
from pathlib import Path
import subprocess
import threading
import time

ui = ct.WinDLL('user32')
enum_callback = ct.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
ui.EnumWindows.argtypes = [enum_callback, wt.LPARAM]
ui.GetForegroundWindow.restype = wt.HWND
ui.GetWindowTextW.argtypes = [wt.HWND, wt.LPWSTR, ct.c_int]
ui.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ct.c_int]
ui.ShowWindowAsync.argtypes = [wt.HWND, ct.c_int]
ui.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
WM_CLOSE = 0x0010
ui.SetForegroundWindow.argtypes = [wt.HWND]
ui.IsIconic.argtypes = [wt.HWND]
ui.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ct.c_int, ct.c_int, ct.c_int, ct.c_int, wt.UINT]


class Window:
    def __init__(self, title, profile, launch_url):
        self.title = title
        self.profile = profile
        self.launch_url = launch_url
        self.lock = threading.Lock()
        self.visible = False

    def find(self):
        matches = []
        @enum_callback
        def check(hwnd, _):
            name = ct.create_unicode_buffer(512)
            ui.GetClassNameW(hwnd, name, len(name))
            if name.value == 'Chrome_WidgetWin_1':
                ui.GetWindowTextW(hwnd, name, len(name))
                if self.title in name.value:
                    matches.append(hwnd)
            return True
        ui.EnumWindows(check, 0)
        return matches[0] if matches else None

    def show(self):
        self.visible = True
        threading.Thread(target=self._restore, daemon=True).start()

    def _restore(self):
        with self.lock:
            if not self.visible:
                return
            hwnd = self.find()
            if not hwnd:
                edge = Path(os.environ['ProgramFiles(x86)']) / 'Microsoft/Edge/Application/msedge.exe'
                subprocess.Popen([str(edge), '--no-first-run', '--no-default-browser-check',
                                  '--disable-background-mode', '--user-data-dir='+str(self.profile),
                                  '--app='+self.launch_url()], stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
                for _ in range(150):
                    time.sleep(.1)
                    hwnd = self.find()
                    if hwnd:
                        break
            if not hwnd:
                return
            if not self.visible:
                return
            if ui.IsIconic(hwnd):
                ui.ShowWindowAsync(hwnd, 9)
                time.sleep(.12)
            if not self.visible:
                return
            ui.SetForegroundWindow(hwnd)
            if ui.GetForegroundWindow() != hwnd:
                # Windows may refuse foreground activation from a login task.
                # Restore the dedicated app through its own UI thread first.
                ui.ShowWindowAsync(hwnd, 6)
                time.sleep(.18)
                if not self.visible:
                    return
                ui.ShowWindowAsync(hwnd, 9)
                time.sleep(.16)
            if self.visible and ui.GetForegroundWindow() != hwnd:
                for order in (-1, -2):
                    ui.SetWindowPos(hwnd, order, 0, 0, 0, 0, 3)
                ui.SetForegroundWindow(hwnd)

    def close(self):
        self.visible = False
        # Serialize with a slow Edge launch and let the app close normally.
        with self.lock:
            if self.visible:
                return
            hwnd = self.find()
            if not hwnd:
                return
            ui.PostMessageW(hwnd, WM_CLOSE, 0, 0)
            for _ in range(40):
                if self.find() != hwnd:
                    return
                time.sleep(.05)
            if self.find() == hwnd:
                ui.PostMessageW(hwnd, WM_CLOSE, 0, 0)
