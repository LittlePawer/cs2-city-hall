"""Read-only lot survey for AIRI-Council. Only numeric summaries cross the local boundary."""
from collections import Counter
import json
import math
import os
from pathlib import Path

# Distance from the road centreline to the first 8 m cell centre.
# These are the street cross sections in this city. Ignore utilities and unverified road types.
FIRST={'Small Road':12,'Medium Road':16}
SHAPES=((4,4),(4,3),(3,4),(3,3),(4,2),(3,2),(2,3),(2,2))
MARGIN=0.85  # The old bridge rounded each world coordinate by up to half a metre.

def number(x):
    return type(x) in (int,float) and abs(x)<=50000

def survey_cells(data):
    raw=data['cells']
    if data['cellSize']!=8 or len(raw)!=data['count'] or len(raw)>150000:
        raise ValueError('unexpected grid')
    native=data.get('checksVacancy') is True
    grid={}
    counts=Counter()
    duplicate=set()
    for row in raw:
        if not isinstance(row,list) or len(row)!=(5 if native else 4):
            raise ValueError('cell shape')
        x,z,zone,taken=row[:4]
        if (not all(type(n) is int and number(n) for n in row) or zone< -1 or taken not in (0,1)
                or native and row[4] not in (0,1)):
            raise ValueError('cell value')
        if zone==-1:
            counts['unzoned']+=1
            if taken:counts['occupied']+=1
        pos=x,z
        if pos in grid:duplicate.add(pos)
        grid[pos]=zone==-1 and not taken and (not native or row[4]==1)
    for pos in duplicate:grid[pos]=False
    return grid,dict(visible=len(raw),unzoned=counts['unzoned'],occupiedUnzoned=counts['occupied'],
                     available=sum(grid.values()),native=native)

def owned_bounds(tiles):
    boxes=[]
    for t in tiles['tiles']:
        if t.get('owned') is not True:continue
        b=t['bounds']
        box=tuple(b[k] for k in ('minX','minZ','maxX','maxZ'))
        if all(map(number,box)):boxes.append(box)
    return boxes

def inside(x,z,boxes):
    return any(a<=x<=c and b<=z<=d for a,b,c,d in boxes)

def axes(road):
    edge=FIRST.get(road.get('prefab'))
    if not edge:return
    x,z=road['start']['x'],road['start']['z']
    u,v=road['end']['x'],road['end']['z']
    if not all(map(number,(x,z,u,v,road.get('length')))):return
    length=math.hypot(u-x,v-z)
    if length<25 or abs(road['length']-length)>0.7:return
    return x,z,(u-x)/length,(v-z)/length,length,edge

def excluded(points,misses):
    # Do not propose another rectangle over a rejected patch in this survey window.
    for x,z,w,d,angle in misses:
        ca,sa=math.cos(math.radians(angle)),math.sin(math.radians(angle))
        if any(abs((a-x)*ca+(b-z)*sa)<=w/2+MARGIN and
               abs((b-z)*ca-(a-x)*sa)<=d/2+MARGIN for a,b in points):return True
    return False

def rectangles(axis,grid,boxes,misses):
    x,z,dx,dz,length,edge=axis
    nearby=[]
    for (a,b),available in grid.items():
        u=(a-x)*dx+(b-z)*dz
        v=(b-z)*dx-(a-x)*dz
        if -2<=u<=length+2 and abs(v)<=edge+35:nearby.append((u,v,available,a,b))
    angle=round(math.degrees(math.atan2(dz,dx))%180,2)
    for side in (-1,1):
        fronts=sorted(u for u,v,ok,*_ in nearby if ok and 8<=u<=length-8 and abs(v*side-edge)<1.3)
        for first in fronts:
            # A complete, rectangular lattice starting on the street, never an inferred area count.
            for cols,rows in SHAPES:
                if first+(cols-1)*8>length-8:continue
                along=first+(cols-1)*4
                offset=side*(edge+(rows-1)*4)
                hits=set()
                squares=set()
                rejected=False
                for u,v,ok,a,b in nearby:
                    du,dv=abs(u-along),abs(v-offset)
                    if du>4*cols+MARGIN or dv>4*rows+MARGIN:continue
                    col=(u-first)/8
                    row=(side*v-edge)/8
                    slot=round(col),round(row)
                    if (not ok or du>=4*cols-MARGIN or dv>=4*rows-MARGIN or
                            abs(slot[0]-col)>.22 or abs(slot[1]-row)>.22 or slot in squares):
                        rejected=True
                        break
                    hits.add((a,b))
                    squares.add(slot)
                if rejected or len(hits)!=rows*cols or excluded(hits,misses):continue
                cx=round(x+dx*along-dz*offset,2)
                cz=round(z+dz*along+dx*offset,2)
                if not all(inside(cx+dx*i-dz*j,cz+dz*i+dx*j,boxes)
                           for i in (-cols*4,cols*4) for j in (-rows*4,rows*4)):continue
                yield hits,dict(x=cx,z=cz,width=cols*8,depth=rows*8,rotation=angle,cells=len(hits))
                break

def survey(data,roads,tiles,misses=(),limit=5):
    grid,report=survey_cells(data)
    boxes=owned_bounds(tiles)
    if not boxes:raise ValueError('no land')
    pool=[]
    for r in roads['roads']:
        axis=axes(r)
        if axis:
            for points,rect in rectangles(axis,grid,boxes,misses):
                pool.append((axis,points,rect))
    # Prefer spatially distinct streets. Never double-count the same patch of land.
    result=[]
    used,streets=set(),set()
    pool.sort(key=lambda p:(-len(p[1]),p[2]['x'],p[2]['z']))
    for repeat in (False,True):
        for axis,points,rect in pool:
            if len(result)>=limit:break
            if (axis in streets and not repeat) or points & used:continue
            streets.add(axis)
            used.update(points)
            result.append(rect)
    return dict(report,lots=result)

PATHS=('/state','/city/zoning/cells?checkVacant=true','/city/roads?limit=500','/city/tiles/list?owned=owned&limit=64')

def recommendations(report):
    facts={'未划但占用':report['occupiedUnzoned'],'初筛空格':report['available'],'临街候选':report['lots']}
    flags='本次已排除受阻和被覆盖格。' if report['native'] else '当前读数不含受阻和覆盖标记，实际改格可能更少。'
    return ('本轮已读取自有地块、道路及全市逐格占用。下列候选均为临街连续、可见、未划且未被占用的矩形，'
            '只展示部分候选。'+flags+'选择符合需求、通勤、供给和环保条件的一块，核实解锁后直接给 zone 传所选矩形的 '
            'x,z,width,depth,rotation 五个数值和你选择的类型。cells 仅为改格预估，不是参数。'
            '不再靠 get_zone_counts 的差值猜坐标，不改中心、不放大、不对同一块连续试刷。'
            '若无合适地块，判断能否安全开辟新街面，或优先利用现有住房。禁止为凑数硬建。'
            '核对 cellsChanged 和推进后的实际入住。'+json.dumps(facts,ensure_ascii=False,separators=(',',':')))
