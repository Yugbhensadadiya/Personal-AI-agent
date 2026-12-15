import json,sys,datetime as dt
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import AuthorizedSession
from google_login import SCOPES
def check():
    data=json.loads(sys.stdin.readline())
    assert set(data['scopes'])==set(SCOPES)
    client=AuthorizedSession(Credentials.from_authorized_user_info(data))
    start=dt.datetime.now(dt.timezone(dt.timedelta(hours=5,minutes=30))).replace(hour=0,minute=0,second=0,microsecond=0)
    for name,url,params in [
        ('Gmail','https://gmail.googleapis.com/gmail/v1/users/me/messages',dict(maxResults=1,fields='messages/id',labelIds='INBOX')),
        ('Calendar','https://www.googleapis.com/calendar/v3/calendars/primary/events',dict(timeMin=start.isoformat(),timeMax=(start+dt.timedelta(days=1)).isoformat(),singleEvents='true',fields='items/id',maxResults=1)),
        ('Drive','https://www.googleapis.com/drive/v3/files',dict(pageSize=1,fields='files/id',q='trashed=false'))]:
        try:
            r=client.get(url,params=params,timeout=15,allow_redirects=False)
            print(name,r.status_code,'OK' if r.status_code==200 else r.json().get('error',{}).get('status','failed'))
        except Exception as e: print(name,type(e).__name__)
if __name__=='__main__':check()
