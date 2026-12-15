import re,html,unicodedata
from email.utils import parseaddr
from email.header import decode_header,make_header

BASE='https://gmail.googleapis.com/gmail/v1/users/me'
def clean(text):
    try:text=str(make_header(decode_header(text)))
    except (UnicodeError,LookupError):pass
    return ' '.join(''.join(ch for ch in html.unescape(text) if unicodedata.category(ch) not in ('Cf','So') and ch not in '\u034f\ufe0f').split())

def mail(get,q,day,dt):
    q=re.sub(r'\b[ge][ -]?mail(s?)\b',r'email\1',q.casefold())
    addresses=bool(re.search(r'\b(?:ids?|addresses|address|i d)\b',q))
    who=bool(re.search(r'\b(?:from (?:which|what|who|whom)|who (?:has |have )?(?:sent|emailed|mailed)|senders?|whose|who .* from|which .*sent me)\b',q))
    if not who and (re.search(r'\b(?:access|connected|linked|signed in|logged in|of mine|using|configured)\b',q) or re.search(r'\b(?:my|which|what) (?:email|mail) (?:id|address|account)\b',q) and not re.search(r'\b(?:received|got|latest|last)\b',q)):
        return 'The connected Gmail address is '+get(BASE+'/profile',fields='emailAddress')['emailAddress']+'.'
    count=bool(re.search(r'how many|count|kitne|कितने',q))
    filters=[]
    if any(w in q for w in ('today','yesterday','आज','aaj')):
        if 'yesterday' in q:day-=dt.timedelta(days=1)
        filters.extend([f'after:{int(day.timestamp())-1}',f'before:{int(day.timestamp())+86400}'])
    elif 'week' in q:filters.append('newer_than:7d')
    elif 'month' in q:filters.append('newer_than:30d')
    sender=re.search(r'\bfrom\s+(?!which\b|what\b|who\b|whom\b)([\w@.+ -]+?)(?:\s+(?:today|yesterday|this week|this month|in my inbox)|[?!,]|$)',q)
    if sender:filters.append('from:"'+sender[1].strip().rstrip('.')+'"')
    if 'important' in q:filters.append('is:important')
    if 'unread' in q:filters.append('is:unread')
    if count and (not filters or filters==['is:unread']):
        label=get(BASE+'/labels/INBOX',fields='messagesUnread,messagesTotal')
        if filters:return f"Your inbox has {label.get('messagesUnread',0)} unread emails."
        return f"Your inbox has {label.get('messagesTotal',0)} emails."
    nums='one two three four five six seven eight nine ten'.split()
    n=re.search(r'\b(\d+|'+'|'.join(nums)+r')\s+(?:latest |last |recent |unread )?e?mails?\b',q)
    limit=1 if re.search(r'\b(?:latest|last|recent|newest) (?:e?mail|message)\b',q) else 3
    if n:limit=max(1,min(10,int(n[1]) if n[1].isdigit() else nums.index(n[1])+1))
    opts=dict(maxResults=500 if count else limit,labelIds='INBOX',fields='messages/id,nextPageToken')
    if filters:opts['q']=' '.join(filters)
    page=get(BASE+'/messages',**opts)
    msgs=page.get('messages',[])
    if count:return 'Matching inbox emails: '+('at least ' if page.get('nextPageToken') else '')+str(len(msgs))+'.'
    if not msgs:return 'No matching inbox emails.' if filters else 'Your inbox is empty.'
    preview=bool(re.search(r'\b(read|preview|content|body|says?|summary|summari[sz]e)\b',q))
    parts=[]
    for msg in msgs:
        options=dict(format='metadata',metadataHeaders=['From','Subject'],fields='payload/headers')
        if preview and not who:options=dict(format='full',fields='snippet,payload/headers')
        item=get(BASE+'/messages/'+msg['id'],**options)
        h={v['name'].lower():v['value'] for v in item.get('payload',{}).get('headers',[])}
        name,addr=parseaddr(h.get('from',''))
        name=clean(name) or addr or 'unknown sender'
        if who or addresses:
            parts.append((addr or 'address unavailable') if addresses else name)
            continue
        subject=clean(h.get('subject','')) or 'No subject'
        line=name+' — '+subject[:140]
        if preview:
            snippet=re.split(r'view in (?:your )?(?:web )?browser|share on (?:facebook|twitter|social)|unsubscribe',clean(item.get('snippet','')),flags=re.I)[0].strip()
            if snippet and snippet.lower()!=subject.lower():line+=': '+snippet[:220]
        parts.append(line)
    if who or addresses:return 'Sender'+(' addresses' if addresses else 's')+', newest first: '+'; '.join(parts)
    return ('Latest matching email: ' if len(parts)==1 else 'Newest first: ')+'; '.join(parts)
