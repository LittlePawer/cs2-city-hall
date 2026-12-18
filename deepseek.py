"""Opt-in DeepSeek transport. The launcher supplies one credential via stdin."""
from collections import OrderedDict
from contextlib import closing, contextmanager
from hashlib import sha256
from http.client import HTTPSConnection, HTTPException
import json
import re
from threading import Lock

HOST = 'api.deepseek.com'
FLASH = ('deepseek-flash', 'deepseek-v4-flash')
PRO = 'deepseek-v4-pro'
LEVELS = ('low', 'high', 'max')


class CloudError(Exception):
    """Only fixed, player-safe messages may leave this module."""


def check_status(code):
    if code == 200:
        return
    reason = {
        400: '请求格式或上下文长度不符合模型要求。',
        401: '密钥无效或已撤销，请重新填写官方 API Key。',
        402: '账户余额不足，请检查开放平台余额。',
        403: '账户无权访问，请检查密钥权限。',
        422: '模型无法处理当前消息或工具参数。',
        429: '请求受到限流，请稍后再试。',
    }.get(code, '接口暂不可用，请稍后再试。')
    raise CloudError('DeepSeek HTTP %d。%s' % (code, reason))


class ToolHistory:
    """Private, bounded protocol state scoped to one mayor run."""
    def __init__(self):
        self.items = OrderedDict()
        self.lock = Lock()
        self.size = 0

    @staticmethod
    def identity(calls, text):
        # AIRI can reserialize arguments and omit whitespace. The provider's
        # tool IDs survive that round trip. Text-only turns have no such ID.
        ids = [c.get('id') for c in calls if c.get('id')]
        value = ('calls', ids) if ids else ('text', text.strip())
        return sha256(json.dumps(value, ensure_ascii=False).encode()).digest()

    def lookup(self, msg):
        identity = self.identity(msg.get('tool_calls', []), msg['content'])
        with self.lock:
            return self.items.get(identity, b'').decode()

    def remember(self, calls, text, protocol):
        if not protocol or not (calls or text.strip()):
            return
        identity = self.identity(calls, text)
        raw = protocol.encode()
        with self.lock:
            self.size -= len(self.items.pop(identity, b''))
            self.items[identity] = raw
            self.size += len(raw)
            while len(self.items) > 512 or self.size > 16 * 1024 * 1024:
                self.size -= len(self.items.popitem(last=False)[1])


class PublicResponse:
    """Keep DeepSeek tool continuation fields inside the relay, never in AIRI."""
    def __init__(self, response, history):
        self.response = response
        self.headers = response.headers
        self.history = history
        self.parts, self.text, self.ids = [], [], {}

    def filter(self, obj):
        for choice in obj.get('choices', []):
            part = choice.get('delta') or choice.get('message') or {}
            private = part.pop('reasoning_content', None)
            part.pop('reasoning', None)
            if self.history is None or choice.get('index', 0) != 0:
                continue
            if isinstance(private, str):
                self.parts.append(private)
            if isinstance(part.get('content'), str):
                self.text.append(part['content'])
            for i, call in enumerate(part.get('tool_calls') or []):
                if call.get('id'):
                    self.ids[call.get('index', i)] = {'id':call['id']}
            if choice.get('finish_reason') in ('stop', 'tool_calls'):
                self.history.remember([self.ids[i] for i in sorted(self.ids)],
                                      ''.join(self.text), ''.join(self.parts))
                self.history = None
                self.parts.clear()
        return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode()

    def read(self, limit=-1):
        raw = self.response.read() if limit < 0 else self.response.read(limit)
        return self.filter(json.loads(raw))

    def __iter__(self):
        for line in self.response:
            if not line.startswith(b'data:') or line[5:].strip() in (b'', b'[DONE]'):
                yield line
                continue
            yield b'data: ' + self.filter(json.loads(line[5:])) + b'\n'


