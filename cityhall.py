"""Windows launcher for CS2 City Hall. No install, cloud account or public listener."""
import argparse
from contextlib import closing, contextmanager
from datetime import datetime
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import sys
import time

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT/'hall'), str(ROOT/'handbook')]
from council import Council, CITY, snapshot
import library_api
from meeting import PublicOutput, annotate
from pack import assemble
from local_video import LocalVideo
from turn import bureau, mayor_messages

HOST = '127.0.0.1'
PORT = 18739
ALIAS = 'city-hall-qwen'


def encode(item):
    return json.dumps(item, ensure_ascii=False, allow_nan=False).encode()


class Session:
    def __init__(self, path, model, port, tuning=False):
        if port is not None and (not 1024 <= port <= 65535 or port == PORT):
            raise ValueError('Select a local model port other than City Hall.')
        self.path, self.model, self.port, self.tuning = path, model, port, tuning
        self.secret = secrets.token_hex(16)
        self.owner = (self.secret,)
        self.active = path/'active'
        self.stop = path/'stop'
        self.db = path/'lessons.sqlite3'
        self.baseline = None
        self.hall = Council(self.ask, local_ask=self.ask)
        self.hall.reset(self.owner)
        self.page = assemble(None).encode('utf-8')
        self.video = LocalVideo(path)

    @contextmanager
    def request(self, data, timeout=450, *, advisor=False):
        # No environment proxy, redirects, configurable host, forwarded credentials or retry.
        if self.port is None:
            raise RuntimeError('No local model configured')
        conn = HTTPConnection(HOST, self.port, timeout=timeout)
        try:
            conn.request('POST', '/v1/chat/completions', encode(data),
                         {'Content-Type': 'application/json'})
            response = conn.getresponse()
            if response.status != 200:
                response.close()
                raise ConnectionError('Local model HTTP ' + str(response.status))
            with response:
                yield response
        finally:
            conn.close()

    def check(self):
        with closing(HTTPConnection(HOST, self.port, timeout=5)) as conn:
            conn.request('GET', '/v1/models')
            with conn.getresponse() as response:
                if response.status != 200 or self.model not in [
                    x.get('id') for x in json.loads(response.read(1048576))['data']]:
                    raise ValueError('Model not listed by the specified local server.')

    def running(self):
        try:
            return (not self.stop.exists() and time.time()-self.active.stat().st_mtime < 40
                    and self.active.read_text('ascii') == self.secret)
        except OSError:
            return False

    def arm(self):
        self.path.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.db)) as db:
            library_api.initialize(db)
        if self.active.exists() and time.time()-self.active.stat().st_mtime < 40:
            raise RuntimeError('A recent session exists. Stop it or wait for expiry.')
        self.stop.unlink(missing_ok=True)
        temp = self.path/'active.tmp'
        temp.write_text(self.secret, 'ascii')
        temp.replace(self.active)

    def close(self):
        try:
            if self.active.is_file() and self.active.read_text('ascii') == self.secret:
                self.active.unlink()
        finally:
            self.hall.close()

    def state_view(self):
        return self.hall.state_view()

    def lookup(self, body):
        if body.get('city') != CITY or not re.fullmatch('[a-f0-9]{32}', body.get('run','')):
            raise ValueError('Wrong session')
        with closing(sqlite3.connect(self.db, timeout=1)) as db, db:
            result = library_api.respond(db, body)
        state = snapshot(result.get('cityNow'))
        if state:
            self.baseline = (time.monotonic(), state)
        return result

    def settings(self, role):
        if not self.tuning:
            return {}
        effort, budget = bureau(role) if role else ('xhigh', None)
        opts = dict(reasoning_effort=effort, chat_template_kwargs=dict(
                    enable_thinking=True, reasoning_effort=effort))
        if budget is not None:
            opts['thinking_token_budget'] = budget
        return opts

    def ask(self, owner, role, messages, effort):
        if owner != self.owner or not self.running():
            raise RuntimeError('expired')
        req = dict(model=self.model, stream=False, messages=messages,
                   response_format={'type':'json_object'}, **self.settings(role))
        with self.request(req, timeout=180, advisor=True) as response:
            obj = json.loads(response.read(524288))
        choice = obj['choices'][0]
        if choice.get('finish_reason') != 'stop' or choice['message'].get('tool_calls'):
            raise ValueError('incomplete')
        return choice['message']['content'], (obj.get('usage') or {}).get('total_tokens',0)

    def mayor(self, body):
        if body.get('model') != ALIAS or not isinstance(body.get('messages'), list):
            raise ValueError('Wrong client')
        data = {k:v for k,v in body.items() if k in (
            'messages','tools','tool_choice','stream','stream_options','temperature','top_p',
            'max_tokens','response_format','parallel_tool_calls','stop')}
        data['model'] = self.model
        data.update(self.settings(None))
        out = None
        if data.get('tools') and data.get('stream') is True:
            fresh = None
            sample = self.baseline
            if sample and time.monotonic()-sample[0] < 240:
                fresh = dict(city=sample[1], at=datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
            annotate(data, self.hall, self.owner, baseline=fresh)
            data['messages'] = mayor_messages(data['messages'])
            out = PublicOutput()
            out.baseline = fresh
        return data, out


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(20)
        self.s = self.server.session
        self.host = HOST + ':' + str(self.server.server_port)
        self.sent = False

    def begin(self, status, mime, length=None):
        self.sent = True
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',
            "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "
            "connect-src 'self'; media-src blob:; img-src data:; frame-ancestors 'none'; base-uri 'none'")
        if length is not None:
            self.send_header('Content-Length',str(length))
        self.end_headers()

    def reply(self, status=200, result=None):
        data = encode(result) if result is not None else b''
        self.begin(status,'application/json; charset=utf-8',len(data))
        self.wfile.write(data)

    def allowed(self):
        return (self.headers.get('Host') == self.host and self.s.running()
                and self.headers.get('Origin') in (None,'http://'+self.host)
                and self.headers.get('Sec-Fetch-Site') in (None,'none','same-origin'))

    def do_GET(self):
        if not self.allowed():
            return self.reply(403)
        if self.path == '/':
            self.begin(200,'text/html; charset=utf-8',len(self.s.page))
            self.wfile.write(self.s.page)
        elif self.path == '/state':
            self.reply(200,self.s.state_view())
        elif self.path == '/video':
            self.s.video.stream(self)
        else:
            self.reply(404)

    def do_POST(self):
        if (not self.allowed() or self.headers.get_content_type() != 'application/json'
                or self.headers.get('Transfer-Encoding')):
            return self.reply(403)
        if self.path == '/style':
            ok = self.headers.get('X-City-Hall') == 'style-v1' and self.headers.get('Origin') == 'http://'+self.host
        elif self.path == '/lookup':
            ok = self.headers.get('X-Council') == self.s.secret
        elif self.path == '/v1/chat/completions':
            ok = self.headers.get('Authorization') == 'Bearer '+self.s.secret
        else:
            return self.reply(404)
        if not ok:
            return self.reply(403)
        try:
            n = int(self.headers.get('Content-Length','0'))
            if not 0 < n <= (64*1024*1024 if self.path.startswith('/v1/') else 65536):
                return self.reply(413)
            body = json.loads(self.rfile.read(n))
            if not isinstance(body,dict):
                return self.reply(400)
            if self.path == '/style':
                changed = self.s.hall.change_style(self.s.owner, body.get('style'), body.get('rev'))
                return self.reply(204 if changed else 409)
            if self.path == '/lookup':
                return self.reply(200, self.s.lookup(body))
            self.relay(body)
        except Exception as exc:
            print('Request stopped',type(exc).__name__,flush=True)
            if not self.sent:
                self.reply(502)

    def relay(self, body):
        data, out = self.s.mayor(body)
        with self.s.request(data) as res:
            if not data.get('stream'):
                result = json.loads(res.read(8388608))
                if not self.s.running():
                    return self.reply(409)
                return self.reply(200,result)
            if res.headers.get_content_type() != 'text/event-stream':
                return self.reply(502)
            self.begin(200,'text/event-stream; charset=utf-8')
            for line in res:
                if not self.s.running():
                    return
                if line.startswith(b'data:'):
                    raw = line[5:].strip()
                    if raw == b'[DONE]':
                        self.wfile.write(b'data: [DONE]\n\n')
                        return
                    if raw and out is not None:
                        out.add(json.loads(raw))
                        if out.finished:
                            out.publish(self.s.hall,self.s.owner)
                            out = None
                self.wfile.write(line)
                self.wfile.flush()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('command', choices=['check','play','stop','demo'])
    cli.add_argument('--port', type=int, default=8000, help='Local OpenAI-compatible model port')
    cli.add_argument('--model', help='Model ID returned by /v1/models')
    cli.add_argument('--qwen-tuning', action='store_true', help='Only for servers supporting xhigh and thinking_token_budget')
    cli.add_argument('--city', help='Confirm the exact experimental city to arm')
    args = cli.parse_args()
    if args.command=='demo':
        from rehearsal import example
        (ROOT/'demo.html').write_text(assemble(example()),encoding='utf8',newline='\n')
        print('Open demo.html')
        return
    if os.name != 'nt':
        cli.error('The live adapter currently targets Windows.')
    path = Path(os.environ['LOCALAPPDATA'])/'CS2-CityHall'
    if args.command=='stop':
        if path.is_dir():
            (path/'stop').touch()
        return
    if not args.model:
        cli.error('Specify --model with your local model ID')
    if args.command=='play' and args.city != CITY:
        cli.error('Use a separate test save. Confirm with --city '+CITY)
    session = Session(path,args.model,args.port,args.qwen_tuning)
    try:
        session.check()
        print('Model found. Tool calling and streaming still require a live test.')
        if args.command=='check':
            return
        with ThreadingHTTPServer((HOST,PORT),Handler) as server:
            server.session = session
            session.arm()
            server.timeout=1
            print(f'City Hall http://{HOST}:{PORT}/  |  {CITY}  |  Ctrl+C stops the session',flush=True)
            last = time.monotonic()
            while session.running():
                server.handle_request()
                if time.monotonic()-last >= 5 and session.running():
                    session.active.touch(exist_ok=True)
                    last=time.monotonic()
    except KeyboardInterrupt:
        pass
    finally:
        session.close()


if __name__=='__main__':
    main()
