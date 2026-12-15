import os,sys,io,time,json,uuid,unittest,threading,runpy,base64,contextlib
from pathlib import Path
from unittest.mock import Mock,patch
from types import SimpleNamespace as NS
R=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(R),str(R/'tests/unit')]
tmp=Path(os.environ['TEMP'])
assert Path.home()==tmp and tmp!=R and tmp.name.startswith('tmp')
def guard(event,args):
    if event in ('socket.connect','socket.bind','socket.getaddrinfo','subprocess.Popen','os.startfile','os.system'):
        raise PermissionError('offline')
sys.addaudithook(guard)
sys.modules.update({n:Mock() for n in ('sounddevice','wake_listener','jarvis_window','tkinter','winsound')})
import assistant_session as session, web_server as web, brain, google_check as google
from skills import Skills

class Controller(unittest.TestCase):
    def setUp(self):
        self.id=uuid.uuid4().hex
        self.a=session.Assistant(Mock(),self.id,tmp,Mock())
        self.a.voice=False
        self.a.brain.exchange.return_value=dict(kind='reply',text='fixture',context={'turn':1})
    def test_entry(self):
        self.assertIn('web_server.py',(R.parent/'Jarvis-Web.cmd').read_text())
        self.assertEqual(web.ENDPOINT.parent,tmp/'.openjarvis')
        self.assertEqual(self.a.mode,'idle')
    def test_wake_sleep(self):
        a=self.a
        session.wake_listener.listen.return_value=True
        self.assertEqual(a.next_input()[0],'wake')
        a.welcome()
        a.window.show.assert_called_once()
        self.assertTrue(a.awake)
        a.command('Good bye Jarvis')
        a.window.close.assert_called_once()
        self.assertFalse(a.awake)
    def test_voice_typed(self):
        a=self.a
        a.awake=True
        a.hear=Mock(return_value='voice')
        a.command(a.next_input()[1])
        a.active=False
        self.assertTrue(a.submit(dict(action='command',text='typed')))
        a.command(a.next_input()[1])
        self.assertEqual([m['text'] for m in a.log],['voice','fixture','typed','fixture'])
        self.assertEqual(a.context,{'turn':1})
    def test_reset(self):
        self.a.command('first')
        self.a.brain.exchange.return_value=dict(kind='reply',text='cleared',context={})
        self.a.command('clear conversation history')
        self.assertEqual((len(self.a.log),self.a.context),(2,{}))
    def test_recovery(self):
        self.a.command('test')
        self.assertEqual(session.Assistant(Mock(),self.id,tmp,Mock()).context,self.a.context)
        self.assertFalse(session.Assistant(Mock(),uuid.uuid4().hex,tmp,Mock()).log)
    def test_prompt(self):
        a=self.a
        a.brain.exchange.return_value=dict(kind='prompt',text='confirm')
        a.command('draft')
        self.assertTrue(a.prompt)
        self.assertFalse(a.submit(dict(action='command',text='send it',prompt='old')))
        b=session.Assistant(Mock(),self.id,tmp,Mock())
        self.assertFalse(b.prompt)
        self.assertIn('discarded',b.log[-1]['text'])
    def test_corruption(self):
        self.a.path.write_bytes(b'corrupt')
        self.assertFalse(session.load(self.a.path))
    def test_log_limit(self):
        for i in range(140):self.a.append('user',str(i))
        self.assertEqual(len(self.a.log),128)
    def test_worker_exit(self):
        b=brain.Brain()
        b.worker=NS(stdin=io.BytesIO(),stdout=[])
        with self.assertRaises(BrokenPipeError):b.exchange('command')
    def test_worker_malformed(self):
        b=brain.Brain()
        b.worker=NS(stdin=io.BytesIO(),stdout=[b'JARVIS:eA=='])
        with self.assertRaises(ValueError):b.exchange('command')
    def test_worker_missing(self):
        with patch('brain.subprocess.Popen',side_effect=FileNotFoundError),self.assertRaises(FileNotFoundError):
            brain.Brain().start()
    def test_capture_exception(self):
        self.a.awake=True
        self.a.hear=Mock(side_effect=RuntimeError)
        self.assertIsNone(self.a.next_input())
        self.assertFalse(self.a.awake)
    def test_long_poll(self):
        a=self.a
        rev=a.revision
        timer=threading.Timer(.05,lambda:a.update(mode='listening'))
        timer.start()
        self.assertEqual(a.snapshot(rev)['mode'],'listening')
        timer.join()
    def api(self,data,key='dummy',origin='http://local'):
        h=object.__new__(web.Handler)
        h.server=NS(session=self.a,host='local',token='dummy',grant_lock=threading.Lock(),grant='ticket',expires=time.monotonic()+2)
        self.a.window.title='fixture'
        h.connection=Mock()
        h.path='/api'
        raw=data if isinstance(data,bytes) else json.dumps(data).encode()
        h.headers={'Host':'local','Origin':origin,'Content-Type':'application/json','Content-Length':str(len(raw)),'Authorization':'Bearer '+key}
        h.rfile=io.BytesIO(raw)
        h.respond=Mock()
        h.do_POST()
        return h.respond.call_args.args
    def test_auth(self):
        self.assertEqual(self.api(dict(action='connect'),'ticket')[1]['key'],'dummy')
        self.assertEqual(self.api({},'wrong')[0],403)
        self.assertEqual(self.api({},origin='invalid')[0],403)
    def test_bad_payloads(self):
        for x in (b'{',b' '*32769,[],dict(action='unknown'),dict(action='command',text='')):
            self.assertEqual(self.api(x)[0],400)
    def test_submission(self):
        cmd=dict(action='command',text='test')
        self.assertEqual(self.api(cmd)[0],200)
        self.assertEqual(self.api(cmd)[0],409)
    def test_resync(self):
        self.api(dict(action='voice',enabled=True))
        self.assertTrue(self.api(dict(action='sync',since=-1))[1]['voice'])
        self.a.update(mode='speaking')
        self.assertEqual(self.api(dict(action='sync',since=-2))[1]['mode'],'speaking')

