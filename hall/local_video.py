"""Start an isolated capture worker only for an explicit same-origin browser request."""
from pathlib import Path
import os
import queue
import subprocess
import threading
import time


class LocalVideo:
    def __init__(self, directory):
        self.program = Path(directory)/'video-env'/'Scripts'/'python.exe'
        self.gate = threading.Lock()

    def stream(self, handler):
        if (handler.headers.get('X-City-Hall') != 'live-v1'
                or handler.headers.get('Sec-Fetch-Site') != 'same-origin'
                or handler.headers.get('Sec-Fetch-Dest') != 'empty'):
            return handler.reply(403)
        if os.name != 'nt' or not self.program.is_file():
            return handler.reply(503)
        if not self.gate.acquire(blocking=False):
            return handler.reply(409)
        worker = None
        closed = threading.Event()
        chunks = queue.Queue(maxsize=16)
        try:
            worker = subprocess.Popen(
                [str(self.program), '-IB', str(Path(__file__).with_name('capture_local.py'))],
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW)

            def reader():
                while not closed.is_set():
                    data = worker.stdout.read1(65536)
                    try:
                        chunks.put(data, timeout=2)
                    except queue.Full:
                        return
                    if not data:
                        return

            threading.Thread(target=reader, daemon=True).start()
            deadline = time.monotonic()+12
            while handler.s.running() and time.monotonic() < deadline:
                try:
                    block = chunks.get(timeout=.5)
                except queue.Empty:
                    continue
                if not block:
                    break
                if not handler.sent:
                    handler.close_connection = True
                    handler.begin(200, 'video/mp4')
                    handler.connection.settimeout(5)
                handler.wfile.write(block)
                handler.wfile.flush()
                deadline = time.monotonic()+6
        except OSError:
            pass
        finally:
            closed.set()
            try:
                if worker:
                    if worker.poll() is None:
                        worker.kill()
                    worker.wait(timeout=4)
                    worker.stdout.close()
            finally:
                self.gate.release()
        if not handler.sent:
            handler.reply(502)
