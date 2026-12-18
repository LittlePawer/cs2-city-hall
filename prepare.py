"""Assemble the pinned AIRI source and City Hall changes without touching the game."""
import argparse
from pathlib import Path
from io import BytesIO
import re
import shutil
import subprocess
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
PIN = (ROOT / 'mod/upstream.lock').read_text('ascii').strip()
URL = 'https://github.com/proj-airi/airimayor.git'


def prepare(source=None):
    if not re.fullmatch('[a-f0-9]{40}', PIN):
        raise ValueError('Invalid upstream.lock')
    build = ROOT / '.build'
    dest = build / 'airi'
    if dest.exists():
        raise FileExistsError('Move .build/airi aside before preparing a fresh tree.')
    build.mkdir(exist_ok=True)
    if not source:
        source = build / 'source.git'
        if not source.exists():
            subprocess.run(['git', 'init', '--bare', str(source)], check=True)
        subprocess.run(['git', '-C', str(source), 'fetch', '--depth=1', URL, PIN], check=True)
    files = subprocess.check_output(['git', '-C', str(source), 'archive', '--format=zip',
        PIN, 'Agent', 'Mod', 'Mod.Tests', 'Mcp', 'LICENSE', 'NOTICE'])
    with ZipFile(BytesIO(files)) as archive:
        archive.extractall(dest)
    # git apply otherwise scopes paths to the parent City Hall checkout.
    subprocess.run(['git', 'init', '-q', str(dest)], check=True)
    apply = ['git', 'apply', '--whitespace=nowarn', str(ROOT/'mod/airi.patch')]
    subprocess.run(apply + ['--check'], cwd=dest, check=True)
    subprocess.run(apply, cwd=dest, check=True)
    if 'PGXManaged' not in (dest/'Mod/airimayor.csproj').read_text('utf8'):
        raise RuntimeError('Missing build changes')
    for p in (ROOT/'mod/src').rglob('*.cs'):
        path = dest / p.relative_to(ROOT/'mod/src')
        if path.exists():
            raise FileExistsError(path)
        shutil.copyfile(p, path)
    print('Prepared AIRI Mayor + City Hall in', dest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, help='Local AIRI Mayor git repository containing the pinned commit')
    prepare(parser.parse_args().source)
