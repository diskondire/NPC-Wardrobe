"""Generate a list-only scope locally from the pinned VISE catalogue."""
import argparse
import csv
import re
from pathlib import Path
from research.model_looks import source


def models(refs):
    data = source(refs,'vise','plugins/vise-menu/src/ped_catalog_data.hpp').decode('utf8')
    entries = re.findall(r'\{"([a-zA-Z0-9_]+)", \d+u, (0x[A-F0-9]{16})ULL(?=[,}])',data)
    if len(entries)!=2530 or len(set(key for name,key in entries))!=len(entries):
        raise ValueError('Unexpected VISE snapshot or duplicate model keys')
    return entries


def create(refs, output, selected):
    records = models(refs)
    missing = set(selected) - {name for name,key in records}
    if missing:
        raise ValueError('Unknown models: '+', '.join(sorted(missing)))
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x',encoding='utf8',newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['model','vise_key','lab_permission'])
        for name,key in records:
            if not selected or name in selected:
                writer.writerow([name,key,'ListOnly'])


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('refs',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('selected',nargs='*')
    create(**vars(parser.parse_args()))
