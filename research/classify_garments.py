"""Standalone reporting for the VISE garment reader. No game connection."""
from collections import Counter, defaultdict
from pathlib import Path
import argparse
import json
import re

from research.collect_garments import catalogue, expand, verify, ZERO
from research.model_looks import wardrobe, kit_reader, RULES, source, read_csv, write_csv

PATTERNS = {k:re.compile(v, re.I) for k,v in {
    **RULES,
    'formal': RULES['formal'] + r'|\b(cocktail dress|tux|suit pants|suit trousers|oxford shoes|derby shoes)\b',
    'workwear': RULES['workwear'] + r'|\b(scrubs|turnout|work pants|work shirt|work jacket)\b',
    'casual': RULES['casual'] + r'|\b(denim|flip-flops|cargo shorts)\b',
    'sport': RULES['sport'] + r'|\b(cycling|motocross|tracksuit|track jacket)\b',
}.items()}
BODY = set('hairstrands eyelashes haircaps skintone browscolor lashescolor haircolor makeuplipstick '
           'makeupeyeshadow makeupeyeliner bodyuppers bodylowers z_z'.split())
ACCESSORIES = set('piercings necklaces beltbuckles bagstraps badges patches rings goggles watches '
                  'hairaccessories handbags suspenders holstersshoulder backpacks lights dufflebags '
                  'slings headphones shades holstersleg bracelets holstersarm pins'.split())
GROUPS = {'cycling':'Cycling', 'aprons':'Aprons', 'suspenders':'Suspenders', 'dufflebags':'Bags',
          'handbags':'Bags','hairaccessories':'Hair accessories', 'parachutes':'Parachutes'}


def categories(refs):
    text = source(refs, 'kero', 'research/wardrobe/metaped_categories.txt').decode()
    names = {k:v.lower() for k,v in re.findall(r'^\s*\d+\s+([A-F0-9]{8})\s+(\w+)', text, re.M)}
    notes = source(refs, 'kero', 'research/wardrobe/NOTES.md').decode()
    part = notes.split('Hashing candidate names found:',1)[1].split('Still unnamed',1)[0]
    names.update({k:v for v,k in re.findall(r'(\w+) ([A-F0-9]{8})\b', part)})
    reader = kit_reader(refs)
    return names, reader.METAPED_TO_WARDROBE | GROUPS, reader.BASE_LOOK | BODY


def name_item(pair, definitions, tables):
    """Only a zero-record child inherits its holder. More remote ancestors are hints."""
    extra, aliases, base = tables
    pack, item = pair[:8], pair[8:]
    seen, inherited, weak = set(), True, None
    while item and item != ZERO:
        verify(item not in seen, 'parent cycle')
        seen.add(item)
        candidates = extra.get(pack+item) or aliases.get(pack+item)
        if candidates:
            if len(candidates) != 1:
                return 'ambiguous',item,'',''
            category, name = next(iter(candidates))
            mode = 'exact' if pack+item in extra else 'alias'
            if len(seen)>1:
                mode = ('holder '+mode) if inherited else 'family hint'
            return mode,item,category,name
        base_names = base.get(item, ())
        if len(base_names) == 1 and weak is None:
            category, name = next(iter(base_names))
            weak = ('item hint' if len(seen)==1 else 'family hint',item,category,name)
        if item not in definitions:
            break
        item, _, variants = definitions[item]
        inherited = inherited and variants == 0
    return weak or ('unmapped','','','')


def describe(pair, definitions, tables, slots):
    names, groups, body = slots
    item = pair[8:]
    parent, slot, variants = definitions.get(item, [ZERO,ZERO,None])
    raw = names.get(slot, '')
    simple = re.sub('^(alt|proxy)', '', raw)
    category = groups.get(simple, '')
    mode, source_id, label_group, label = name_item(pair, definitions, tables)
    if simple in body or simple in ('basetops','basebottoms'):
        kind = 'base appearance'
    elif simple in ACCESSORIES:
        kind = 'accessory'
    elif category:
        kind = 'garment or gear'
    elif mode in ('exact','alias','holder exact','holder alias'):
        kind = 'catalogue item'
    else:
        kind = 'unknown'
    if kind in ('unknown','base appearance'):
        category = ''
    else:
        category = category or simple or label_group
    strong = mode in ('exact','alias','holder exact','holder alias')
    cues, hints = set(), set()
    if category:
        if simple in ('swimsuit','cycling','costume'):
            cues.add({'swimsuit':'swim','cycling':'sport','costume':'special role'}[simple])
        if simple in ('tshirts','hoodies'):
            cues.add('casual')
        for style, pattern in PATTERNS.items():
            if pattern.search(label):
                (cues if strong else hints).add(style)
    return dict(pair=pair, item='0x'+item, pack='0x'+pair[:8], kind=kind, category=category,
                slot=raw, slot_id='0x'+slot, parent='0x'+parent, variants=variants,
                name=label, evidence=mode, source_item=('0x'+source_id if source_id else ''),
                name_category=label_group, cues=' | '.join(sorted(cues)), hints=' | '.join(sorted(hints)))


