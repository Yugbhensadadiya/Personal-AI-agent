import os,re,sys,json,time,subprocess,datetime as dt,base64,uuid,collections
from pathlib import Path
from urllib.parse import urlencode
from WhatsApp import inbox
root=Path(__file__).resolve().parent
home=Path.home()
def match(pattern,q):return re.fullmatch(pattern,q,re.I)
def target(name):
    key=name.lower().strip(' .!?')
    apps={'notepad':'notepad.exe','calculator':'calc.exe','file explorer':'explorer.exe','settings':'ms-settings:','paint':'mspaint.exe'}
    sites={'youtube':'https://www.youtube.com','google':'https://www.google.com','gmail':'https://mail.google.com','google calendar':'https://calendar.google.com','google drive':'https://drive.google.com'}
    sites.update({'instagram':'https://www.instagram.com','insta':'https://www.instagram.com','kaggle':'https://www.kaggle.com','github':'https://github.com','linkedin':'https://www.linkedin.com','wikipedia':'https://www.wikipedia.org','reddit':'https://www.reddit.com','whatsappweb':'https://web.whatsapp.com'})
    compact=re.sub(r"[\s'’.-]+",'',key)
    folders={k.lower():str(home/k) for k in ['Desktop','Downloads','Documents','Pictures','Videos']}
    if key in apps:return apps[key] if ':' in apps[key] else str(Path(os.environ['SystemRoot'])/('' if key=='file explorer' else 'System32')/apps[key])
    if key in folders:return folders[key]
    if re.fullmatch(r"[\w\s'’-]+",key):
        for label,url in sites.items():
            if compact==label.replace(' ',''):return url
    spoken_domain=re.sub(r'\s+dot\s+','.',key)
    if re.fullmatch(r'(?:[a-z0-9-]+\.)+[a-z]{2,20}',spoken_domain):return 'https://'+spoken_domain
    return None
def run(q):
    original=q.strip()
    q=re.sub(r'^(?:(?:hi|hey|hello)[ ,]+)?(?:jarvis[ ,:]+)?(?:please )?','',q.strip(),flags=re.I).strip(' .!?')
    m=match(r'(?:open|launch|start) (?:my |the )?(.+?)(?: folder)?',q)
    if m:
        site=m[1]
        if site.casefold()=='kegel':site='Kaggle'
        clearer=re.sub(r' on the way$','',site,flags=re.I)
        if clearer!=site and target(clearer):site=clearer
        dest=target(site)
        if not dest:
            os.startfile('https://www.google.com/search?'+urlencode({'q':m[1]}))
            return 'Opening search results for '+m[1]+'.'
        os.startfile(dest)
        return 'Opening '+site+'.'
    if re.match(r'(?i)^(tell |send |whats ?app )',q):return whatsapp(q+original[len(original.rstrip(' .!?')):])
    return more(q)
remdir=home/'.openjarvis'/'alerts'
def parse_alarm(q):
    import dateparser
    request=re.sub(r'^(?:remind|remember) me (?:that )?(?:i (?:have|need) to |to )?', '', q, flags=re.I)
    leading=re.fullmatch(r'((?:in|after) .+?|(?:today |tomorrow )?at .+?)[, ]+(?:that i (?:have|need) to|to) (.+)',request,re.I)
    if leading:
        timing,task=leading.groups()
        request=f'{task} {timing}'
    timer=re.fullmatch(r'(.+?) (?:in|after) (\d+|one|two|three|four|five|six|seven|eight|nine|ten) (seconds?|minutes?|hours?|days?)',request,re.I)
    if timer:
        amount=timer[2].lower()
        words='zero one two three four five six seven eight nine ten'.split()
        count=int(amount) if amount.isdigit() else words.index(amount)
        if count<=0:return None
        seconds={'second':1,'minute':60,'hour':3600,'day':86400}[timer[3].lower().rstrip('s')]
        return dict(task=timer[1],due=time.time()+count*seconds)
    alarm=match(r'(.+?) ((?:today |tomorrow )?at .+|tomorrow .+)',request)
    if not alarm:return None
    when=dateparser.parse(alarm[2],languages=['en'],settings={'PREFER_DATES_FROM':'future'})
    if not when or when<=dt.datetime.now():return None
    return dict(task=alarm[1],due=when.timestamp())
def schedule(item):
    remdir.mkdir(exist_ok=True,parents=True)
    file=remdir/(uuid.uuid4().hex+'.alert')
    pending=file.with_suffix(".tmp")
    pending.write_bytes(inbox.protect(json.dumps(item).encode()))
    pending.replace(file)
    return file
def due(now,notify):
    for f in remdir.glob('*.alert'):
        try:
            item=json.loads(inbox.protect(f.read_bytes(),True))
            if item['due']<=now:
                claimed=f.with_suffix('.showing')
                f.rename(claimed)
                notify(item['task'])
                claimed.unlink()
        except (OSError,ValueError):continue
