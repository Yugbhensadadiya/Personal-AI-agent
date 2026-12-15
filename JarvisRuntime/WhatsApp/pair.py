from listener_instance import claim
instance = claim()
if instance is None:
    raise SystemExit(0)
import inbox,time
db=None
connected=False
dirty=False
last=0
from reply import answer
import tkinter as tk,subprocess,json,threading,queue,os,pathlib
from tkinter import messagebox
os.chdir(pathlib.Path(__file__).parent)
auth=pathlib.Path.home()/'.openjarvis'/'wa-private'
auth.mkdir(exist_ok=True)
sid=subprocess.check_output(['whoami','/user','/fo','csv','/nh'],text=True).strip().split(',')[-1].strip('"')
subprocess.run(['icacls',str(auth),'/inheritance:r','/grant:r','*'+sid+':(OI)(CI)F'],check=True,stdout=subprocess.DEVNULL)
w=tk.Tk();w.title('Jarvis | WhatsApp');w.attributes('-topmost',True)
label=tk.Label(w,text='Connecting to WhatsApp...',font=('Segoe UI',12),padx=15,pady=15);label.pack()
canvas=tk.Canvas(w,width=440,height=440,bg='white');canvas.pack()
p=subprocess.Popen(['node','bridge.mjs',str(auth)]+(['--refresh-contacts'] if not any(c.get('name') for k,c in inbox.load()['chats'].items() if not k.endswith('@g.us')) else []),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,encoding="utf-8",creationflags=subprocess.CREATE_NO_WINDOW)
q=queue.Queue()
def read():
 for line in p.stdout:
  try:q.put(json.loads(line))
  except ValueError:pass
 q.put({'status':'disconnected'})
threading.Thread(target=read,daemon=True).start()
def tick():
 global db,connected,dirty,last
 if db is None:db=inbox.load()
 if connected and (dirty or time.time()-last>15):
  db['heartbeat']=last=time.time()
  try:inbox.save(db);dirty=False
  except OSError:label.config(text='Could not save the encrypted inbox.')

 if connected:
  for f in auth.glob('*.outbox'):
   try:
    d=json.loads(inbox.protect(f.read_bytes(),True))
    f.unlink()
    book=auth/'local-contacts.bin'
    local=json.loads(inbox.protect(book.read_bytes(),True)) if book.exists() else {}
    if d['id']==f.stem and time.time()<d['expires'] and d['name'] in (db['chats'].get(d['jid'],{}).get('name') or (db['chats'].get(d['jid'],{}).get('notify') if d.get('unverified') else None),local.get(d['jid'])):
     d['type']='local-approved'
     p.stdin.write(json.dumps(d)+'\n');p.stdin.flush()
   except Exception:pass
 while not q.empty():
  data=q.get();status=data.get('status')
  if 'delivery' in data and len(data['id'])==32 and data['id'].isalnum():
   (auth/(data['id']+'.result')).write_text(data['delivery'])
   continue
  if 'inbox' in data:
   inbox.update(db,data);dirty=True
   continue
  if status=='disconnected' and p.poll() is not None:
   w.destroy()
   return
  if status=='linked':connected=True;dirty=True
  if status in ('disconnected','reconnecting') or 'qr' in data:connected=False
  if 'qr' in data:
   label.config(text='WhatsApp > Linked devices > Link a device. Scan below.')
   canvas.delete('all');a=data['qr'];scale=440//(len(a)+8);offset=(440-scale*len(a))//2
   for i,row in enumerate(a):
    for j,b in enumerate(row):
     if b:
      x=offset+j*scale;y=offset+i*scale;canvas.create_rectangle(x,y,x+scale,y+scale,fill='black',outline='')
   print('QR ready',flush=True)
  elif status=='question':
   if dirty and connected:db['heartbeat']=time.time();inbox.save(db);dirty=False
   label.config(text='Preparing a reply for your approval...')
   def prepare(d):
    try:reply='[Jarvis] '+answer(d['query'])
    except Exception:reply=''
    q.put(dict(status='preview',text=reply,id=d['id']))
   threading.Thread(target=prepare,args=(data,),daemon=True).start()
  elif status=='preview' and p.poll() is None:
   w.deiconify();w.lift();w.attributes('-topmost',True)
   ok=bool(data['text']) and messagebox.askyesno('Jarvis','Send this to your own WhatsApp chat?\n\n'+data['text'],default='no',parent=w)
   w.attributes('-topmost',False)
   label.config(text='Sending...' if ok else ('Cancelled.' if data['text'] else 'No answer available. Nothing sent.'))
   p.stdin.write(json.dumps(dict(id=data['id'],approved=ok,text=data['text']))+'\n');p.stdin.flush()
  elif status:
   canvas.delete('all');label.config(text={'linked':'Linked. Ask Jarvis for your WhatsApp status.','sent':'Reply sent to your own chat.','failed':'Reply failed.','disconnected':'Disconnected. Close and reopen to retry.'}.get(status,status))
   print(status,flush=True)
   if status=='linked':w.attributes('-topmost',False)
 w.after(200,tick)
def close():
 if messagebox.askyesno('Jarvis','Stop listening for WhatsApp questions? Choose No to keep running minimized.',parent=w):w.destroy()
 else:w.iconify()
w.protocol('WM_DELETE_WINDOW',close)
w.after(200,tick)
try:
 w.mainloop()
finally:
 if p.poll() is None:p.terminate()
