"""Build a bounded inventory from an explicit CSV scope and VISE output."""
import argparse
import json
import re
from pathlib import Path
from research.collect_looks import collect, read, rows, require


def inventory(scope, folder, run, log=None):
    require(re.fullmatch('[A-Z0-9]{1,8}',run),'invalid session')
    records=read(scope)
    keys={r['vise_key']:r for r in records if re.fullmatch('0x[A-F0-9]{16}',r['vise_key'])}
    require(0<len(keys)<=3000 and len(keys)==sum(bool(r['vise_key']) for r in records),'check keys')
    folder.mkdir(exist_ok=True,parents=True)
    if not log:
        src=Path(__file__).parent.joinpath('templates', 'read_looks.luau.in').read_text()
        script=src.replace('@RUN@',run).replace('@COUNT@',str(len(keys))).replace(
            '@KEYS@',' '.join(k[2:] for k in keys))
        (folder/'scan.luau').write_text(script,encoding='utf8')
        return
    with log.open(encoding='utf8',errors='replace') as f:
        data=collect(f,run,set(keys))
    audit=[]
    selected={}
    for r in records:
        key=r['vise_key']
        entry=data.get(key)
        ids=entry['ids'] if entry else []
        if not key:
            status='no key'
        elif not ids:
            status='unresolved'
        elif r['lab_permission'] not in ('Manual','Batch'):
            status='held'
        elif len(ids)>128 or len(set(ids))!=len(ids):
            status='review list'
        else:
            status='metadata only'
            selected[key]=dict(model=r['model'],**entry)
        audit.append(dict(model=r['model'],key=key,permission=r['lab_permission'],
                          status=status,count=len(ids),ids=' '.join(ids)))
    rows(folder/'inventory.csv',audit)
    (folder/'VISE-outfits.json').write_text(json.dumps(dict(build='1.0.2.1',models=selected)),encoding='utf8')
    print(len(data),'listed',len(selected),'eligible for metadata',sum(len(x['ids']) for x in selected.values()),'outfits')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('scope',type=Path)
    parser.add_argument('folder',type=Path)
    parser.add_argument('run')
    parser.add_argument('--log',type=Path)
    inventory(**vars(parser.parse_args()))
