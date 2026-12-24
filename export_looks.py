"""Build a small data-only JSON or Luau file from a local wardrobe export."""
import argparse
import json
import re
from pathlib import Path
from wardrobe import Wardrobe


def make_records(db, key, cue=None, category=None, outfit=None):
    if not re.fullmatch('0x[A-F0-9]{16}',key):
        raise ValueError('Expected an uppercase model key starting with 0x')
    records = []
    for row in db.looks(key, cue=cue, category=category):
        oid = row['outfit_id']
        if outfit and oid != outfit:
            continue
        pairs = row['pairs'].split()
        if not re.fullmatch('0x[A-F0-9]{8}',oid) or not pairs or not all(
                re.fullmatch('[A-F0-9]{16}',p) for p in pairs):
            raise ValueError('Malformed outfit or pair')
        records.append(dict(model=key, outfit=oid, pairs=['0x'+p for p in pairs]))
    if not records:
        raise ValueError('No matching outfit')
    return records


def serialize(records, suffix):
    if suffix == '.json':
        return json.dumps(records, indent=2)+'\n'
    if suffix != '.luau':
        raise ValueError('Use .json or .luau')
    lines = ['-- Generated data for GTA VI 1.0.2.1. Keep 64-bit values as strings.', 'return {']
    for r in records:
        lines.append('    {model="%s", outfit=%s, pairs={ -- vise-validate: model-hash' % (r['model'],r['outfit']))
        lines.extend('        "%s", -- vise-validate: ignore' % p for p in r['pairs'])
        lines.append('    }},')
    return '\n'.join(lines+['}', ''])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('model')
    parser.add_argument('output', type=Path)
    parser.add_argument('--cue')
    parser.add_argument('--category')
    parser.add_argument('--outfit')
    args = parser.parse_args()
    records = make_records(Wardrobe(args.folder),args.model,args.cue,args.category,args.outfit)
    text = serialize(records,args.output.suffix)
    with args.output.open('x',encoding='utf8') as f:
        f.write(text)
    print(f'Exported {len(records)} looks to {args.output}')
