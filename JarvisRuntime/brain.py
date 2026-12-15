"""The only interactive PowerShell worker. Requests are serialized by the controller."""
import base64
import json
import os
import subprocess
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class Brain:
    worker = None

    def __init__(self):
        self.lock = threading.RLock()

    def start(self):
        # A parent PowerShell 7 can supply incompatible modules to Windows
        # PowerShell. Let powershell.exe discover its own DPAPI cmdlets.
        environment = {k: v for k, v in os.environ.items() if k.upper() != 'PSMODULEPATH'}
        self.worker = subprocess.Popen(
            ['powershell.exe', '-NoProfile', '-STA', '-ExecutionPolicy', 'Bypass',
             '-File', str(ROOT / 'Talk.ps1'), '-WebMode'],
            cwd=ROOT, env=environment, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)


    def close(self):
        if self.worker:
            self.worker.stdin.close()
            try:
                self.worker.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.worker.kill()
                self.worker.wait()
            self.worker.stdout.close()
            self.worker = None

    def exchange(self, action, text='', on_playing=None):
        with self.lock:
            return self._exchange(action, text, on_playing)

    def _exchange(self, action, text, on_playing):
        packet = json.dumps(dict(action=action, text=text)).encode()
        self.worker.stdin.write(base64.b64encode(packet) + b'\n')
        self.worker.stdin.flush()
        for line in self.worker.stdout:
            if line.startswith(b'JARVIS:'):
                event = json.loads(base64.b64decode(line[7:]))
                if event['kind'] == 'playing':
                    if on_playing:
                        on_playing()
                    continue
                return event
        raise BrokenPipeError('Jarvis worker stopped')