def watch():
    import ctypes,threading
    handle=ctypes.windll.kernel32.CreateMutexW(None,False,'Local\\AuraJarvisRemindersV1')
    if not handle or ctypes.windll.kernel32.GetLastError()==183:return
    def show(t):
        import winsound
        winsound.MessageBeep()
        def speak():
            # Send the text as data so punctuation has no shell meaning.
            script="Add-Type -AssemblyName System.Speech; $v=New-Object System.Speech.Synthesis.SpeechSynthesizer; try{$v.Speak([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String([Console]::ReadLine())))}finally{$v.Dispose()}"
            result=subprocess.run(['powershell.exe','-NoProfile','-Command',script],input=base64.b64encode(('Reminder, Sir. '+t).encode())+b'\n',creationflags=subprocess.CREATE_NO_WINDOW)
            if result.returncode==0:
                (remdir/'last-spoken.time').write_text(str(time.time()))
        threading.Thread(target=speak).start()
        ctypes.windll.user32.MessageBoxW(None,t,'Jarvis reminder',0x40040)
    while True:
        due(time.time(),lambda t:threading.Thread(target=show,args=(t,)).start())
        time.sleep(2)
def search(term):
    from ddgs import DDGS
    for backend in ['auto','brave','bing']:
        try:
            results=DDGS(timeout=7).text(term,backend=backend,max_results=3)
            if results:break
        except Exception:continue
    else:
        from urllib.parse import quote_plus
        os.startfile('https://www.google.com/search?q='+quote_plus(term))
        return 'I opened the search results in your browser.'
    return '\n'.join(x['title']+' — '+x['body'][:210]+' '+(x['href'] if x['href'].startswith('https://') else '') for x in results) or 'No results found.'
def more(q):
    if match(r'add (?:a )?whats ?app contact',q):return add_contact()
    if q.lower().startswith(('remind me','remember me')):
        a=parse_alarm(q)
        if not a:return 'Try: Remind me to submit my assignment tomorrow at 5 PM.'
        schedule(a)
        return 'Reminder saved for '+dt.datetime.fromtimestamp(a['due']).strftime('%d %B at %I:%M %p')+'.'
    if match(r'(?:show|list|check) (?:my )?reminders',q):
        items=[json.loads(inbox.protect(f.read_bytes(),True)) for f in remdir.glob('*.alert')]
        return '; '.join(dt.datetime.fromtimestamp(a['due']).strftime('%d %b %I:%M %p')+' '+a['task'] for a in sorted(items,key=lambda x:x['due'])) or 'No pending reminders.'
    m=match(r'(?:search(?: the)?(?: web| internet| online| google)?(?: for)?|look up|google) (.+)',q)
    if m:return search(m[1])
    return documents(q)
def extract(f):
    if f.stat().st_size>25000000:raise ValueError()
    if f.suffix.lower()=='.pdf':
        from pypdf import PdfReader
        return '\n'.join(p.extract_text() or '' for p in PdfReader(f).pages)
    if f.suffix.lower()=='.docx':
        from docx import Document
        d=Document(f)
        return '\n'.join([p.text for p in d.paragraphs]+[' '.join(c.text for c in row.cells) for t in d.tables for row in t.rows])
    if f.suffix.lower()=='.txt':return f.read_text(encoding='utf-8-sig')
    raise ValueError()
def summary(text):
    lines=[' '.join(x.split()) for x in re.split(r'(?<=[.!?])\s+|\n+',text) if x.strip()]
    lines=list(dict.fromkeys(lines))
    def words(x):return re.findall('[a-zA-Z]{4,}',x.lower())
    freq=collections.Counter(w for w in words(text) if w not in 'that this from with have will your they their been which into were'.split())
    def score(i):
        tokens=words(lines[i])
        return sum(freq[t] for t in set(tokens))/(len(tokens)+1)**0.65+bool(re.search(r'\d',lines[i]))
    chosen=sorted(sorted(range(len(lines)),key=score,reverse=True)[:4])
    return 'Key passages: '+' '.join(lines[i][:350] for i in chosen)
def documents(q):
    if match(r'(?:summari[sz]e|read|review) .*(?:pdf|word|document|text file|docx|txt|file)(?: on (?:my )?desktop)?',q):
        import tkinter as tk
        from tkinter import filedialog
        w=tk.Tk();w.withdraw();w.attributes('-topmost',True)
        file=filedialog.askopenfilename(parent=w,title='Choose a document for Jarvis',initialdir=str(home/'Desktop'),filetypes=[('Documents','*.pdf *.docx *.txt')])
        w.destroy()
        if not file:return 'Cancelled.'
        text=extract(Path(file))
        if not text.strip():return 'No readable text found. Scanned pages need text recognition.'
        return text[:2000] if q.lower().startswith('read ') else summary(text)
    return whatsapp(q)
