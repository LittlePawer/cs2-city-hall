"""Private stdin protocol for the Windows launcher. Never accept shell strings."""
from contextlib import contextmanager, closing
import json
import os
from pathlib import Path
import re
import socket
import sqlite3
import subprocess
import sys
import time
import ctypes
import tempfile

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root if (root / 'cityhall.py').exists() else root.parent))
import cityhall as ch
from deepseek import CloudError, DeepSeek
import skill_store
from rehearsal import example


def report(kind, value):
    print(kind + ' ' + str(value).replace('\r',' ').replace('\n',' ')[:480], flush=True)


class PlayerSession(ch.Session):
    attached = False

    def __init__(self, path, model, port, tuning=False, cloud=None):
        self.cloud = cloud
        super().__init__(path, model, port, tuning and cloud is None)
        if cloud:
            self.hall.model = 'deepseek'
            self.hall.cloud_ready = True

    def running(self):
        return not (self.cloud and self.cloud.failure) and super().running()

    def request(self, data, timeout=450, *, advisor=False):
        if self.cloud:
            return self.cloud.completion(self.model, data, timeout, self.running, advisor=advisor)
        return super().request(data, timeout)

    def state_view(self):
        state = super().state_view()
        if self.cloud:
            state.update(cloudModel=self.model, cloudUsed=self.cloud.count, cloudLimit=self.cloud.limit,
                         mayorEffort=self.cloud.mayor, advisorEffort=self.cloud.advisors)
        return state

    def mayor(self, body):
        result = super().mayor(body)
        if not self.attached:
            self.attached = True
            report('GAME', ch.CITY)
        return result


def probe():
    with closing(sqlite3.connect(':memory:')) as db:
        ch.library_api.initialize(db)
        assert len(skill_store.DOCS) == 7
    assert len(ch.assemble(example())) > 30000
    with tempfile.TemporaryDirectory() as folder:
        s = ch.Session(Path(folder), 'offline', 8000)
        try:
            s.arm()
            assert s.running() and s.hall.state_view()['city']==ch.CITY
            s.stop.touch()
            assert not s.running()
        finally:
            s.close()
    report('OK','CITYHALL_OK')


def models(port):
    with closing(ch.HTTPConnection(ch.HOST,port,timeout=5)) as c:
        c.request('GET','/v1/models')
        with c.getresponse() as res:
            if res.status != 200:
                raise ValueError('模型列表返回 HTTP '+str(res.status)+'。请使用无需密钥的本地兼容端口。')
            ids = [m['id'] for m in json.loads(res.read(1048576))['data']
                   if isinstance(m.get('id'),str) and re.fullmatch(r'[^\x00-\x1f\x7f]{1,190}',m['id'])]
            if not ids:
                raise ValueError('没有可用模型。请先在推理服务中加载模型。')
            return list(dict.fromkeys(ids))[:200]


@contextmanager
def connection(alias, port):
    if type(port) is not int or not 1024 <= port <= 65535 or port == ch.PORT:
        raise ValueError('模型端口需在 1024 至 65535 之间，请避开市政厅端口 18739。')
    if not alias:
        yield port, None
        return
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,99}',alias):
        raise ValueError('请输入 Windows 已配置的 SSH 别名。')
    exe = Path(os.environ['SystemRoot']) / 'System32/OpenSSH/ssh.exe'
    if not exe.is_file():
        raise ValueError('Windows 未安装 OpenSSH 客户端。可以改用本机模型。')
    with closing(socket.socket()) as sock:
        sock.bind((ch.HOST,0))
        local=sock.getsockname()[1]
    args=[str(exe),'-N','-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes',
          '-o','ExitOnForwardFailure=yes','-o','ConnectTimeout=7','-o','ServerAliveInterval=10',
          '-o','ServerAliveCountMax=2','-L',f'127.0.0.1:{local}:127.0.0.1:{port}',alias]
    with subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                          creationflags=subprocess.CREATE_NO_WINDOW) as proc:
        try:
            for _ in range(80):
                if proc.poll() is not None:
                    raise ValueError('SSH 连接失败。请检查别名、已验证的主机和免密登录。')
                try:
                    with socket.create_connection((ch.HOST,local),timeout=.2):
                        break
                except OSError:
                    time.sleep(.12)
            else:
                raise ValueError('SSH 连接超时。')
            yield local,proc
        finally:
            if proc.poll() is None:
                proc.terminate()


