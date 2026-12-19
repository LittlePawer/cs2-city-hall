"""Build a standalone, local-only presentation of a scripted council."""
import json
from projects import TRACKS
from indicators import INDEX, DEMAND, STATS
from pathlib import Path

HERE=Path(__file__).resolve().parent


def assemble(example):
    def read(name):
        return (HERE/name).read_text('utf-8')
    return (read('index.html').replace('/*STYLE*/',read('style.css')+'\n'+read('video.css'))
            .replace('/*SCENE*/',read('scene.js')).replace('/*APP*/',read('minutes.js')+'\n'+read('governance.js')+'\n'+read('roadmap.js')+'\n'+read('video.js')+'\n'+read('app.js'))
            .replace('/*CATALOG*/',json.dumps(dict(projects=TRACKS,groups=INDEX,demands=DEMAND,stats=list(STATS)),ensure_ascii=False))
            .replace('/*BOOT*/',json.dumps(example,ensure_ascii=False).replace('</','<\\/')))


if __name__=='__main__':
    from rehearsal import example
    (HERE.parent/'市政厅预览.html').write_text(assemble(example()),encoding='utf-8')