class Google(unittest.TestCase):
    def read(self,kind,data=None,auth=True,error=None):
        out=io.StringIO()
        req=Mock()
        req.get.return_value.json.return_value=data
        req.get.side_effect=error
        stream=json.dumps(dict(scopes=google.SCOPES)) if auth else ''
        with patch.object(google,'Credentials'),patch.object(google,'AuthorizedSession',return_value=req),patch.object(sys,'stdin',io.StringIO(stream)),patch.object(sys,'argv',['fixture',kind,base64.b64encode(b'how many unread emails').decode()]),contextlib.redirect_stdout(out):
            runpy.run_path(str(R/'google_answer.py'))
        return json.loads(out.getvalue())
    def test_calendar(self):
        self.assertIn('All day Demo',self.read('Calendar',{'items':[dict(summary='Demo',start={})]})['answer'])
    def test_drive(self):
        self.assertIn('Example',self.read('Drive',{'files':[dict(name='Example')]})['answer'])
    def test_gmail(self):
        self.assertIn('7 unread',self.read('Gmail',dict(messagesUnread=7))['answer'])
    def test_briefing(self):
        self.assertIn('Gmail is unavailable',self.read('Briefing',error=TimeoutError)['answer'])
    def test_missing_auth(self):
        self.assertIn('error',self.read('Drive',auth=False))
    def test_expired(self):
        from google.auth.exceptions import RefreshError
        self.assertEqual(self.read('Gmail',error=RefreshError)['error'],'RefreshError')
    def test_timeout(self):
        self.assertEqual(self.read('Drive',error=TimeoutError)['error'],'TimeoutError')

class Report(unittest.TestResult):
    def addSuccess(self,t):print('PASS',t._testMethodName)
    def addFailure(self,t,e):
        print('FAIL',t._testMethodName)
        super().addFailure(t,e)
    def addError(self,t,e):
        print('FAIL',t._testMethodName)
        super().addError(t,e)
    def addSkip(self,t,reason):print('SKIPPED',t._testMethodName)
    def addExpectedFailure(self,t,e):
        if e[0] is AssertionError and str(e[1])=='stranded':
            print('XFAIL-AUD-04',t._testMethodName)
        else:self.addError(t,e)
report=Report()
unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__]).run(report)
print('DONE')
sys.exit(int(not report.wasSuccessful()))
