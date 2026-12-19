"""Build the private x64 player installer from an existing, staged AIRI City Hall build."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from urllib.request import urlopen
from hashlib import sha256
import io, os, argparse, subprocess, json

ROOT = Path(__file__).resolve().parent.parent
WIN = ROOT/'windows'
BUILD = ROOT/'.build'
PYZIP = 'python-3.14.11-embed-amd64.zip'
PYHASH = '52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964'
CSC = Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
DIST = ROOT/'dist'
NAME = 'CS2-City-Hall-0.1.0-preview.3-win-x64.exe'


def compile_exe(target, installer=False):
    args=[str(CSC), '/nologo', '/target:winexe', '/platform:x64', '/codepage:65001',
          '/optimize+', '/debug-', '/win32manifest:app.manifest','/win32icon:mayor.ico',
          '/resource:council.png,Scene','/out:'+str(target)]
    for lib in ('Microsoft.CSharp','System.Core','System.Drawing','System.Windows.Forms',
                'System.IO.Compression','System.IO.Compression.FileSystem','System.Web.Extensions'):
        args.append('/reference:'+lib+'.dll')
    if installer:
        args.extend(['/define:INSTALLER', '/resource:../.build/bundle.zip,Bundle',
                     '/resource:../.build/bundle.sha256,Digest'])
    subprocess.run(args+['Deploy.cs','Window.cs'],cwd=WIN,check=True)


def pack(mod):
    DIST.mkdir(exist_ok=True)
    BUILD.mkdir(exist_ok=True)
    blob=BUILD/PYZIP
    if not blob.exists():
        with urlopen('https://www.python.org/ftp/python/3.14.11/'+PYZIP, timeout=80) as r:
            data=r.read(20000000)
        if sha256(data).hexdigest()!=PYHASH:
            raise ValueError('Unverified Python runtime')
        blob.write_bytes(data)
    if sha256(blob.read_bytes()).hexdigest()!=PYHASH:
        raise ValueError('Invalid Python runtime')
    compile_exe(BUILD/'CityHall.exe')
    expected = {'airimayor.dll','airimayor.mjs','airimayor.css','airimayor.mjs.LICENSE.txt','LICENSE','NOTICE'}
    if {p.name for p in mod.iterdir() if p.is_file()}!=expected:
        raise ValueError('Expected a clean, merged local mod')
    dll=(mod/'airimayor.dll').read_bytes()
    if any(k.encode('utf-16le') not in dll for k in ['AIRI-Council','18739/v1','CS2-CityHall']):
        raise ValueError('Wrong mod or unsupported build')
    bundle=BUILD/'bundle.zip'
    with ZipFile(bundle,'w',ZIP_DEFLATED,compresslevel=6) as out:
        def include(name,path):
            if not path.is_file() or path.is_symlink():
                raise ValueError(str(path))
            out.write(path,name)
        include('app/CityHall.exe',BUILD/'CityHall.exe')
        include('app/player.py', WIN/'player.py')
        include('app/开始使用.txt',WIN/'player-guide.txt')
        include('app/安装本机直播.cmd',ROOT/'安装本机直播.cmd')
        include('app/tests/test_hall.py',ROOT/'tests/test_hall.py')
        include('app/tests/test_cloud.py',ROOT/'tests/test_cloud.py')
        for name in ['cityhall.py','deepseek.py','demo.html','LICENSE','NOTICE']:
            include('app/'+name,ROOT/name)
        for group, globs in [('hall',['*.py','*.js','*.css','index.html']),
                            ('handbook',['*.py','skills/cs2-*/SKILL.md']),
                            ('licenses',['*'])]:
            for pattern in globs:
                for p in sorted((ROOT/group).glob(pattern)):
                    if not p.name.startswith('test_') and p.is_file():
                        include('app/'+p.relative_to(ROOT).as_posix(),p)
                        if group=='licenses':
                            include('mod/licenses/'+p.name,p)
        for name in sorted(expected):
            include('mod/'+name,mod/name)
        with ZipFile(blob) as runtime:
            for f in runtime.namelist():
                if '/' in f or '\\' in f or ':' in f:
                    raise ValueError('Invalid runtime entry')
                out.writestr('app/runtime/'+f,runtime.read(f))
    with ZipFile(bundle) as check:
        if check.testzip() or len(set(check.namelist()))!=len(check.namelist()):
            raise ValueError('Bad entries in installer')
        print(len(check.namelist()),'payload files')
    (BUILD/'bundle.sha256').write_text(sha256(bundle.read_bytes()).hexdigest(),'ascii')
    compile_exe(DIST/NAME,True)
    digest=sha256((DIST/NAME).read_bytes()).hexdigest()
    (DIST/(NAME+'.sha256')).write_text(digest+'  '+NAME+'\n','ascii')
    print(digest,NAME)


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('mod',type=Path,help='Staged Mods/airimayor directory produced by build.ps1')
    pack(args.parse_args().mod.resolve())
