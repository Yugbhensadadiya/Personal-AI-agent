"""Single owner of command routing, voice capture and the visible conversation."""
import json
import os
from pathlib import Path
import re
import secrets
import threading
import time

from brain import Brain
from WhatsApp.inbox import protect
import listen_cloud
import wake_listener

HOME = Path.home() / '.openjarvis'
GOODBYE = re.compile(r'(?:(?:ok|okay)[, ]+)?good[ -]?bye(?:[, ]+jarvis)?[.!? ]*', re.I)
RESET = re.compile(r'(?:jarvis[, ]+)?(?:start a new conversation|clear conversation history)[.!? ]*', re.I)


def save(path, data):
    tmp = path.with_suffix('.writing')
    tmp.write_bytes(protect(json.dumps(data).encode()))
    os.replace(tmp, path)


def load(path):
    try:
        return json.loads(protect(path.read_bytes(), True))
    except (OSError, ValueError):
        return {}


class Assistant:
    def __init__(self, window, session_id, directory=HOME, brain=None):
        self.window = window
        self.session_id = session_id
        self.path = directory / 'session.dpapi'
        self.brain = brain or Brain()
        self.changed = threading.Condition()
        self.interrupt = threading.Event()
        self.request = None
        self.active = False
        self.prompt = ''
        self.prompt_text = ''
        self.revision = secrets.randbits(40)
        self.mode = 'idle'
        self.hint = ''
        self.provider = 'Local bridge'
        self.awake = False
        self.voice = True
        self.hands = True
        self.log = []
        self.context = {}
        previous = load(self.path)
        if previous.get('session') == session_id:
            self.log = previous['log']
            self.context = previous['context']
            self.voice = previous['voice']
            self.hands = previous['hands']
            if previous.get('unfinished'):
                self.append('ai', 'The last request was interrupted. Check its status before retrying. Pending approvals were discarded.')

    def checkpoint(self, unfinished=False):
        with self.changed:
            try:
                save(self.path, dict(session=self.session_id, log=self.log, context=self.context,
                                     voice=self.voice, hands=self.hands, unfinished=unfinished or bool(self.prompt)))
            except OSError:
                self.update(hint='Session recovery storage is unavailable.')

    def update(self, **changes):
        with self.changed:
            for name, value in changes.items():
                setattr(self, name, value)
            self.revision += 1
            self.changed.notify_all()

    def append(self, role, text, **changes):
        with self.changed:
            message = dict(id=secrets.token_hex(8), role=role, text=text, time=int(time.time()*1000))
            self.update(log=self.log[-127:] + [message], **changes)

    def snapshot(self, since=None):
        with self.changed:
            self.changed.wait_for(lambda: self.revision != since, timeout=15)
            if self.revision == since:
                return dict(revision=since)
            return dict(revision=self.revision, mode=self.mode, hint=self.hint, provider=self.provider,
                        log=self.log, voice=self.voice, hands=self.hands, prompt=self.prompt,
                        busy=self.active or self.request is not None)

    def submit(self, data):
        action = data.get('action')
        text = data.get('text', '')
        with self.changed:
            if action in ('voice','hands') and isinstance(data.get('enabled'), bool):
                if action == 'hands':
                    self.interrupt.set()
                    self.awake = False
                self.update(**{action: data['enabled']})
                self.checkpoint(self.active)
                return True
            if action not in ('command', 'listen', 'reset'):
                raise ValueError()
            if not isinstance(text,str) or (action == 'command' and not 0 < len(text.strip()) <= 4000):
                raise ValueError()
            if self.active or self.request or data.get('prompt','') != self.prompt:
                return False
            self.interrupt.set()
            self.update(request=(action, text.strip()), mode='processing', hint='Connecting to Jarvis…')
            return True

    def start_brain(self):
        with self.brain.lock:
            self.brain.close()
            self.brain.start()
            self.brain.exchange('restore', self.context)

    def speak(self, notice=None):
        if not self.voice:
            return
        if notice:
            self.brain.exchange('notice', notice)
        self.update(mode='processing', hint='Preparing speech…')
        result = self.brain.exchange('speak',on_playing=lambda: self.update(mode='speaking',hint='Speaking…'))
        if result['kind'] == 'notice':
            self.append('ai', result['text'])

    def welcome(self):
        self.awake = True
        self.window.show()
        self.append('user', 'Hello Jarvis', mode='listening', hint='Awake')
        greeting = 'Yes, Sir?'
        if self.prompt:
            greeting = self.prompt_text
        self.append('ai', greeting, provider='Local skill')
        self.checkpoint()
        self.speak(greeting)

    def command(self, text):
        self.append('user', text, mode='processing', hint='Working on your request…')
        self.checkpoint(True)
        if GOODBYE.fullmatch(text):
            if self.prompt:
                # Unwind an outstanding approval without sending or losing earlier turns.
                self.start_brain()
                self.prompt_text = ''
            self.awake = False
            farewell = 'Goodbye, Sir.'
            self.append('ai', farewell, prompt='', provider='Local skill')
            self.checkpoint()
            try:
                self.speak(farewell)
            finally:
                self.window.close()
            return
        if not self.prompt and RESET.fullmatch(text):
            self.update(log=self.log[-1:])
        event = self.brain.exchange('command', text)
        if 'context' in event:
            self.context = event['context']
        prompt = secrets.token_hex(16) if event['kind']=='prompt' else ''
        self.prompt_text = event['text'] if prompt else ''
        self.append('ai', event['text'], provider=event.get('provider') or 'Local skill', prompt=prompt)
        self.checkpoint()
        self.speak()

    def hear(self):
        def ready():
            self.update(mode='listening', hint='Speak after the beep · 12 seconds max')
        audio = listen_cloud.capture(self.interrupt, ready)
        if not audio or self.interrupt.is_set():
            return None
        self.update(mode='processing', hint='Transcribing…')
        try:
            raw = (HOME/'elevenlabs.dpapi').read_bytes()
            encoded = raw.decode('utf-16' if raw.startswith(b'\xff\xfe') else 'utf-8-sig')
            key = protect(bytes.fromhex(encoded.strip()),True).decode('utf-16-le')
        except (OSError, ValueError):
            return listen_cloud.offline_text(audio)
        result = listen_cloud.transcribe(key,audio)
        if result.get('error'):
            return listen_cloud.offline_text(audio)
        return result.get('text','').strip()

    def next_input(self):
        with self.changed:
            self.interrupt.clear()
            if self.request:
                action, text = self.request
                self.update(request=None, active=action!='listen')
                if action!='listen':
                    self.awake = False
                    return action, text
            elif not self.hands:
                self.update(mode='idle',hint='Awaiting your answer' if self.prompt else 'Ready',active=False)
                self.changed.wait_for(lambda: self.request or self.hands)
                return None
            elif not self.awake:
                action='wake'
                self.update(mode='idle',hint='Reply here or say “Hello Jarvis”' if self.prompt else 'Say “Hello Jarvis”',active=False)
            else:
                action='listen'
        if action=='wake':
            if not wake_listener.listen(self.interrupt):
                return None
            text = ''
        else:
            try:
                text = self.hear()
            except Exception:
                text = ''
            action='command'
        with self.changed:
            if self.interrupt.is_set() or self.request:
                return None
            if action=='command' and not text:
                self.awake=False
                self.append('ai','No clear speech detected. Try the microphone again or type your command.',mode='idle')
                return None
            self.update(active=True)
            return action,text

    def run(self):
        self.start_brain()
        while True:
            try:
                item = self.next_input()
                if not item:
                    continue
                action,text = item
                if self.brain.worker.poll() is not None:
                    self.start_brain()
                    if self.prompt:
                        self.append('ai','The pending request expired when Jarvis restarted. Please ask again.',prompt='')
                        self.checkpoint()
                        continue
                if action=='reset':
                    self.context={}
                    self.update(log=[],prompt='',provider='Local bridge')
                    self.checkpoint()
                    self.start_brain()
                elif action=='wake':
                    self.welcome()
                else:
                    self.command(text)
            except Exception as error:
                self.awake=False
                if self.active:
                    self.append('ai','Jarvis was interrupted. Check the last action before retrying. Pending approvals were cancelled.',prompt='')
                    self.start_brain()
                    self.checkpoint()
                self.update(mode='idle',hint='Retrying · '+type(error).__name__)
                self.interrupt.wait(3)
            finally:
                if self.active:
                    self.update(active=False,mode='idle',hint='Awaiting your answer' if self.prompt else 'Ready')
