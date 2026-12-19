"""Local Windows Graphics Capture worker. Video goes only to the caller on stdout."""
import ctypes as c
from ctypes import wintypes as wt
from fractions import Fraction
from pathlib import Path
import sys
import threading
import time

FPS, WIDTH = 20, 1536
USER = c.WinDLL('user32')
KERNEL = c.WinDLL('kernel32')
USER.FindWindowW.restype = wt.HWND
USER.FindWindowW.argtypes = (wt.LPCWSTR, wt.LPCWSTR)
USER.GetWindowThreadProcessId.argtypes = (wt.HWND, c.POINTER(wt.DWORD))
USER.IsWindowVisible.argtypes = USER.IsIconic.argtypes = (wt.HWND,)
KERNEL.OpenProcess.argtypes = (wt.DWORD, wt.BOOL, wt.DWORD)
KERNEL.OpenProcess.restype = wt.HANDLE
KERNEL.QueryFullProcessImageNameW.argtypes = (wt.HANDLE, wt.DWORD, wt.LPWSTR, c.POINTER(wt.DWORD))
KERNEL.CloseHandle.argtypes = (wt.HANDLE,)


def window():
    hwnd = USER.FindWindowW('UnityWndClass', 'Cities: Skylines II')
    if not hwnd or USER.IsIconic(hwnd) or not USER.IsWindowVisible(hwnd):
        return None
    pid = wt.DWORD()
    USER.GetWindowThreadProcessId(hwnd, c.byref(pid))
    handle = KERNEL.OpenProcess(0x1000, False, pid.value)
    if not handle:
        return None
    try:
        label, n = c.create_unicode_buffer(4096), wt.DWORD(4096)
        if KERNEL.QueryFullProcessImageNameW(handle, 0, label, c.byref(n)) and Path(label.value).name.casefold() == 'cities2.exe':
            return hwnd, pid.value
    finally:
        KERNEL.CloseHandle(handle)


class Sink:
    def __init__(self):
        self.pending = bytearray()

    def write(self, data):
        self.pending.extend(data)
        return len(data)

    def take(self):
        data = bytes(self.pending)
        self.pending.clear()
        return data


def play(wanted, send, software):
    import av
    import cv2
    from windows_capture import WindowsCapture
    cv2.setNumThreads(2)
    win = window()
    if not win:
        raise RuntimeError('game-unavailable')
    stop = threading.Event()
    picture = None
    fresh = threading.Event()
    source = WindowsCapture(window_hwnd=win[0], cursor_capture=False, draw_border=False,
                            minimum_update_interval=45, secondary_window=False)

    @source.event
    def on_frame_arrived(frame, capture_control):
        nonlocal picture
        if stop.is_set() or window() != win:
            stop.set()
            capture_control.stop()
            return
        if frame.width < 320 or frame.height < 200:
            return
        w = min(WIDTH, frame.width, int(864 * frame.width / frame.height)) // 2 * 2
        h = round(frame.height * w / frame.width / 2) * 2
        picture = (time.monotonic(), cv2.resize(frame.frame_buffer, (w, h), interpolation=cv2.INTER_LINEAR))
        fresh.set()

    @source.event
    def on_closed():
        stop.set()

    encoder = None
    control = source.start_free_threaded()
    try:
        if not fresh.wait(3):
            raise TimeoutError('no game frame')
        h, w = picture[1].shape[:2]
        sink = Sink()
        encoder = av.open(sink, 'w', format='mp4', options={
            'movflags': 'frag_keyframe+empty_moov+default_base_moof+skip_trailer'})
        stream = encoder.add_stream('libx264' if software else 'h264_nvenc', rate=FPS)
        cc = stream.cctx
        cc.width, cc.height, cc.pix_fmt = w, h, 'yuv420p'
        cc.bit_rate, cc.gop_size, cc.max_b_frames = 2200000, FPS//2, 0
        cc.options = {'preset': 'p3', 'tune': 'ull', 'profile': 'baseline',
                      'zerolatency': '1', 'rc': 'cbr', 'level': '4.0'}
        if software:
            cc.options = {'preset':'veryfast', 'tune':'zerolatency', 'profile':'baseline',
                          'level':'4.0', 'threads':'2', 'sc_threshold':'0'}
        encoder.start_encoding()
        header = sink.take()
        if b'avcC' not in header:
            raise ValueError('missing-init')
        send(b'I'+header)
        start = due = check = time.monotonic()

        last_pts = -1
        while wanted() and not stop.is_set():
            now = time.monotonic()
            if now >= check:
                if win != window():
                    break
                check = now + 2
            if now < due:
                time.sleep(min(.05, due-now))
                continue
            timestamp, image = picture
            if now-timestamp > 3 or image.shape[:2] != (h, w):
                break
            f = av.VideoFrame.from_ndarray(image, format='bgra')
            # A missed frame followed by two fast updates must not reuse a mux timestamp.
            last_pts = max(last_pts+1, round((now-start)*FPS))
            f.pts = last_pts
            f.time_base = Fraction(1, FPS)
            for packet in stream.encode(f):
                encoder.mux(packet)
            part = sink.take()
            if part:
                if b'moof' not in part or b'mdat' not in part:
                    raise ValueError('mux')
                send(b'F'+part)
            due = start+(last_pts+1)/FPS
    finally:
        stop.set()
        if not control.is_finished():
            control.stop()
        if encoder:
            encoder.close()



def main():
    started = False

    def write(buf):
        nonlocal started
        sys.stdout.buffer.write(buf[1:])
        sys.stdout.buffer.flush()
        started = True

    try:
        play(lambda: True, write, False)
    except Exception:
        if started:
            raise
        # An unavailable NVENC driver must not prevent software playback.
        play(lambda: True, write, True)


if __name__ == '__main__':
    main()
