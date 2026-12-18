"""Opt-in DeepSeek transport. The launcher supplies one credential via stdin."""
from contextlib import closing, contextmanager
from http.client import HTTPSConnection, HTTPException
import json
import re
from threading import Lock

HOST = 'api.deepseek.com'
FLASH = ('deepseek-flash', 'deepseek-v4-flash')
PRO = 'deepseek-v4-pro'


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


def payload(model, data):
    # The game always uses a loopback alias. Forward only text and tool protocol
    # fields, never client credentials, template options or reasoning history.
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
        messages.append(msg)
    body = dict(model=model, messages=messages, stream=data.get('stream') is True,
                thinking={'type': 'disabled'})
    if data.get('tools'):
        body['tools'] = data['tools']
        if data.get('tool_choice'):
            body['tool_choice'] = data['tool_choice']
    if (data.get('response_format') or {}).get('type') == 'json_object':
        body['response_format'] = {'type': 'json_object'}
    if body['stream']:
        body['stream_options'] = {'include_usage': True}
    count = data.get('max_tokens')
    ceiling = 1024 if 'response_format' in body and not body.get('tools') else 8192
    body['max_tokens'] = min(count, ceiling) if type(count) is int and count > 0 else ceiling
    return json.dumps(body, ensure_ascii=False, allow_nan=False).encode()


class DeepSeek:
    def __init__(self, key, limit, notify):
        if not isinstance(key, str) or not re.fullmatch(r'[!-~]{12,512}', key.strip()):
            raise CloudError('请填写完整的 DeepSeek 官方 API Key。')
        if type(limit) is not int or not 1 <= limit <= 10000:
            raise CloudError('本次请求上限需在 1 到 10000 之间。')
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
                ids = {entry['id'] for entry in json.loads(res.read(1048576))['data']}
            except (KeyError, TypeError, ValueError):
                raise CloudError('DeepSeek 未返回有效的模型列表。') from None
        names = [m for m in FLASH if m in ids][:1] + ([PRO] if PRO in ids else [])
        if not names:
            raise CloudError('未找到支持的 DeepSeek 模型。请检查账户权限或升级启动器。')
        return names

    @contextmanager
    def completion(self, model, data, timeout, active):
        packet = payload(model, data)
        try:
            with self.lock:
                if self.failure or not active():
                    raise RuntimeError('expired')
                if self.count >= self.limit:
                    raise CloudError('已达本次 %d 次请求上限，市长已停止。' % self.limit)
                self.count += 1
                self.notify('USAGE', '%d/%d' % (self.count, self.limit))
            with self._send(packet, timeout) as response:
                yield response
        except CloudError as error:
            with self.lock:
                if not self.failure:
                    self.failure = str(error)
                    self.notify('ERROR', self.failure)
            raise
