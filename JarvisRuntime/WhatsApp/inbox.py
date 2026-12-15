import json,re,sys,base64,time,os,ctypes as ct,pathlib
from ctypes import wintypes as wt
class Blob(ct.Structure):
 _fields_=[('size',wt.DWORD),('data',ct.c_void_p)]
def protect(data,decode=False):
 b=ct.create_string_buffer(data);src=Blob(len(data),ct.addressof(b));dst=Blob()
 fn=ct.windll.crypt32.CryptUnprotectData if decode else ct.windll.crypt32.CryptProtectData
 if not fn(ct.byref(src),None,None,None,None,1,ct.byref(dst)):raise ct.WinError()
 try:return ct.string_at(dst.data,dst.size)
 finally:ct.windll.kernel32.LocalFree(ct.c_void_p(dst.data))
path=pathlib.Path.home()/'.openjarvis'/'wa-private'/'inbox.bin'
def load():
 if path.exists():return json.loads(protect(path.read_bytes(),True))
 return {'chats':{},'alias':{},'history':False}
def save(db):
 tmp=path.with_suffix('.tmp')
 tmp.write_bytes(protect(json.dumps(db).encode()))
 os.replace(tmp,path)
def update(db,event):
 chats=db['chats'];aliases=db['alias']
 if event.get('history'):db['history']=True
 for r in event['inbox']:
  ids=[r['id']]+r.get('alt',[])
  key=aliases.get(ids[0],ids[0])
  c=chats.setdefault(key,{})
  for i in ids:
   old=aliases.get(i,i)
   if old!=key and old in chats:
    other=chats.pop(old)
    for k,v in other.items():c.setdefault(k,v)
    for a,b in list(aliases.items()):
     if b==old:aliases[a]=key
   aliases[i]=key
  if r.get('remove'):chats.pop(key,None);continue
  for k in ('name','notify'):
   if r.get(k):c[k]=r[k][:100]
  n=r.get('count')
  if isinstance(n,int):c['n']=min(100000,max(0,n)+(c.get('n',0) if r.get('delta') and n>0 else 0))
  m=r.get('latest')
  if m and m.get('time') and m['time']>=c.get('latest',{}).get('time',0):c['latest']=m
  if r.get('erase') and r['erase']==c.get('latest',{}).get('key'):c.pop('latest',None)
 for c in chats.values():
  if c.get('latest',{}).get('time',time.time())<time.time()-604800:c.pop('latest',None)
def clean(s):return ' '.join(re.findall(r'\w+',s.casefold()))
def answer(db,q):
 q=clean(q).replace('whats app','whatsapp').replace('what s app','whatsapp')
 if re.search(r'\b(send|delete|reply|forward|post|mark|remove)\b',q):return 'Sir, this inbox check is read only. Nothing was changed.'
 name=re.search(r'\b(?:from|form|by) (.+?)$|\b(?:what did|what has) (.+?) (?:say|send|write|sent)\b|\b(?:read|check) (.+?) s messages?$',q)
 rows=list(db['chats'].values())
 if name:
  target=next(x for x in name.groups() if x)
  target=re.sub(r' (?:on |in )?whatsapp$','',target)
  keys={target}
  if target in ('mummy','mom','mumma','mommy','mum','mama'):keys.update(['mummy','mom','mumma','mommy','mum'])
  matches=[c for c in rows if clean(c.get('name','')) in keys]
  if len(matches)>1:return 'Sir, several saved chats match. Please use the full saved name.'
  if not matches:return 'Sir, I could not match that saved chat name in the synced contacts.'
  c=matches[0];m=c.get('latest',{})
  if m.get('time',0)<time.time()-604800:return 'Sir, I have no recent synced message from that chat.'
  if not m.get('text'):return 'Sir, the latest message has no text I can read.'
  return 'Sir, the last message I have from '+c['name']+' says: '+m['text']
 unread=sorted((c for c in rows if c.get('n',0)>0),key=lambda c:-c['n'])
 total=sum(c['n'] for c in unread)
 if not total:return 'Sir, I have no unread messages in the synced data.' if db['history'] else 'Sir, I have no confirmed unread counts yet. Older chats may be missing.'
 parts=[str(c['n'])+' from '+(c.get('name') or c.get('notify') or 'an unnamed chat') for c in unread[:12]]
 if len(unread)>12:parts.append('and '+str(len(unread)-12)+' more chats')
 return 'Sir, I see '+str(total)+' unread in synced chats. '+', '.join(parts)+('.' if db['history'] else '. Older chats may be missing.')
if __name__=='__main__':
 try:
  db=load()
  if time.time()-db.get('heartbeat',0)>45:result='Sir, the WhatsApp listener is offline or still connecting. Please open Jarvis WhatsApp.'
  else:result=answer(db,base64.b64decode(sys.stdin.readline()).decode())
 except Exception:result='Sir, I could not read the local WhatsApp inbox.'
 print(json.dumps({'answer':result}))