def summarize(items):
    clothing = [i for i in items if i['category']]
    groups = sorted({i['category'] for i in clothing})
    cues = sorted({c for i in clothing for c in i['cues'].split(' | ') if c})
    hints = sorted({c for i in clothing for c in i['hints'].split(' | ') if c and c not in cues})
    named, weaker = [], []
    for item in clothing:
        if not item['name']:
            continue
        (weaker if 'hint' in item['evidence'] else named).append(item['name'])
    if not cues and any(re.search(r'\b(jean shorts|sun dress|cropped tank top)\b', n, re.I) for n in named):
        cues = ['casual']
        hints = [h for h in hints if h!='casual']
    status = 'mixed' if len(cues)>1 else (cues[0] if cues else 'unclassified')
    # Keep mixed evidence intact. Offer a secondary filter for specific cues
    # paired only with everyday basics such as a tee or sneakers.
    distinctive = sorted(set(cues)-{'casual'})
    focus = distinctive[0] if len(distinctive)==1 else status
    if status=='unclassified' and 'Skirts' in groups and 'Blouse Shirt' in ' '.join(named):
        hints = sorted(set(hints)|{'office separates'})
    return dict(style=status, focus=focus, cues=' | '.join(cues), weaker_cues=' | '.join(hints),
                categories=' | '.join(groups), names=' | '.join(named), name_hints=' | '.join(weaker),
                components=len(items), clothing_and_accessories=len(clothing), named=len(named),
                base_appearance=sum(i['kind']=='base appearance' for i in items),
                unknown=sum(i['kind']=='unknown' for i in items))


def report(folder, refs, partial=False):
    catalogue_rows = catalogue(folder / 'VISE-outfits.json')
    raw = json.loads((folder / ('garments-progress.json' if partial else 'VISE-garment-kits.json')).read_text())
    jobs, definitions = raw['models'], raw['definitions']
    verify(raw['build']=='1.0.2.1', 'build mismatch')
    tables, slots = wardrobe(refs), categories(refs)
    evidence = defaultdict(list)
    for row in (read_csv(folder / 'Appearance-evidence.csv') if (folder / 'Appearance-evidence.csv').exists() else []):
        evidence[(row['key'], row['outfit'])].append(row)
    index, items, checks = [], {}, []
    for key, model in catalogue_rows.items():
        if key not in jobs and partial:
            continue
        data = jobs[key]
        for i,(oid,root) in enumerate(zip(model['ids'], data['roots'], strict=True)):
            pairs = expand(root, data['kits'])
            verify(pairs, 'empty kit ' + root)
            for pair in pairs:
                if pair not in items:
                    items[pair] = describe(pair, definitions, tables, slots)
            row = dict(model=model['model'], model_key=key, kit=model['kit'], index_zero_based=i,
                       outfit_id=oid, root='0x'+root)
            statuses = []
            for observed in evidence.get((key,oid), ()):
                old, new = Counter(observed['pairs'].split()), Counter(pairs)
                delta = list(((old-new)+(new-old)).elements())
                different_slots = [definitions.get(p[8:], [ZERO,ZERO])[1] for p in delta]
                if not delta:
                    status = 'match'
                elif set(different_slots) == {'83BC550A'}:
                    status = 'hair color only'
                else:
                    status = 'differs'
                statuses.append(status)
                checks.append(dict(**row, result=status, observations=observed['times'],
                                   changed_slots=' | '.join(slots[0].get(s,s) for s in different_slots),
                                   only_in_table=' '.join((new-old).elements()),
                                   only_in_readback=' '.join((old-new).elements())))
            comparison = next((label for label in ('differs','hair color only','match')
                               if label in statuses), 'table only')
            index.append(dict(**row, **summarize([items[p] for p in pairs]),
                              prior_readback=comparison, pairs=' '.join(pairs)))
    if not partial:
        verify(len(index)==sum(len(m['ids']) for m in catalogue_rows.values()) and len(checks)==sum(map(len,evidence.values())), 'coverage error')
    stats = dict(build=raw['build'], models=len(jobs), outfits=len(index), distinct_pairs=len(items),
                 component_uses=sum(r['components'] for r in index),
                 categories_available=sum(bool(r['categories']) for r in index),
                 named_piece_available=sum(bool(r['named']) for r in index),
                 all_recognized_slots_named=sum(0<r['named']==r['clothing_and_accessories'] for r in index),
                 unknown_component_uses=sum(r['unknown'] for r in index),
                 recognized_clothing_uses=sum(r['clothing_and_accessories'] for r in index),
                 named_clothing_uses=sum(r['named'] for r in index),
                 styles=Counter(r['style'] for r in index), readbacks=Counter(r['result'] for r in checks),
                 observations=sum(int(r['observations']) for r in checks), conflicts=len(raw['conflicts']),
                 missing_definitions=sum(v['variants'] is None for v in items.values()),
                 distinct_kinds=Counter(r['kind'] for r in items.values()),
                 name_evidence=Counter(r['evidence'] for r in items.values() if r['category']))
    print(json.dumps(stats, indent=2))
    target = folder/'preview' if partial else folder
    target.mkdir(exist_ok=True)
    for file, rows in [('Outfit-clothing',index),('Item-variants',list(items.values())),
                       ('Prior-readback-checks',checks)]:
        if rows:
            write_csv(target / (file+'.csv'), rows, list(rows[0]))
    (target/'Clothing-summary.json').write_text(json.dumps(stats,indent=2),encoding='utf-8')
    return stats


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('folder',type=Path)
    ap.add_argument('refs',type=Path)
    ap.add_argument('--partial',action='store_true')
    args = ap.parse_args()
    report(args.folder,args.refs,args.partial)
