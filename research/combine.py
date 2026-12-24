"""Join disjoint, locally generated component inventories for one build."""
import argparse
import json
from pathlib import Path
from research.collect_garments import catalogue, merge, verify


def combine(folders, target):
    target.mkdir(exist_ok=True,parents=True)
    models, runs, batches = {}, [], []
    for folder in folders:
        current = catalogue(folder/'VISE-outfits.json')
        source = json.loads((folder/'VISE-garment-kits.json').read_text(encoding='utf8'))
        verify(source['build']=='1.0.2.1' and current.keys()==source['models'].keys(),'bad coverage')
        verify(not current.keys() & models.keys(),'duplicate model keys')
        models.update(current)
        runs.extend(source['runs'])
        conflicts = source.get('conflicts', {})
        batches.append((source['models'], {k:v for k,v in source['definitions'].items() if k not in conflicts}))
        for key, values in conflicts.items():
            batches.extend(({}, {key:v}) for v in values)
    jobs, defs, conflicts = merge(batches)
    for name, data in [('VISE-outfits',dict(models=models)), ('VISE-garment-kits',
            dict(models=jobs, definitions=defs, conflicts=conflicts, runs=runs))]:
        (target/(name+'.json')).write_text(json.dumps(dict(build='1.0.2.1',**data)),encoding='utf8')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('target',type=Path)
    ap.add_argument('folders',type=Path,nargs='+')
    args = ap.parse_args()
    combine(args.folders,args.target)
