import json
import sys
import time
import wave
from pathlib import Path

import numpy as np
import sounddevice as sd
from vosk import Model, KaldiRecognizer, SetLogLevel

base = Path(__file__).resolve().parent
state = Path.home() / '.openjarvis'
def listen(cancel=None, sample_path=None):
    SetLogLevel(-1)
    phrases = {'hello jarvis', 'hey jarvis', 'hello jervis', 'hey jervis'}
    model = Model(str(base / 'vosk-model-small-en-in-0.4'))
    decoder = KaldiRecognizer(model, 16000, json.dumps(sorted(phrases) + ['hello', 'hey', 'jarvis', '[unk]']))
    decoder.AcceptWaveform(bytes(12000))
    def detected(block):
        complete = decoder.AcceptWaveform(block)
        if complete:
            return json.loads(decoder.Result()).get('text', '').strip() in phrases
        return json.loads(decoder.PartialResult()).get('partial', '').strip() in phrases
    if sample_path:
        with wave.open(str(sample_path)) as sample:
            assert (sample.getframerate(),sample.getnchannels(),sample.getsampwidth()) == (16000,1,2)
            audio = sample.readframes(sample.getnframes()) + bytes(32000)
            return any(detected(audio[i:i+3200]) for i in range(0,len(audio),3200)) or json.loads(decoder.FinalResult()).get('text', '') in phrases
    device = sd.query_devices(kind='input')
    with sd.RawInputStream(device=device['index'], samplerate=16000, channels=1, dtype='int16') as mic:
        (state/'handsfree-state.txt').write_text('Waiting for Hello Jarvis')
        last_report = 0
        peak = 0
        while not (cancel and cancel.is_set()):
            audio, overflow = mic.read(1600)
            block = bytes(audio)
            peak = max(peak, int(np.abs(np.frombuffer(block, np.int16).astype(np.int32)).max()))
            if detected(block):
                return True
            if time.monotonic()-last_report >= 2:
                (state/'wake-meter.json').write_text(json.dumps(dict(device=device['name'],peak=peak,time=time.time())))
                peak=0
                last_report=time.monotonic()

if __name__=='__main__':
    sys.exit(0 if listen(sample_path=sys.argv[1] if len(sys.argv)>1 else None) else 1)
