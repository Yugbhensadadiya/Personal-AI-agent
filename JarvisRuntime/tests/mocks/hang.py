import sys,io,time,types
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from brain import Brain
def blocked():
    print('waiting',flush=True)
    time.sleep(10)
    yield b''
b=Brain()
b.worker=types.SimpleNamespace(stdin=io.BytesIO(),stdout=blocked())
try:
    b.exchange('command','fixture')
except TimeoutError:
    sys.exit(0)
sys.exit(1)
