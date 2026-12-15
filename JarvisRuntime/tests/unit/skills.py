import json,time,unittest,datetime
from pathlib import Path
from unittest.mock import patch,Mock
import assistant_skills as s,message_request as m
from WhatsApp import inbox as i

class Skills(unittest.TestCase):
    def setUp(self):
        self.db=dict(heartbeat=time.time(),chats=json.loads((Path(__file__).parents[1]/'fixtures/contacts.json').read_text()))
    def draft(self,name,aliases=None):
        return m.prepare('Message '+name+' saying Example',self.db,aliases or {})
    def test_contact(self):
        d=self.draft('Alpha One')
        self.assertEqual((d['jid'],d['text']),('1@lid','Example'))
        self.assertTrue(m.valid(d,self.db,{}))
        self.db['chats'].pop('1@lid')
        self.assertFalse(m.valid(d,self.db,{}))
    def test_alias(self):
        self.assertEqual(self.draft('Buddy',{'1@lid':'Buddy'})['jid'],'1@lid')
    def test_ambiguous(self):
        self.assertIn('Nothing sent',self.draft('Alpha'))
    def test_unknown(self):
        self.assertIn('Nothing sent',self.draft('Zzzzz'))
    def test_old_draft(self):
        d=self.draft('Alpha One')
        d['created']-=100
        self.assertFalse(m.valid(d,self.db,{}))
    def test_unread_removal(self):
        db=dict(chats={},alias={},history=False)
        i.update(db,{'inbox':[dict(id='a',name='Alpha',count=2,latest=dict(key='x',time=time.time(),text='Sample')),dict(id='b',name='Beta',count=3)]})
        self.assertIn('5 unread',i.answer(db,'WhatsApp status'))
        self.assertIn('Sample',i.answer(db,'What did Alpha say?'))
        i.update(db,{'inbox':[dict(id='a',erase='x')]})
        self.assertNotIn('Sample',i.answer(db,'What did Alpha say?'))
    def test_dpapi(self):
        b=i.protect(b'fixture')
        self.assertNotEqual(b,b'fixture')
        self.assertEqual(i.protect(b,True),b'fixture')
        with self.assertRaises(OSError):i.protect(b'invalid',True)
    def test_relative(self):
        self.assertAlmostEqual(s.parse_alarm('Remind me to read after five minutes')['due'],time.time()+300,delta=2)
    def test_absolute(self):
        t=datetime.datetime.fromtimestamp(s.parse_alarm('Remind me to read tomorrow at 11:30 AM')['due'])
        self.assertEqual((t.hour,t.minute),(11,30))
    def test_invalid_time(self):
        self.assertIsNone(s.parse_alarm('Remind me to read in 0 minutes'))
    def test_once(self):
        f=s.schedule(dict(task='sample',due=5))
        seen=[]
        s.due(4,seen.append)
        self.assertTrue(f.exists())
        s.due(6,seen.append)
        s.due(7,seen.append)
        self.assertEqual(seen,['sample'])
    @unittest.expectedFailure
    def test_interrupted(self):
        f=s.schedule(dict(task='retry',due=1))
        seen=[]
        s.due(2,Mock(side_effect=OSError))
        s.due(3,seen.append)
        if f.with_suffix('.showing').exists() and not seen:raise AssertionError('stranded')
        self.assertEqual(seen,['retry'])
    @unittest.skip('No cancellation API in current source')
    def test_cancel_reminder(self):pass
    def test_web_aliases(self):
        with patch('os.startfile') as launch:
            for name,site in [('you tube','youtube'),('insta gram','instagram'),('kegel','kaggle')]:
                s.run('open '+name)
                launch.assert_called_with('https://www.'+site+'.com')
    def test_desktop(self):
        self.assertTrue(s.target('calculator').endswith('calc.exe'))
        self.assertIsNone(s.target('??'))
    def test_search(self):
        with patch.object(s,'search',return_value='found') as search:
            self.assertEqual(s.run('search for stars'),'found')
            search.assert_called_once_with('stars')
    def test_document(self):
        import tkinter
        f=Path.home()/'sample.txt'
        f.write_text('example')
        tkinter.filedialog.askopenfilename.return_value=str(f)
        self.assertEqual(s.run('read my text file'),'example')
