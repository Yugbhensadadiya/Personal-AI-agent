import re,time,uuid
from WhatsApp import inbox
from difflib import SequenceMatcher

def compact(name):
    return ''.join(inbox.clean(name).split())

def nearby(key,choices):
    spoken=compact(key)
    if len(spoken)<3 or spoken in {'him','her','them','someone','friend','group','that','this'}:return []
    ranked=[]
    for jid,(name,unknown) in choices.items():
        if unknown or jid.endswith('@g.us'):continue
        full=compact(name)
        tokens=re.findall(r'[^\W\d_]+',name.casefold())
        if spoken==full:score=4
        elif spoken in tokens:score=3
        elif any(spoken==compact(' '.join(tokens[i:j])) for i in range(len(tokens)) for j in range(i+2,len(tokens)+1)):score=2
        elif len(spoken)>=4 and spoken.isalpha():
            score=max((SequenceMatcher(None,spoken,w).ratio() for w in tokens if len(w)>=4 and w[0]==spoken[0] and abs(len(w)-len(spoken))<=2),default=0)
            if score<0.79:continue
        else:continue
        ranked.append((score,(jid,name,False)))
    best=max((s for s,_ in ranked),default=0)
    return [item for s,item in ranked if s>=best-0.06]

def parse(q):
    q=re.sub(r'(?i)^(.*?\bsend\s+(?:(?:a|the)\s+)?(?:whats ?app\s+)?)msg\b',r'\1message',q,count=1)
    q=re.sub(r'(?i)\bm-+message\b','message',q)
    repeated=re.split(r'(?i)[.!?]\s+(?=send (?:a |the )?message to )',q)
    if len(repeated)>1 and re.search(r'(?i)\bsaved name\b',q):q=repeated[-1]
    q=re.sub(r'(?i)^now[, ]+','',q.strip())
    q=re.sub(r'(?i)(?<=[?!.])\s+on whats ?app[.!?]*$','',q)
    q=re.sub(r'^(?:(?:uh+|um+|okay|ok|so|hi|hey|hello|jarvis|please|i want you to|i want to|i would like to|can you|could you|would you|will you|you have to)[ ,:]+)+','',q.strip(),flags=re.I)
    # Resolve a pronoun only if the speaker supplied a name in this same request.
    intro=re.fullmatch(r'i have (.+?) named (?:person|contact) (?:in|on) whats ?app[., ]+(?:you have to |please |can you )?send (?:a |the )?message (.+?) to (?:him|her|them)[.!]?',q,re.I)
    if intro:return intro[1],intro[2]
    q=re.sub(r'^(?:send (?:a |the )?(?:whats ?app )?(?:message|text)(?: to)?|send|message(?: to)?|text|tell|whats ?app)\s+','',q,flags=re.I)
    q=re.sub(r'(?i)^([^.,:?!]*?\d+)\s*((?:[a-z]\s+){1,5}[a-z])(?=[.!?,:]|$)',lambda m:m[1]+m[2].replace(' ',''),q,count=1)
    special=re.fullmatch(r'(.+?) to (.+?) message[.!?]?',q,re.I)
    if special:return special[1],special[2]
    parts=re.split(r'\s+(?:saying|that|says)\s*[:,]?\s+|(?<!\b[A-Za-z])(?<!\bDr)(?<!\bMr)(?<!\bMrs)(?<!\bMs)[.?!]+\s+(?=\S)|\s*[:,]\s*|\s+(?:a |the )?message\s+(?:saying\s+)?',q,maxsplit=1,flags=re.I)
    name=re.sub(r'(?:\s+(?:(?:on|via|in) (?:my )?whats ?app|(?:on )?(?:the )?behalf of me|on my behalf|for me|a message|please))+$','',parts[0].strip(' .?!,'),flags=re.I)
    text=parts[1].strip() if len(parts)>1 else ''
    quoted=re.fullmatch(r'["“](.+)["”](?:\s+(?:on (?:the )?behalf of me|on my behalf|on whats ?app))?[.!]?',text,re.I)
    if quoted:text=quoted[1]
    return name,text
def prepare(q,db,book):
    if time.time()-db.get('heartbeat',0)>45:return 'Please open Jarvis WhatsApp and wait for it to connect.'
    name,text=parse(q);key=inbox.clean(name)
    if not key:return 'Please give the full contact or group name.'
    choices={}
    for jid,c in db['chats'].items():
        if not re.fullmatch(r'[0-9-]+@(g\.us|s\.whatsapp\.net|lid)',jid):continue
        saved=c.get('name')
        label=saved or (c.get('notify') if not jid.endswith('@g.us') else None)
        if label:choices[jid]=(label,not bool(saved))
    for jid,n in book.items():choices[jid]=(n,False)
    matches=[(j,n,u) for j,(n,u) in choices.items() if inbox.clean(n)==key or (not j.endswith('@g.us') and inbox.clean(n).startswith(key+' ')) or (j.endswith('@g.us') and inbox.clean(n)+' group'==key)]
    exact=[x for x in matches if not x[2] and inbox.clean(x[1])==key]
    if exact:matches=exact
    family={'mom','mum','mummy','mommy','mother','mumma'}
    if key.removeprefix('my ') in family and not exact:
        matches=[(j,n,u) for j,(n,u) in choices.items() if not u and not j.endswith('@g.us') and inbox.clean(n).removeprefix('my ') in family]
        if len(matches)!=1:return 'I could not identify one saved contact for Mom. Please say the exact saved name. Nothing sent.'
        key=inbox.clean(matches[0][1])
    if not exact and not (key.removeprefix('my ') in family):
        candidates=nearby(key,choices)
        if candidates and (not matches or all(x[2] for x in matches) or all(compact(x[1])==compact(key) for x in candidates)):
            matches=candidates
        elif candidates and all(not x[0].endswith('@g.us') for x in matches):
            matches=list(dict.fromkeys(matches+candidates))
    if len(matches)>1:
        names=list(dict.fromkeys(n for _,n,u in matches if not u))
        if 1<len(names)<=4:return 'Several contacts match: '+', '.join(names)+'. Please repeat the request with the full saved name. Nothing sent.'
    if len(matches)!=1:return 'Please use one unique full name, or say Add WhatsApp contact to save a nickname. Nothing sent.'
    jid,n,unverified=matches[0]
    return dict(jid=jid,name=n,text=text,created=time.time(),id=uuid.uuid4().hex,unverified=unverified,partial=inbox.clean(n)!=key or bool(re.search(r"(?i)\d+\s*[a-z]\s+[a-z]\s+[a-z]\b",q.split(". ")[0])))
def valid(d,db,book):
    if not 0<=time.time()-d['created']<90 or not 0<len(d['text'].strip())<=500:return False
    check=prepare('Message '+d['name'],db,book)
    return isinstance(check,dict) and all(check[k]==d[k] for k in ('jid','name','unverified'))
