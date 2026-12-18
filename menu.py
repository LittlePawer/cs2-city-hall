"""Interactive prompts for Windows. Keep model IDs out of shell command strings."""
import sys
from pathlib import Path
import subprocess


def menu(command):
    if command not in ('play','check'):
        raise SystemExit('Use play or check.')
    model = input('输入本地服务 /v1/models 中的模型 ID\n> ').strip()
    port = input('本地端口，直接回车选 8000\n> ').strip() or '8000'
    if not model or not port.isdecimal() or not 1024 <= int(port) <= 65535:
        raise SystemExit('请检查模型 ID 和端口。')
    args = [sys.executable,'-X','utf8',str(Path(__file__).with_name('cityhall.py')),
            command,'--model',model,'--port',port]
    if command == 'play':
        print('请先安装整合版模组并备份。只可使用专门的测试城。')
        print('市长可以持续建设、划区、调整预算和推进时间。游戏自动存档可能保存改动。')
        print('网页地址为 http://127.0.0.1:18739/ 。在这个窗口按 Ctrl+C 停止。')
        city = input('确认接管请输入 AIRI-Council，直接回车取消\n> ').strip()
        if city != 'AIRI-Council':
            return 0
        args.extend(['--city',city])
    return subprocess.call(args)


if __name__ == '__main__':
    try:
        raise SystemExit(menu(sys.argv[1]))
    except KeyboardInterrupt:
        pass
