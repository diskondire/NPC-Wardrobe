"""Reassemble build-specific VISE list pages, validate and join to historical F5 evidence."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def rows(path, data):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]))
        w.writeheader()
        w.writerows(data)


def collect(lines, run, keys):
    result={}
    counts={}
    prefix=f'[NPCLooks {run}] '
    started=ended=False
    for line in lines:
        if prefix not in line:
            continue
        text=line.split(prefix,1)[1].strip()
        if text=='begin build=1.0.2.1':
            require(not started,'reused run ID')
            started=True
            continue
        require(started and not ended,'unexpected data before start or after end')
        if text.startswith('progress '):
            continue
        if m:=re.fullmatch(r'end models=(\d+) rows=(\d+)',text):
            require(len(result)==int(m[1]) and sum(len(r['ids']) for r in result.values())==int(m[2]),'totals differ')
            ended=True
            continue
        m=re.fullmatch(r'list ([A-F0-9]{16}) ([A-F0-9]{8}) (\d+) (\d+)((?: [A-F0-9]{8}){1,12})',text)
        require(m, 'unexpected reader line: '+text)
        key,owner='0x'+m[1],'0x'+m[2]
        count,start=int(m[3]),int(m[4])
        page=['0x'+v for v in m[5].split()]
        require(key in keys and owner!='0x00000000','model key or owner invalid')
        entry=result.setdefault(key,dict(kit=owner,ids=[]))
        require(0<count<=4096 and counts.setdefault(key,count)==count and owner==entry['kit'],'unstable list')
        require(start==len(entry['ids'])+1 and len(page)==min(12,count-start+1),'missing or duplicated page')
        require(not {'0x00000000','0xFFFFFFFF'}.intersection(page),'invalid ID')
        entry['ids'].extend(page)
    require(ended,'no end marker')
    require(all(len(row['ids'])==counts[key] for key,row in result.items()),'incomplete list')
    return result
