from pathlib import Path
import json,sys
from google_auth_oauthlib.flow import InstalledAppFlow
from urllib.parse import parse_qs,urlsplit
SCOPES=['https://www.googleapis.com/auth/'+s+'.readonly' for s in ('gmail','calendar','drive')]
def flow(config):
    return InstalledAppFlow.from_client_config(config, SCOPES,autogenerate_code_verifier=True)
if __name__=='__main__':
    if '--test' in sys.argv:
        f=flow({'installed':dict(client_id='test',client_secret='test',auth_uri='https://accounts.google.com/o/oauth2/auth',token_uri='https://oauth2.googleapis.com/token')})
        f.redirect_uri='http://127.0.0.1:12345/'
        params=parse_qs(urlsplit(f.authorization_url()[0]).query)
        assert set(params['scope'][0].split())==set(SCOPES) and params['code_challenge_method']==['S256']
        print('Read-only scope and PKCE checks passed')
    else:
        import ctypes,subprocess
        config=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig'))
        app=config['installed']
        if urlsplit(app['auth_uri']).hostname!='accounts.google.com' or app['token_uri']!='https://oauth2.googleapis.com/token':
            sys.exit('Unexpected Google settings.')
        creds=flow(config).run_local_server(host='127.0.0.1',port=0,timeout_seconds=300,authorization_prompt_message=None,prompt='consent')
        if not creds.refresh_token or set(creds.granted_scopes or creds.scopes)!=set(SCOPES):
            sys.exit('Check permissions. No credentials saved.')
        cmd="""$ErrorActionPreference='Stop';$s=ConvertTo-SecureString ([Console]::ReadLine()) -AsPlainText -Force;[IO.File]::WriteAllText((Join-Path $HOME '.openjarvis\\google-readonly.dpapi'),(ConvertFrom-SecureString $s))"""
        subprocess.run(['powershell.exe','-NoProfile','-Command',cmd],input=creds.to_json()+'\n',text=True,check=True,stderr=subprocess.DEVNULL)
        print('Google sign-in saved with Windows encryption.')