def payload(model, data, effort='off', history=None):
    # The game always uses a loopback alias. Forward only text and tool protocol
    # fields. Never trust client credentials, template options or private fields.
    messages = []
    for item in data['messages']:
        role = item['role']
        text = item.get('content')
        if isinstance(text, list):
            text = '\n'.join(part['text'] for part in text if part.get('type') == 'text')
        msg = dict(role='system' if role == 'developer' else role, content=text or '')
        if role == 'tool':
            msg['tool_call_id'] = item['tool_call_id']
        if role == 'assistant' and item.get('tool_calls'):
            msg['tool_calls'] = [
                dict(id=call['id'], type='function',
                     function=dict(name=call['function']['name'], arguments=call['function']['arguments']))
                for call in item['tool_calls']]
        if role == 'assistant' and data.get('tools') and effort != 'off':
            msg['reasoning_content'] = history.lookup(msg) if history else ''
        messages.append(msg)
    body = dict(model=model, messages=messages, stream=data.get('stream') is True,
                thinking={'type': 'disabled'})
    if effort != 'off':
        body.update(thinking={'type': 'enabled'}, reasoning_effort=effort)
    if data.get('tools'):
        body['tools'] = data['tools']
        if data.get('tool_choice'):
            body['tool_choice'] = data['tool_choice']
    if (data.get('response_format') or {}).get('type') == 'json_object':
        body['response_format'] = {'type': 'json_object'}
    if body['stream']:
        body['stream_options'] = {'include_usage': True}
    count = data.get('max_tokens')
    short = 'response_format' in body and not body.get('tools')
    # Thinking shares the generation budget with the final JSON/tool call.
    ceilings = {'off': (1024,8192), 'low': (4096,8192),
                'high': (8192,16384), 'max': (16384,32768)}
    ceiling = ceilings[effort][0 if short else 1]
    body['max_tokens'] = min(count, ceiling) if type(count) is int and count > 0 else ceiling
    return json.dumps(body, ensure_ascii=False, allow_nan=False).encode()


class DeepSeek:
    def __init__(self, key, limit, notify, mayor='off', advisors='off'):
        if not isinstance(key, str) or not re.fullmatch(r'[!-~]{12,512}', key.strip()):
            raise CloudError('请填写完整的 DeepSeek 官方 API Key。')
        if type(limit) is not int or not 1 <= limit <= 10000:
            raise CloudError('本次请求上限需在 1 到 10000 之间。')
        if advisors == 'same':
            advisors = mayor
        if any(v not in ('off', *LEVELS) for v in (mayor, advisors)):
            raise CloudError('请重新选择 DeepSeek 思考强度。')
        self.mayor, self.advisors = mayor, advisors
        self.history = ToolHistory()
        self.levels = {}
        self._key = key.strip()
        self.limit = limit
        self.notify = notify
        self.lock = Lock()
        self.count = 0
        self.failure = ''

    @contextmanager
    def _send(self, body=None, timeout=15):
        # stdlib HTTPSConnection verifies the certificate and never follows
        # redirects. No URL, hostname or HTTP header comes from a game request.
        headers = {'Authorization': 'Bearer ' + self._key, 'Content-Type': 'application/json'}
        try:
            with closing(HTTPSConnection(HOST, timeout=timeout)) as conn:
                if body is None:
                    conn.request('GET', '/models', headers=headers)
                else:
                    conn.request('POST', '/chat/completions', body, headers)
                with conn.getresponse() as response:
                    check_status(response.status)
                    yield response
        except (HTTPException, OSError):
            raise CloudError('DeepSeek 连接中断，请检查网络与系统时间。未自动重试。') from None

    def models(self):
        with self._send() as res:
            try:
                ids = {}
                for entry in json.loads(res.read(1048576))['data']:
                    offered = (entry.get('effort') or {}).get('supported_levels', list(LEVELS))
                    if not isinstance(offered, list):
                        raise TypeError
                    ids[entry['id']] = tuple(level for level in LEVELS if level in offered)
            except (KeyError, TypeError, ValueError, AttributeError):
                raise CloudError('DeepSeek 未返回有效的模型列表。') from None
        names = [m for m in FLASH if m in ids][:1] + ([PRO] if PRO in ids else [])
        if not names:
            raise CloudError('未找到支持的 DeepSeek 模型。请检查账户权限或升级启动器。')
        self.levels = {name:ids[name] for name in names}
        return names

    def check_efforts(self, model):
        available = self.levels.get(model, LEVELS)
        if any(v != 'off' and v not in available for v in (self.mayor, self.advisors)):
            raise CloudError('当前模型不支持所选思考强度，请重新检测并选择。')

    @contextmanager
    def completion(self, model, data, timeout, active, *, advisor=False):
        self.check_efforts(model)
        effort = self.advisors if advisor else self.mayor
        history = self.history if not advisor and effort != 'off' and data.get('tools') else None
        packet = payload(model, data, effort, history)
        try:
            with self.lock:
                if self.failure or not active():
                    raise RuntimeError('expired')
                if self.count >= self.limit:
                    raise CloudError('已达本次 %d 次请求上限，市长已停止。' % self.limit)
                self.count += 1
                self.notify('USAGE', '%d/%d' % (self.count, self.limit))
            with self._send(packet, timeout) as response:
                yield PublicResponse(response, history)
        except CloudError as error:
            with self.lock:
                if not self.failure:
                    self.failure = str(error)
                    self.notify('ERROR', self.failure)
            raise
