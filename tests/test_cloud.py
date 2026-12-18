"""Real player protocol and simulated DeepSeek. No account or outbound network."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from http.client import HTTPConnection
import io
import json
from pathlib import Path
import secrets
import sys
import tempfile
import unittest
from unittest.mock import patch

import test_hall as f
import deepseek as ds

if (Path(__file__).resolve().parents[1]/'windows'/'player.py').exists():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'windows'))
import player


class Endpoint(f.Model):
    def output(self, raw, kind='application/json'):
        if kind=='text/event-stream':
            private = self.server.marker
            raw = b''.join(b'data: '+f.encode(dict(choices=[dict(index=0,delta=dict(reasoning_content=item))]))+
                           b'\n\n' for item in (private[:10], private[10:])) + raw
        super().output(raw,kind)

    def do_GET(self):
        self.server.reads.append((self.path, self.headers.get('Authorization')))
        if self.server.status != 200:
            self.send_error(self.server.status, self.headers.get('Authorization'))
        else:
            self.output(f.encode(dict(data=[dict(id=n,effort={'supported_levels': self.server.levels})
                                            for n in self.server.names])))

    def do_POST(self):
        if self.server.status != 200:
            self.send_error(self.server.status, self.headers.get('Authorization'))
        elif self.path != '/chat/completions':
            self.send_error(404)
        else:
            super().do_POST()


class Cloud(unittest.TestCase):
    server = f.TestIntegration.server
    turn = f.TestIntegration.turn
    lookup = f.TestIntegration.lookup
    fetch = f.TestIntegration.fetch

    def setUp(self):
        self.api = self.server(Endpoint)
        self.api.status = 200
        self.api.requests, self.api.reads = [], []
        self.api.names = [ds.PRO, 'unknown', *ds.FLASH]
        self.api.levels = ['low', 'high', 'max']
        self.api.marker = secrets.token_hex(20)
        self.key = secrets.token_hex(20)
        self.events = []
        self.config = dict(action='list', provider='deepseek', key=self.key, limit=100)
        def direct(host, timeout):
            self.assertEqual(host, 'api.deepseek.com')
            return HTTPConnection(f.HOST, self.api.server_port, timeout=4)
        mock = patch.object(ds, 'HTTPSConnection', direct)
        mock.start()
        self.addCleanup(mock.stop)

    def provider(self, limit=100):
        return ds.DeepSeek(self.key, limit, lambda k,v:self.events.append((k,v)))

    def test_list_without_local_backend(self):
        output = io.StringIO()
        with redirect_stdout(output), patch.object(player, 'connection', side_effect=AssertionError):
            player.run(self.config.copy())
        self.assertEqual(output.getvalue().splitlines(), [
            'MODEL deepseek-flash','LEVELS deepseek-flash low,high,max',
            'MODEL deepseek-v4-pro','LEVELS deepseek-v4-pro low,high,max'])
        self.assertEqual(self.api.reads, [('/models', 'Bearer '+self.key)])
        self.assertFalse(self.api.requests)
        self.api.names = ['unrecognized']
        with self.assertRaises(ds.CloudError):
            player.run(self.config.copy())

    def test_paid_route_never_falls_back(self):
        for code in [301, 401, 402, 403, 429, 503]:
            self.api.status = code
            with self.assertRaisesRegex(ds.CloudError, str(code)) as err:
                player.run(self.config.copy())
            self.assertNotIn(self.key, str(err.exception))
        with self.assertRaises(ValueError):
            player.run(dict(self.config, provider='local', port=8000))
        with self.assertRaises(ds.CloudError):
            player.run(dict(self.config, key=' '))
        with self.assertRaises(ds.CloudError):
            player.run(dict(self.config, limit=0))
        self.assertEqual(len(self.api.reads),6)
        self.assertFalse(self.api.requests)

    def test_mayor_and_ten_advisors(self):
        self.check_meeting('off','off')

    def test_mayor_and_advisors_independent(self):
        self.check_meeting('max','low')

    def test_advisors_follow_mayor(self):
        self.check_meeting('high','same')

    def test_advisors_only(self):
        self.check_meeting('off','high')

    def test_reject_invalid_or_unavailable(self):
        self.api.levels = ['low','high']
        for field in ['mayorEffort','advisorEffort']:
            for choice in ['max','xhigh','invalid']:
                config=dict(self.config,action='play',city=f.CITY,model=ds.PRO)
                config[field]=choice
                with self.assertRaises(ds.CloudError):
                    player.run(config)
        self.assertFalse(self.api.requests)

    def check_meeting(self, mayor, advisors):
        self.config.update(mayorEffort=mayor,advisorEffort=advisors)
        if advisors=='same':
            advisors=mayor
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        with player.route(self.config.copy()) as (port, tunnel, cloud, models):
            self.assertIsNone(port)
            self.assertIsNone(tunnel)
            with patch.object(player,'report',lambda k,v:self.events.append((k,v))):
                cloud.notify = player.report
                self.s=player.PlayerSession(Path(tmp.name),models[0],port,True,cloud)
                self.addCleanup(self.s.close)
                self.s.arm()
                self.http=self.server(f.Handler)
                self.http.session=self.s
                self.run=secrets.token_hex(16)
                result=f.TestIntegration.meeting(self)
                self.assertEqual(result['model'],'deepseek')
                self.assertEqual(result['cloudModel'],models[0])
                self.assertEqual((result['cloudUsed'], result['cloudLimit']), (12, 100))
                self.assertEqual((result['mayorEffort'],result['advisorEffort']),(mayor,advisors))
                self.assertEqual(result['meetings'][0]['model'],'deepseek')
                self.assertEqual(cloud.count,12)
                self.assertEqual(len(self.api.requests),12)
                self.assertEqual(sum('tools' in body for body,_ in self.api.requests),2)
                for body, auth in self.api.requests:
                    self.assertEqual(auth, 'Bearer '+self.key)
                    self.assertEqual(body['model'], 'deepseek-flash')
                    effort = mayor if 'tools' in body else advisors
                    self.assertEqual(body['thinking'], {'type':'disabled' if effort=='off' else 'enabled'})
                    self.assertEqual(body.get('reasoning_effort'),None if effort=='off' else effort)
                    if 'tools' not in body and effort!='off':
                        self.assertGreater(body['max_tokens'],1024)
                    self.assertNotIn('chat_template_kwargs',body)
                    self.assertNotIn(self.s.secret,json.dumps(body))
                    self.assertNotIn(self.key,json.dumps(body))
                self.assertNotIn(self.key,json.dumps([result,self.events]))
                followup=self.api.requests[-1][0]['messages']
                found=[m.get('reasoning_content') for m in followup if m.get('role')=='assistant']
                self.assertEqual(found, [self.api.marker if mayor!='off' else None])
                self.assertNotIn(self.api.marker,json.dumps([result,self.events]))
                self.assertFalse(any(self.api.marker.encode() in p.read_bytes() for p in Path(tmp.name).rglob('*') if p.is_file()))
                self.assertNotIn(self.key.encode(),self.fetch('/'))
                self.assertFalse(any(self.key.encode() in p.read_bytes() for p in Path(tmp.name).rglob('*') if p.is_file()))

    def test_private_fields_not_forwarded_to_game(self):
        class Stream(io.BytesIO):
            headers={}
        history=ds.ToolHistory()
        raw=f.encode(dict(choices=[dict(delta=dict(reasoning_content=self.api.marker),finish_reason=None)]))
        frame=f.encode(dict(choices=[dict(delta=dict(content='decision'),finish_reason='stop')]))
        result=b''.join(ds.PublicResponse(Stream(b'data: '+raw+b'\n\ndata: '+frame+b'\n\ndata: [DONE]\n\n'),history))
        self.assertIn(b'decision',result)
        self.assertNotIn(b'reasoning',result)
        self.assertNotIn(self.api.marker.encode(),result)
        previous=dict(role='assistant',content='decision',reasoning_content=self.key)
        data=dict(tools=[dict(type='function')],messages=[previous])
        self.assertIn(self.api.marker.encode(),ds.payload(ds.PRO,data,'high',history))
        self.assertNotIn(self.key.encode(),ds.payload(ds.PRO,data,'high',history))
        self.assertNotIn(self.api.marker.encode(),ds.payload(ds.PRO,data,'high',ds.ToolHistory()))
        reply=f.encode(dict(choices=[dict(message=previous,finish_reason='stop')]))
        self.assertNotIn(self.key.encode(),ds.PublicResponse(Stream(reply),None).read())

    def test_parallel_budget(self):
        cloud = self.provider(4)
        def request(_):
            try:
                with cloud.completion(ds.PRO, dict(messages=[]), 3, lambda:True) as response:
                    response.read()
                    return 1
            except (RuntimeError,ds.CloudError):
                return 0
        with ThreadPoolExecutor(max_workers=10) as pool:
            self.assertEqual(sum(pool.map(request,range(20))),4)
        self.assertEqual(len(self.api.requests),4)
        self.assertEqual(sum(k=='ERROR' for k,v in self.events),1)
        self.assertIn('上限',cloud.failure)

    def test_stop_after_balance_error(self):
        self.api.status=402
        cloud=self.provider()
        with self.assertRaises(ds.CloudError):
            with cloud.completion(ds.PRO,dict(messages=[]),3,lambda:True):
                self.fail()
        self.assertIn('余额',cloud.failure)
        self.assertNotIn(self.key,str(self.events))
        with self.assertRaises(RuntimeError):
            with cloud.completion(ds.PRO,dict(messages=[]),3,lambda:True):
                self.fail()
        self.assertEqual(cloud.count,1)

    def test_only_text_and_tool_context(self):
        body=json.loads(ds.payload(ds.PRO,dict(messages=[
            dict(role='developer',content='Context'),
            dict(role='user',content=[dict(type='image_url',image_url=self.key),dict(type='text',text='city')]),
            dict(role='assistant',reasoning_content=self.key,tool_calls=[
                dict(id='x',function=dict(name='city',arguments='{}'))]),
            dict(role='tool',tool_call_id='x',content='ok')],model='tampered',key=self.key)))
        self.assertEqual(body['model'],ds.PRO)
        self.assertEqual(body['messages'][0]['role'],'system')
        self.assertEqual(body['messages'][1]['content'],'city')
        self.assertEqual(body['messages'][3]['tool_call_id'],'x')
        self.assertNotIn(self.key,json.dumps(body))
