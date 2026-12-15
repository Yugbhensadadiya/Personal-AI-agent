import audioop,io,sys,json,wave,pathlib,winsound
import httpx, sounddevice as sd, numpy as np
def end_of_speech(levels):
    # Each level represents 100 ms. Keep the full recording if unsure.
    if len(levels)<13: return False
    floor=max(60, 2.5*min(levels))
    active=max(floor, max(levels)*0.055)
    return (sum(x>active for x in levels[:-10])>=3
            and max(levels[-10:])<=active)

def capture(cancel=None, ready=None):
    d=sd.query_devices(kind='input')
    rate=int(d['default_samplerate'])
    blocks=[]
    levels=[]
    with sd.InputStream(device=d['index'],channels=1,dtype='int16',samplerate=rate) as mic:
        if ready:ready()
        winsound.Beep(740,160)
        mic.read(int(rate*.25))
        if sys.stderr:print("Listening on "+d['name']+" (up to 12 seconds)...",file=sys.stderr,flush=True)
        for i in range(120):
            if cancel and cancel.is_set():return None
            a,_=mic.read(rate//10)
            blocks.append(a.copy())
            levels.append(float(np.sqrt(np.mean(a.astype(float)**2))))
            if end_of_speech(levels):
                break
    a=np.concatenate(blocks).astype(float)
    peak=np.max(np.abs(a))
    if sys.stderr:print('Microphone peak: %.1f%%'%(peak/327.68),file=sys.stderr)
    if peak<35: raise ValueError('Very low microphone level. Check mute and input volume.')
    pcm=(a*min(20,29000/peak)).astype('<i2').tobytes()
    if rate!=16000:
        pcm,_=audioop.ratecv(pcm,2,1,rate,16000,None)
    buf=io.BytesIO()
    with wave.open(buf,'wb') as w:
        w.setparams((1,2,16000,0,'NONE','NONE'))
        w.writeframes(pcm)
    return ('speech.wav',buf.getvalue(),'audio/wav')

def offline_text(audio):
    from vosk import Model, KaldiRecognizer, SetLogLevel
    SetLogLevel(-1)
    with wave.open(io.BytesIO(audio[1])) as recording:
        model=Model(str(pathlib.Path(__file__).with_name('vosk-model-small-en-in-0.4')))
        recognizer=KaldiRecognizer(model,recording.getframerate())
        words=[]
        while block:=recording.readframes(4000):
            if recognizer.AcceptWaveform(block):
                words.append(json.loads(recognizer.Result()).get('text',''))
        words.append(json.loads(recognizer.FinalResult()).get('text',''))
    return ' '.join(filter(None,words)).strip()

def transcribe(key,audio):
    try:
        r=httpx.post('https://api.elevenlabs.io/v1/speech-to-text',
                     headers={'xi-api-key':key},data={'model_id':'scribe_v2','tag_audio_events':'false'},
                     files={'file':audio},timeout=httpx.Timeout(connect=7,write=10,read=18,pool=5))
    except httpx.TransportError:
        if audio[2]=='audio/wav':
            text=offline_text(audio)
            if text:return {'text':text,'offline':True}
        return {'error':'The speech service timed out and local English recognition could not make out the words. Please try again.'}
    if r.status_code!=200:
        detail=r.json().get('detail',{})
        code=detail.get('status','') if isinstance(detail,dict) else ''
        return {'error':'ElevenLabs '+str(r.status_code)+' '+(code if code.replace('_','').isalnum() else '')}
    return {'text':r.json()['text'].strip()}

if __name__=='__main__':
    try:
        key=sys.stdin.readline().strip()
        audio=('sample.mp3',pathlib.Path(__file__).with_name('Madhur.mp3').read_bytes(),'audio/mpeg') if '--sample' in sys.argv else capture()
        print(json.dumps(transcribe(key,audio)))
    except Exception as e:
        print(json.dumps({'error':str(e) if type(e)==ValueError and str(e).startswith('Very low') else type(e).__name__}))
