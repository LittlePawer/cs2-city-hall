"""Integration checks on loopback. No game, live model, save or account required."""
from contextlib import closing
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import tempfile
from threading import Thread
import time
import unittest
import uuid

from cityhall import Session, Handler, HOST, ALIAS, CITY, encode
from roadmap import Roadmap
from council import ROLES
from pack import assemble
from rehearsal import example

BASE = dict(cash=115000, population=530, balance=10, income=60, tax=45, loan=0,
            interest=0, upkeep=50, powerServed=10, powerNeed=10, paused=True,
            water=dict(freshCapacity=40, freshConsumption=20, sewageCapacity=40, sewageConsumption=20))


class Model(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self,*args):
        pass

    def do_GET(self):
        self.output(encode(dict(data=[dict(id='model')])))

    def output(self,raw,kind='application/json'):
        self.send_response(200)
        self.send_header('Content-Type',kind)
        self.send_header('Content-Length',str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self):
        obj=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.requests.append((obj,self.headers.get('Authorization')))
        if not obj.get('stream'):
            statement=dict(title='先核实需求',stance='建议',advice='留意低密住宅',check='查看入住')
            self.output(encode(dict(choices=[dict(finish_reason='stop',
                message=dict(content=json.dumps(statement)))])))
            return
        if 'councilReferenceOnly' in json.dumps(obj):
            delta=dict(content='【裁决】采纳财政局。先看入住。')
            finish='stop'
        else:
            delta=dict(tool_calls=[dict(index=0,id='advance01',function=dict(
                name='set_simulation',arguments='{"action":"advance","hours":2}'))])
            finish='tool_calls'
        items=[dict(choices=[dict(delta=delta,finish_reason=finish)]),dict(choices=[])]
        self.output(b''.join(b'data: '+encode(item)+b'\n\n' for item in items)+
                    b'data: [DONE]\n\n','text/event-stream')


class TestIntegration(unittest.TestCase):
    def server(self,handler):
        class LocalHTTP(ThreadingHTTPServer):
            request_queue_size=32
        server=LocalHTTP((HOST,0),handler)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        Thread(target=server.serve_forever,args=(.03,),daemon=True).start()
        return server

    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.model=self.server(Model)
        self.model.requests=[]
        self.s=Session(Path(tmp.name),'model',self.model.server_port)
        self.addCleanup(self.s.close)
        self.s.check()
        self.s.arm()
        self.http=self.server(Handler)
        self.http.session=self.s
        self.run=uuid.uuid4().hex

    def fetch(self,path,body=None,headers=None,expect=200):
        with closing(HTTPConnection(HOST,self.http.server_port,timeout=6)) as conn:
            conn.request('POST' if body is not None else 'GET',path,
                encode(body) if body is not None else None,{'Content-Type':'application/json',**(headers or {})})
            with conn.getresponse() as response:
                data=response.read()
                self.assertEqual(response.status,expect)
                if data and response.headers.get_content_type()=='application/json':
                    return json.loads(data)
                return data

    def test_video_needs_explicit_same_origin_request_and_optional_runtime(self):
        headers={'X-City-Hall':'live-v1','Sec-Fetch-Site':'same-origin','Sec-Fetch-Dest':'empty'}
        self.fetch('/video', expect=403)
        for k,v in [('Origin','https://example.invalid'),('Host','example.invalid'),
                    ('Sec-Fetch-Dest','image'),('Sec-Fetch-Site','cross-site'),('X-City-Hall','')]:
            self.fetch('/video', headers={**headers,k:v}, expect=403)
        self.fetch('/video',headers=headers,expect=503)
        self.s.stop.touch()
        self.fetch('/video',headers=headers,expect=403)

    def lookup(self,**kwargs):
        return self.fetch('/lookup',dict(city=CITY,run=self.run,id=uuid.uuid4().hex,**kwargs),
                          {'X-Council':self.s.secret})

    def turn(self,token,name,result):
        req=dict(model=ALIAS,stream=True,tools=[dict(type='function',function=dict(name=name,parameters=dict(type='object')))],messages=[
            dict(role='user',content='Please manage this test city.'),
            dict(role='assistant',tool_calls=[dict(id=token,function=dict(name=name,arguments='{}'))]),
            dict(role='tool',tool_call_id=token,content=json.dumps(result))])
        answer=self.fetch('/v1/chat/completions',req,{'Authorization':'Bearer '+self.s.secret})
        self.assertIn(b'[DONE]',answer)

    def meeting(self):
        result=self.lookup(query='residential opening',snapshot=BASE)
        self.assertTrue(result['documents'])
        self.turn('lookup01','search_city_guides',result)
        for _ in range(160):
            rows=self.fetch('/state')['meetings']
            if rows and all(a['status']=='ready' for a in rows[0]['advisors'].values()):
                break
            time.sleep(.025)
        self.assertEqual(set(rows[0]['advisors']),set(ROLES))
        self.assertEqual(sum(a['status']=='ready' for a in rows[0]['advisors'].values()),10)
        end=self.lookup(tool='set_simulation',snapshot=dict(BASE,population=555),data={'hours':2})
        self.turn('advance01','set_simulation',dict(completed=True,targetReached=True,referenceOnly=end))
        state=self.fetch('/state')
        row=state['meetings'][0]
        self.assertEqual(row['phase'],'done')
        self.assertEqual(row['adopted'],['finance'])
        self.assertEqual(row['after']['population'],555)
        self.assertEqual(state['roadmap']['receipts'],1)
        self.assertNotIn(self.s.secret,json.dumps(state))
        return state

    def test_city_to_meeting_to_mayor(self):
        self.meeting()
        self.assertTrue(all(auth is None and item['model']=='model' for item,auth in self.model.requests))
        self.assertEqual(len(self.model.requests),12)

    def test_permissions_and_stop(self):
        self.fetch('/lookup',{},expect=403)
        self.fetch('/v1/chat/completions',{},expect=403)
        self.fetch('/state',headers={'Host':'example.invalid'},expect=403)
        self.fetch('/style',{},headers={'Origin':'https://example.invalid'},expect=403)
        self.fetch('/model',{},expect=404)
        self.assertEqual(len(self.model.requests),0)
        self.s.stop.touch()
        self.fetch('/state',expect=403)

    def test_style(self):
        hdr={'X-City-Hall':'style-v1','Origin':'http://127.0.0.1:'+str(self.http.server_port)}
        body=dict(style='aggressive',rev=self.fetch('/state')['styleRev'])
        self.fetch('/style',body,headers=hdr,expect=204)
        self.assertEqual(self.fetch('/state')['style'],'aggressive')
        self.fetch('/style',body,headers=hdr,expect=409)

    def test_manuals(self):
        docs=self.lookup(operation='read',args={'ids':['cs2-first-block','cs2-treasury']})
        self.assertEqual(len(docs['documents']),2)
        self.assertIn('error',self.lookup(operation='read',args={'ids':['../private']}))


class TestGoals(unittest.TestCase):
    def test_triplicate_and_deficit(self):
        goals=Roadmap()
        city=dict(BASE,shortages=[])
        for key in 'aa':
            goals.accept(key*32,city)
        self.assertEqual(goals.confirmations,1)
        goals.accept('b'*32,dict(city,balance=-1))
        self.assertEqual(goals.confirmations,0)
        for key in 'cde':
            goals.accept(key*32,city)
        self.assertEqual(goals.target,800)

    def test_reproducible_demo(self):
        file=Path(__file__).resolve().parents[1]/'demo.html'
        self.assertEqual(file.read_text('utf8'),assemble(example()))


if __name__ == '__main__':
    unittest.main()