def parent_alive(pid):
    if os.getppid()!=pid:
        return False
    kernel=ctypes.windll.kernel32
    kernel.OpenProcess.restype=ctypes.c_void_p
    handle=kernel.OpenProcess(0x100000,False,pid)
    if not handle:
        return False
    try:
        return kernel.WaitForSingleObject(ctypes.c_void_p(handle),0)==258
    finally:
        kernel.CloseHandle(ctypes.c_void_p(handle))


@contextmanager
def route(config):
    if config.get('provider') == 'deepseek':
        cloud = DeepSeek(config.pop('key', None), config.get('limit'), report,
                         config.get('mayorEffort', 'off'), config.get('advisorEffort', 'off'))
        yield None, None, cloud, cloud.models()
    else:
        if config.get('provider', 'local') != 'local' or 'key' in config:
            raise ValueError('请重新选择连接方式。')
        with connection(config.get('alias',''),config['port']) as (port,tunnel):
            yield port, tunnel, None, models(port)


def run(config):
    with route(config) as (port,tunnel,cloud,available):
        if config['action']=='list':
            for name in available:
                report('MODEL',name)
                if cloud:
                    report('LEVELS', name + ' ' + ','.join(cloud.levels[name]))
            return
        if config['action']!='play' or config.get('city')!=ch.CITY or config.get('model') not in available:
            raise ValueError('请重新检测模型并确认实验城。')
        if cloud:
            cloud.check_efforts(config['model'])
        if not parent_alive(config['parent']):
            raise ValueError('启动器已关闭。')
        path=Path(os.environ['LOCALAPPDATA'])/'CS2-CityHall'
        s=PlayerSession(path,config['model'],port,config.get('tuning') is True,cloud)
        cancelled=path/('cancel-'+str(os.getpid()))
        try:
            with ch.ThreadingHTTPServer((ch.HOST,ch.PORT),ch.Handler) as http:
                http.session=s
                http.timeout=.5
                if cancelled.exists() or not parent_alive(config['parent']):
                    return
                s.arm()
                if cancelled.exists():
                    return
                report('READY',ch.CITY)
                last=started=time.monotonic()
                warned=False
                meeting=0
                while s.running():
                    http.handle_request()
                    if time.monotonic()-last<3:
                        continue
                    if not parent_alive(config['parent']) or (tunnel is not None and tunnel.poll() is not None):
                        if tunnel is not None and tunnel.poll() is not None:
                            report('ERROR','SSH 连接已中断。请重新检测模型，然后重启市长。')
                        break
                    if not s.attached and not warned and time.monotonic()-started>40:
                        report('WAIT',ch.CITY)
                        warned=True
                    if s.hall.counter>meeting:
                        meeting=s.hall.counter
                        report('ROUND',meeting)
                    if s.running():
                        os.utime(s.active)
                        last=time.monotonic()
        finally:
            s.close()
            cancelled.unlink(missing_ok=True)
            report('STOPPED',ch.CITY)


if __name__=='__main__':
    try:
        if sys.argv[1:]==['--probe']:
            probe()
        elif sys.argv[1:]==['--selftest']:
            import unittest
            suite=unittest.defaultTestLoader.discover(str(Path(__file__).parent/'tests'))
            result=unittest.TextTestRunner().run(suite)
            if not result.wasSuccessful():
                raise SystemExit(1)
            report('OK','TESTS '+str(result.testsRun))
        else:
            run(json.loads(sys.stdin.readline(8192)))
    except Exception as exc:
        if type(exc) in (ValueError, CloudError):
            text=str(exc)
        elif isinstance(exc,OSError) and getattr(exc,'winerror',0)==10048:
            text='市政厅端口已使用。请检查是否已有启动器。'
        elif isinstance(exc,(ConnectionError, TimeoutError)):
            text='未能访问模型。请确认推理服务已启动，端口和连接方式正确。'
        else:
            text='启动失败（'+type(exc).__name__+'）。请检查本机端口、运行目录及模型服务。'
        report('ERROR',text)
        raise SystemExit(1)
