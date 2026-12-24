"""Read tagged VISE output. Keep the graph, expand nested kits and check model scope."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

ZERO = '00000000'


def verify(condition, message):
    if not condition:
        raise ValueError(message)


def catalogue(path):
    data = json.loads(path.read_text(encoding='utf-8-sig'))
    verify(data['build'] == '1.0.2.1', 'wrong build')
    rows = data['models']
    verify(bool(rows), 'empty population')
    for k, v in rows.items():
        verify(re.fullmatch('0x[A-F0-9]{16}', k) and 0 < len(v['ids']) <= 128 and
               len(set(v['ids'])) == len(v['ids']) and
               all(re.fullmatch('0x[A-F0-9]{8}', s) for s in [v['kit'], *v['ids']]),
               'bad identifiers')
    return rows


def render(models, run):
    verify(re.fullmatch('[A-Z0-9]{1,8}', run) and models, 'invalid job')
    jobs = ' '.join(f"{k[2:]}:{v['kit'][2:]}:{len(v['ids'])}:{v['ids'][0][2:]}"
                    for k, v in models.items())
    template = Path(__file__).parent.joinpath('templates', 'read_garments.luau.in').read_text()
    return template.replace('@RUN@', run).replace('@JOBS@', jobs)


def expand(root, kits, path=()):
    verify(root not in path and len(path) < 12, 'kit cycle or depth')
    verify(root in kits, 'missing kit ' + root)
    result = []
    for pair in kits[root]:
        if pair.startswith(ZERO):
            result.extend(expand(pair[8:], kits, (*path, root)))
        else:
            result.append(pair)
        verify(len(result) <= 512, 'expansion limit')
    return result


def decode(block, models):
    _, key, owner = block[0].split()
    model = models['0x' + key]
    verify('0x' + owner == model['kit'], 'wrong kit')
    chunks, counts, missing = {}, {}, set()
    for line in block[1:-1]:
        if line.startswith('missing '):
            missing.add(line.split()[1])
            continue
        fields = line.split()
        verify(len(fields) in (3, 4), 'broken record')
        kind, n, start = fields[:3]
        size = 32 if kind == 'defs' else 16
        verify(kind in ('links', 'defs') or re.fullmatch('k[A-F0-9]{8}', kind), 'record type')
        data = fields[3] if len(fields) == 4 else ''
        dest = chunks.setdefault(kind, [])
        verify(int(n) == counts.setdefault(kind, int(n)) and int(start) == len(dest)+1 and
               len(data) % size == 0 and re.fullmatch('[A-F0-9]*', data), 'corrupt chunks')
        dest.extend(data[i:i+size] for i in range(0, len(data), size))
    verify(all(len(chunks[k]) == n for k,n in counts.items()), 'incomplete chunks')
    verify('links' in chunks and 'defs' in chunks, 'missing model records')
    links, defs = chunks.pop('links'), chunks.pop('defs')
    kits = {k[1:]: v for k,v in chunks.items()}
    verify(block[-1].split() == ['done', key, str(len(kits)), str(len(missing)), str(len(defs))],
           'bad completion')
    verify(['0x' + v[:8] for v in links] == model['ids'], 'wrong outfit IDs or order')
    verify(not missing.intersection(kits), 'conflicting kits')
    return '0x' + key, dict(roots=[v[8:] for v in links], kits=kits, missing=sorted(missing)), defs


def read_log(lines, run, models, partial=False):
    prefix = f'[Cloth {run}] '
    jobs, definitions, block = {}, {}, []
    active, ended, begun = None, False, False
    for line in lines:
        if prefix not in line:
            continue
        row = line.split(prefix, 1)[1].strip()
        verify(not ended, 'reused run tag')
        if row == 'begin 1.0.2.1':
            verify(not begun, 'duplicate begin')
            begun = True
            continue
        verify(begun, 'no header')
        if row.startswith('start '):
            verify(not active and not block, 'overlapping request')
            active = row.split()[1]
        elif row.startswith('end '):
            verify(not active and not block and int(row.split()[1]) == len(jobs), 'wrong job count')
            ended = True
        elif row.startswith('stop '):
            verify(partial, row)
            break
        else:
            verify(active and (block or row.startswith('model ' + active + ' ')), 'wrong job')
            block.append(row)
            if row.startswith('done '):
                key, result, defs = decode(block, models)
                verify(key not in jobs, 'duplicate job')
                jobs[key] = result
                for item in defs:
                    value = [item[8:16], item[16:24], int(item[24:], 16)]
                    verify(definitions.setdefault(item[:8], value) == value, 'definition changed')
                active, block = None, []
    verify(ended or (partial and begun), 'no end marker')
    return jobs, definitions


def merge(results):
    jobs, definitions = {}, {}
    conflicts = {}
    for batch, defs in results:
        for item, value in defs.items():
            previous = definitions.setdefault(item, value)
            if previous != value:
                options = conflicts.setdefault(item, [previous])
                if value not in options:
                    options.append(value)
        for key, data in batch.items():
            if key in jobs:
                old = jobs[key]
                verify(data['roots'] == old['roots'], 'roots changed')
                for kid, pairs in old['kits'].items():
                    verify(data['kits'].setdefault(kid, pairs) == pairs, 'kit changed')
                data['missing'] = sorted(set(data['missing']) - data['kits'].keys())
            jobs[key] = data
    for item, options in conflicts.items():
        # A different variant count does not invalidate a stable category.
        # Do not infer a record holder through a conflicting definition.
        slots = {v[1] for v in options}
        definitions[item] = [ZERO, next(iter(slots)) if len(slots) == 1 else ZERO, -1]
    return jobs, definitions, conflicts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder', type=Path)
    ap.add_argument('--log', type=Path)
    ap.add_argument('--runs', nargs='+', default=[])
    ap.add_argument('--partial', action='store_true')
    ap.add_argument('--prepare')
    args = ap.parse_args()
    out = args.folder
    models = catalogue(out / 'VISE-outfits.json')
    results = []
    for run in args.runs:
        verify(re.fullmatch('[A-Z0-9]{1,8}', run), 'run ID')
        filename = out / (run + '.log')
        with (args.log or filename).open(encoding='utf-8', errors='replace') as f:
            lines = [line for line in f if f'[Cloth {run}] ' in line and line.endswith('\n')]
        results.append(read_log(lines, run, models, args.partial or run != args.runs[-1]))
        if args.log:
            filename.write_text(''.join(lines), encoding='utf-8')
    jobs, defs, conflicts = merge(results)
    pending = {k:v for k,v in models.items() if k not in jobs or jobs[k]['missing']}
    if args.prepare:
        script = render(pending, args.prepare)
        (out / 'garments.luau').write_text(script, encoding='utf-8')
    stats = Counter()
    for key, job in jobs.items():
        stats['models'] += 1
        stats['missing'] += len(job['missing'])
        for root in job['roots']:
            try:
                flat = expand(root, job['kits'])
            except ValueError:
                stats['incomplete'] += 1
                continue
            stats['outfits'] += 1
            stats['pairs'] += len(flat)
            stats['without_metadata'] += sum(s[8:] not in defs for s in flat)
    print(dict(stats), 'definitions', len(defs), 'conflicts', len(conflicts), 'pending models', len(pending))
    if args.runs:
        verify(args.partial or (not pending and stats['outfits'] == sum(len(m['ids']) for m in models.values())), 'incomplete export')
        state = dict(build='1.0.2.1', runs=args.runs, models=jobs, definitions=defs, conflicts=conflicts)
        path = 'garments-progress.json' if args.partial else 'VISE-garment-kits.json'
        (out / path).write_text(json.dumps(state, separators=(',', ':')), encoding='utf-8')


if __name__ == '__main__':
    main()
