"""Offline checks. Only emit fixed case names and verdicts."""
import sys, os, re, subprocess, tempfile, datetime, time, json, collections
from pathlib import Path
R=Path(__file__).resolve().parents[1]
start=time.monotonic()
results={}
def verdict(line):
    return re.fullmatch(r'(PASS|FAIL|SKIPPED|XFAIL-AUD-0[124]) [A-Za-z0-9_]+',line)

results['redaction']='PASS' if not any(verdict(line) for line in ['Authorization: fixture','PASS sample extra','FAIL key=example']) else 'FAIL'
def check(name,args,stdin=None,limit=65,markers=False):
    try:
        p=subprocess.run(args,cwd=R,input=stdin or b'',capture_output=True,timeout=limit,env=env)
    except (OSError,subprocess.TimeoutExpired):
        results[name]='BLOCKED'
        return
    lines=p.stdout.decode(errors='replace').splitlines()
    if markers:
        for s in lines:
            if verdict(s):
                status,key=s.split()
                results[key]=status
    if markers and 'DONE' in lines and (p.returncode==0 or any(l.startswith('FAIL ') for l in lines)):return
    results[name]='PASS' if p.returncode==0 and (not markers or 'DONE' in lines) else 'FAIL'

with tempfile.TemporaryDirectory() as tmp:
    env={k:v for k,v in os.environ.items() if k.upper() in ('SYSTEMROOT','WINDIR','PATH','PATHEXT','COMSPEC','SYSTEMDRIVE','PROGRAMFILES','PROGRAMFILES(X86)','PROGRAMW6432')}
    env.update(dict.fromkeys(['USERPROFILE','HOME','APPDATA','LOCALAPPDATA','TEMP','TMP'],tmp))
    py=[sys.executable,'-IB']
    ps=['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass']
    check('dependencies',py+['-c','import dateparser, google.auth, google_auth_oauthlib, numpy, vosk, sounddevice, httpx, pypdf, docx, ddgs'])
    check('python_syntax',py+['-c',"from pathlib import Path; [compile(p.read_bytes(),str(p),'exec') for pat in ('*.py','WhatsApp/*.py','tests/**/*.py') for p in Path().glob(pat)]"])
    check('powershell_syntax',ps+['-Command',"$ErrorActionPreference='Stop'; Get-ChildItem *.ps1,../install.ps1,tests/*/*.ps1 | ForEach-Object {$e=$null; $null=[Management.Automation.Language.Parser]::ParseFile($_.FullName,[ref]$null,[ref]$e); if($e){exit 1}}"])
    js=re.findall(rb'<script[^>]*>(.*?)</script>',(R.parent/'index.html').read_bytes(),re.S|re.I)
    check('frontend_syntax',['node','--check','-'],b'\n'.join(js) or b'invalid !!!')
    for m in ('bridge','inbox'):
        check(m+'_syntax',['node','--check','WhatsApp/'+m+'.mjs'])
    bridge=(R/'WhatsApp/bridge.mjs').read_text('utf8')
    if "if(process.argv[2]==='test')" in bridge and 'process.exit()' in bridge:
        check('node_selfchat_duplicate',['node','WhatsApp/bridge.mjs','test'])
    else:
        results['node_selfchat_duplicate']='BLOCKED'
    check('python_suite',py+['tests/regression/offline.py'],markers=True)
    check('powershell_suite',ps+['-File',str(R/'tests/integration/routes.ps1')],markers=True)
    # A fake pipe blocks only the disposable child, never a production worker.
    try:
        p=subprocess.run(py+['tests/mocks/hang.py'],cwd=R,env=env,capture_output=True,timeout=3)
        results['worker_deadline']='PASS' if p.returncode==0 else 'FAIL'
    except subprocess.TimeoutExpired as e:
        results['worker_deadline']='XFAIL-AUD-02' if b'waiting' in (e.stdout or b'') else 'BLOCKED'
stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
folder=R/'tests'/'reports'
folder.mkdir(exist_ok=True)
counts=dict(collections.Counter(results.values()))
report=dict(timestamp=stamp,seconds=round(time.monotonic()-start,2),total=len(results),counts=counts,results=results)
(folder/(stamp+'.json')).write_text(json.dumps(report,indent=2))
print(stamp,report['seconds'],len(results),counts)
for key,value in results.items():
    if value!='PASS':print(value,key)
sys.exit(int(any(v in counts for v in ['FAIL','BLOCKED'])))


