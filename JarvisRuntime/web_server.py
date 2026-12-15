"""One loopback browser session backed by a persistent Windows Jarvis process."""
import http.client
import sys
import uuid
from ctypes import wintypes
from assistant_session import Assistant, HOME, load, save
from jarvis_window import Window
import ctypes
import json
import os
from pathlib import Path
import secrets
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path(__file__).resolve().parent
ENDPOINT = HOME / 'interface.dpapi'


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def respond(self, status, value, html=False):
        body = value if html else json.dumps(value).encode()
        self.send_response(status)
        self.send_header('Content-Type', ('text/html' if html else 'application/json')+'; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Content-Security-Policy', "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get('Host') != self.server.host or self.path != '/':
            return self.respond(404, {})
        page = (ROOT.parent / 'index.html').read_bytes()
        self.respond(200, page, True)

    def do_POST(self):
        session = self.server.session
        if (self.path != '/api' or self.headers.get('Host') != self.server.host
                or self.headers.get('Origin') != 'http://' + self.server.host
                or self.headers.get('Content-Type') != 'application/json'):
            return self.respond(403, {})
        try:
            self.connection.settimeout(10)
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= 32768:
                raise ValueError()
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError()
            action = data.get('action')
            auth = self.headers.get('Authorization', '').encode()
            if action == 'connect':
                with self.server.grant_lock:
                    if time.monotonic() > self.server.expires or not secrets.compare_digest(
                            auth, ('Bearer '+self.server.grant).encode()):
                        return self.respond(403, {})
                    self.server.expires = 0
                    return self.respond(200, dict(key=self.server.token))
            if not secrets.compare_digest(auth, ('Bearer '+self.server.token).encode()):
                return self.respond(403, {})
            if action == 'sync':
                result = session.snapshot(data.get('since'))
                result['title'] = session.window.title
                return self.respond(200, result)
            if action == 'open':
                session.window.show()
            elif action == 'selfchat':
                text=data.get('text')
                if not isinstance(text,str) or not 0 < len(text) <= 1000:
                    raise ValueError()
                return self.respond(200,session.brain.exchange('selfchat',text))
            elif not session.submit(data):
                return self.respond(409, {})
            self.respond(200, dict(accepted=True))
        except (ValueError, TimeoutError):
            self.respond(400, {})
        except ConnectionError:
            pass


class LocalServer(ThreadingHTTPServer):
    allow_reuse_address = False
    request_queue_size = 24

    def launch_url(self):
        with self.grant_lock:
            self.grant = secrets.token_urlsafe(32)
            self.expires = time.monotonic()+60
            return 'http://'+self.host+'/#'+self.grant


def serve(session_id, directory=HOME, factory=Assistant):
    directory.mkdir(exist_ok=True)
    endpoint = directory/'interface.dpapi'
    old = load(endpoint)
    if old.get('session') != session_id:
        old = {}
    with LocalServer(('127.0.0.1',old.get('port',0)),Handler) as server:
        server.host = '127.0.0.1:'+str(server.server_port)
        server.grant_lock = threading.Lock()
        server.grant = ''
        server.expires = 0
        server.token = old.get('token') or secrets.token_urlsafe(32)
        title = 'J.A.R.V.I.S. // Tactical Interface · '+session_id[:8]
        window = Window(title, directory/'jarvis-edge',server.launch_url)
        server.session = factory(window,session_id,directory)
        save(endpoint,dict(port=server.server_port,token=server.token,session=session_id))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            server.session.run()
        finally:
            server.shutdown()
            server.session.brain.close()


def open_interface():
    for attempt in range(50):
        endpoint = load(ENDPOINT)
        if endpoint:
            port = endpoint['port']
            connection = http.client.HTTPConnection('127.0.0.1',port,timeout=2)
            try:
                connection.request('POST','/api',json.dumps(dict(action='open')),{
                    'Origin':'http://127.0.0.1:'+str(port), 'Content-Type':'application/json',
                    'Authorization':'Bearer '+endpoint['token']})
                if connection.getresponse().status==200:
                    return
            except (OSError,http.client.HTTPException):
                pass
            finally:
                connection.close()
        if attempt==0:
            subprocess.run(['schtasks.exe','/Run','/TN','Aura Jarvis Login'],
                           creationflags=subprocess.CREATE_NO_WINDOW, capture_output=True)
        time.sleep(.3)
    ctypes.windll.user32.MessageBoxW(None,'Jarvis could not connect. Check the Aura Jarvis Login task.','Jarvis',16)


if __name__=='__main__':
    if '--background' not in sys.argv:
        open_interface()
    else:
        kernel = ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.CreateMutexW.restype = wintypes.HANDLE
        lock = kernel.CreateMutexW(None,False,'Local\\AuraJarvisHandsFree')
        if not lock:
            raise ctypes.WinError(ctypes.get_last_error())
        if ctypes.get_last_error()==183:
            sys.exit(17)
        serve(os.environ.get('AURA_LOGIN_SESSION') or uuid.uuid4().hex)
