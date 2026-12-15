from google_check import *
from email.utils import parseaddr
import base64,html,re
def tidy(t,n):
    t=' '.join(html.unescape(t).split())
    return t if len(t)<=n else t[:n].rsplit(' ',1)[0]+'...'
def read(kind):
    data=json.loads(sys.stdin.readline())
    if set(data['scopes'])!=set(SCOPES):raise ValueError()
    c=AuthorizedSession(Credentials.from_authorized_user_info(data))
    def get(url,**params):
        r=c.get(url,params=params,timeout=15,allow_redirects=False)
        r.raise_for_status()
        return r.json()
    tz=dt.timezone(dt.timedelta(hours=5,minutes=30))
    day=dt.datetime.now(tz).replace(hour=0,minute=0,second=0,microsecond=0)
    if kind=='Briefing':
        from gmail_reply import clean
        parts=['Good morning, Sir. Today is '+day.strftime('%A, %d %B')+'.']
        try:
            events=get('https://www.googleapis.com/calendar/v3/calendars/primary/events',timeMin=day.isoformat(),timeMax=(day+dt.timedelta(days=1)).isoformat(),singleEvents='true',orderBy='startTime',maxResults=250,fields='items(summary,start,end),nextPageToken')
            now=dt.datetime.now(tz)
            upcoming=[]
            for e in events.get('items',[]):
                if e.get('end',{}).get('dateTime') and dt.datetime.fromisoformat(e['end']['dateTime'])<=now:continue
                start=e.get('start',{}).get('dateTime')
                when=dt.datetime.fromisoformat(start).astimezone(tz).strftime('%I:%M %p') if start else 'All day'
                upcoming.append(when+', '+clean(e.get('summary') or 'Busy')[:90])
            parts.append('On your primary calendar: '+'. '.join(upcoming[:5])+'.' if upcoming else 'No remaining events on your primary calendar today.')
            if len(upcoming)>5:parts.append('Plus '+str(len(upcoming)-5)+' more events.')
        except Exception:parts.append('Calendar is unavailable.')
        try:
            base='https://gmail.googleapis.com/gmail/v1/users/me/messages'
            page=get(base,q='in:inbox is:unread newer_than:1d',maxResults=500,fields='messages/id,nextPageToken')
            ids=page.get('messages',[])
            mailparts=['Unread inbox messages from the last day: '+('at least ' if page.get('nextPageToken') else '')+str(len(ids))+'.']
            for msg in ids[:3]:
                item=get(base+'/'+msg['id'],format='metadata',metadataHeaders=['From','Subject'],fields='payload/headers')
                h={v['name'].lower():v['value'] for v in item.get('payload',{}).get('headers',[])}
                name,addr=parseaddr(h.get('from',''))
                mailparts.append('From '+clean(name or addr or 'unknown sender')[:55]+', '+clean(h.get('subject') or 'no subject')[:100]+'.')
            parts.extend(mailparts)
        except Exception:parts.append('Gmail is unavailable.')
        return ' '.join(parts)
    if kind=='Calendar':
        events=get('https://www.googleapis.com/calendar/v3/calendars/primary/events',timeMin=day.isoformat(),timeMax=(day+dt.timedelta(days=1)).isoformat(),singleEvents='true',orderBy='startTime',maxResults=5,fields='items(summary,start)').get('items',[])
        def when(e):
            t=e['start'].get('dateTime')
            return dt.datetime.fromisoformat(t.replace('Z','+00:00')).astimezone(tz).strftime('%I:%M %p') if t else 'All day'
        return 'Today on your primary calendar: '+'; '.join(when(e)+' '+e.get('summary','Busy') for e in events) if events else 'Your primary calendar has no events today.'
    if kind=='Drive':
        files=get('https://www.googleapis.com/drive/v3/files',pageSize=5,fields='files(name)',q='trashed=false',orderBy='modifiedTime desc').get('files',[])
        return 'Recently modified Drive items: '+'; '.join(f['name'] for f in files) if files else 'No Drive items found.'
    q=base64.b64decode(sys.argv[2]).decode().lower() if len(sys.argv)>2 else ''
    from gmail_reply import mail
    return mail(get,q,day,dt)
try:print(json.dumps({'answer':read(sys.argv[1])}))
except Exception as exc:print(json.dumps({'error':type(exc).__name__}))