def contacts():
    path=inbox.path.parent/'local-contacts.bin'
    return json.loads(inbox.protect(path.read_bytes(),True)) if path.exists() else {}
def add_contact():
    import tkinter as tk
    from tkinter import messagebox,simpledialog
    w=tk.Tk();w.withdraw();w.attributes('-topmost',True)
    try:
        name=(simpledialog.askstring('Jarvis','Private nickname, for example Mummy:',parent=w) or '').strip()
        if not inbox.clean(name):return 'Cancelled.'
        phone=re.sub(r'[ ()-]','',''+(simpledialog.askstring('Jarvis','WhatsApp number including country code, e.g. +91 followed by ten digits:',parent=w) or ''))
        if not re.fullmatch(r'\+[1-9][0-9]{7,14}',phone):return 'Please enter a complete international number.'
        book=contacts()
        if any(inbox.clean(v)==inbox.clean(name) for v in book.values()):return 'That nickname already exists. Use a different name.'
        if not messagebox.askyesno('Jarvis','Save '+name+' as '+phone+' on this PC?',default='no',parent=w):return 'Cancelled.'
        book[phone[1:]+'@s.whatsapp.net']=name
        (inbox.path.parent/'local-contacts.bin').write_bytes(inbox.protect(json.dumps(book).encode()))
        return 'Contact saved locally. No message was sent.'
    finally:w.destroy()
def resolve(db,name):
    key=inbox.clean(name)
    options=[(jid,c['name']) for jid,c in db['chats'].items() if c.get('name') and inbox.clean(c['name'])==key and re.fullmatch(r'[0-9-]+@(g\.us|s\.whatsapp\.net|lid)',jid)]
    if not options and key.endswith(' group'):
        options=[(jid,c['name']) for jid,c in db['chats'].items() if jid.endswith('@g.us') and c.get('name') and inbox.clean(c['name'])==key[:-6]]
    for jid,n in contacts().items():
        if inbox.clean(n)==key and jid not in [x[0] for x in options]:options.append((jid,n))
    if len(options)!=1:return None
    return options[0]
def whatsapp(q):
    m=match(r'(?:send (?:a )?(?:whats ?app )?message to|whats ?app|tell) (.+?)(?:[,:] +| (?:saying|that|says) )(.+)',q)
    if not m:return 'Try: Send a WhatsApp message to Mummy saying I will be home at eight.'
    db=inbox.load()
    if time.time()-db.get('heartbeat',0)>45:return 'Please open Jarvis WhatsApp and wait for it to connect.'
    contact=resolve(db,m[1])
    if not contact:return 'I need one exact saved contact or group name. Nothing was sent.'
    jid,name=contact
    if len(m[2])>500:return 'Please keep the message under 500 characters.'
    return dict(jid=jid,name=name,text=m[2],created=time.time(),id=uuid.uuid4().hex)
from message_request import prepare,valid
def whatsapp_draft(request):
    from WhatsApp.listener_instance import running
    started = time.time()
    already_open = running()
    if not already_open:
        directory = root / 'WhatsApp'
        subprocess.Popen([sys.executable, str(directory / 'pair.py')], cwd=directory,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
    deadline = time.monotonic() + 55
    while time.monotonic() < deadline:
        db = inbox.load()
        heartbeat = db.get('heartbeat', 0)
        if running() and 0 <= time.time() - heartbeat < 45 and (already_open or heartbeat >= started):
            return prepare(request, db, contacts())
        time.sleep(0.5)
    return 'WhatsApp could not connect yet. Check your internet connection. If the WhatsApp window shows a QR code, scan it from Linked devices on your phone, then repeat your request.'

def dispatch(d):
    if not valid(d,inbox.load(),contacts()):return 'Confirmation expired or recipient changed. Nothing sent.'
    d['expires']=time.time()+12
    f=inbox.path.parent/(d['id']+'.outbox')
    temp=f.with_suffix('.writing');temp.write_bytes(inbox.protect(json.dumps(d).encode()));os.replace(temp,f)
    ack=f.with_suffix('.result')
    for _ in range(80):
        time.sleep(.25)
        if ack.exists():
            result=ack.read_text();ack.unlink()
            return 'WhatsApp accepted the message.' if result=='sent' else 'Sending failed. Please check WhatsApp.'
    f.unlink(missing_ok=True)
    return 'I could not verify sending. Please check WhatsApp before retrying.'
if __name__=='__main__':
    if sys.argv[1]=='watch':watch();sys.exit()
    try:
        value=base64.b64decode(sys.stdin.readline()).decode()
        result=dispatch(json.loads(value)) if sys.argv[1]=='approved' else whatsapp_draft(value) if sys.argv[1]=='draft' else run(value)
        print(json.dumps(result if isinstance(result,dict) else {'answer':result}))
    except Exception as e:print(json.dumps({'answer':'This request failed. Please check the app or connection.','error':type(e).__name__}))
