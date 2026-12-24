"""Reconcile local upstream snapshots. No network calls or game access."""
import argparse
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("refs", type=Path, help="folder containing kero/, ped098.hpp and durty-6052f63.json")
parser.add_argument("--report", type=Path, help="output CSV for all reconciled identities")
parser.add_argument("--prior", type=Path, help="optional earlier classification CSV for comparison")
args = parser.parse_args()
refs = args.refs

def read_csv(path):
    with path.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

def upstream(file, blob):
    data = (refs / file).read_bytes().replace(b'\r\n', b'\n')
    actual = hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()
    if actual != blob:
        raise ValueError(f'{file} changed ({actual}), review upstream before updating the pins')
    return data.decode('utf-8-sig')

def joaat(name):
    x = 0
    for c in name.lower().encode("ascii"):
        x = (x+c)*1025 & 0xffffffff
        x ^= x >> 6
    x = x*9 & 0xffffffff
    return ((x ^ (x >> 11))*32769) & 0xffffffff

def unique(pairs):
    out = {}
    for k, value in pairs:
        if k in out:
            raise ValueError(f'duplicate identifier {k}')
        out[k] = value
    return out

raw = upstream("kero/data/peds.txt","e0719ddaec35b8875b5512611e214413c492ff3b")
kero = unique((n,g.split('/')[0]) for g,n,*_ in
              (l.split('|') for l in raw.splitlines() if l and not l.startswith('#')))
bodies = unique((n,b) for b,n in re.findall(r"'(.)', \d+\},  // (\S+)",
                upstream("kero/src/ped_bodies.inc","50157452a8e42bdf683d6ebfe2dc9a79a3e26a7e")))
header = upstream("ped098.hpp","d6b1cb39e3c2b25d7f4701497f83cd7512c4e012")
cats = re.findall(r'\{"([^"]+)", \d+u, \d+u\}',header)
vise = unique((n,(cats[int(i)],key)) for n,i,key in
              re.findall(r'\{"([^"]+)", (\d+)u, (0x[A-F0-9]{16})ULL',header))
unique((key,n) for n,(_,key) in vise.items())
dump = unique((r["Hash"],r) for r in json.loads(upstream("durty-6052f63.json","6052f63f5b307ef35645b585694b17dab913f99c")))
index = unique((joaat(n),n) for n in sorted(kero.keys() | vise.keys()))
for h,r in dump.items():
    if r.get("Name"):
        assert joaat(r["Name"]) == h and index.get(h) == r["Name"]
    assert int(r["HexHash"],16) == h
assert (len(kero),len(vise),len(dump),len(index)) == (2540,2530,2714,2541)
script = refs.parent / "streamer/npc_lab.luau"
prefix, tail = script.read_text(encoding="utf8").split("-- BEGIN REVIEW GROUPS\n")
current, suffix = tail.split("-- END REVIEW GROUPS\n")
baseline = unique((n,h) for h,n in re.findall(r'\{"(0x[A-F0-9]{16})","(\w+)"',prefix))
assert len(baseline)==329 and all(vise[n][1]==h for n,h in baseline.items())
previous = unique((r['Model'],r) for r in read_csv(args.prior)) if args.prior else {}
prior = {n:r['Priority'] for n,r in previous.items()}
if args.prior:
    assert prior.keys()==kero.keys()
# Small policy overlay from the earlier screening. No duplicate model data.
selection = read_csv(refs / 'passenger-selection.csv')
policy = unique((index[int(r['joaat'],16)],r['previous_tier']) for r in selection)
picks = unique((int(r['sample_order']), index[int(r['joaat'],16)]) for r in selection if r['sample_order'])
assert set(picks)==set(range(1,78))
if prior:
    assert all(prior[n]==t for n,t in policy.items())

rigs = {'m':'ambient_malebody','f':'ambient_femalebody','M':'ambient_malexxl','F':'ambient_femalexxl'}

def gate(n, cat, vk, vcat, z, body):
    """Returns lab operation permission, never uses passenger ranking."""
    if not vk: return 'No VISE key'
    if not z: return 'No dump match'
    if cat=='Animals': return 'Animal rig'
    if cat in ('Mannequins','Arcade Games','Player & Protagonists') or z.get('PlayerPersonality'):
        return 'Special asset'
    if body not in rigs or z.get('FragName') != rigs[body]:
        return 'Rig hold'
    if any(z.get(key)!='standard_ped' for key in ('MotionTaskDataSetName','NavCapabilitiesName','AmbientResponseProfile')):
        return 'Motion hold'
    if z.get('DefaultSpawningPreference')!='DSP_NORMAL' or z.get('PedComponentSetName'):
        return 'Spawn profile'
    if z.get('Personality') in ('corpse','stripper') or re.search('nudist|_nude_|unstable|stripclub',n):
        return 'Special state'
    if (z.get('DefaultWeaponLoadout') not in (None,'loadout_default') or z.get('RelationshipGroup')
        or cat in ('Police & Law','Gangs','Security & Guards','SWAT & Tactical','Military & Coast Guard','Criminals & Prisoners')
        or vcat in ('Police & Law','Gangs') or (z.get('Personality') or '').startswith(('gang_','criminal'))):
        return 'Role risk'
    if n.startswith(('a_f_','a_m_','s_f_','s_m_')) and cat in (
        'Ambient Female','Ambient Male','Food & Drink','Shops & Retail','Service & Workers','Beach & Water',
        'Nightlife & Entertainment','Sports & Fitness','Trades & Labor','Tattoo & Salons') and not re.search(
        'hospitalpatients|rydeme|ammunation|shootingrange|shootinglodgestaff|security|wetsuit|highvis|bikinicarwash|dancernine|psychic|oomph|revealing|shirtless|dodos_rising|tweaker|junkie|cellericaaddict',n):
        return 'Batch'
    return 'Manual'

def passenger(n, z):
    if n in baseline: return 'Baseline'
    if n in ('s_f_x_kl_psychic_00','s_f_x_wb_oomph_00') and z.get('Personality') in ('gen_pop','service'):
        return 'New lead'
    t = policy.get(n)
    if t=='P3' and z.get('Personality') in ('biker','excon'): return 'Role review'
    return t or 'Outside'

full = defaultdict(list)
views = {k:defaultdict(list) for k in ('P1','P2','P3')}
rows = []
rank = {n:i for i,n in enumerate(policy)}
short = {'Nightlife & Entertainment':'Nightlife','Exploration & Secrets':'Exploration',
         'Drivers & Transport':'Transport','Service & Workers':'Service','Military & Coast Guard':'Military',
         'Celebrities & Cameos':'Cameos','Player & Protagonists':'Player'}
p1 = [n for n,t in policy.items() if t=='P1']
for h in sorted(index.keys() | dump.keys()):
    n = index.get(h,'')
    cat = kero.get(n,'')
    vcat,vk = vise.get(n,('',''))
    z = dump.get(h,{})
    b = bodies.get(n,'')
    permission = gate(n,cat,vk,vcat,z,b)
    tier = passenger(n,z)
    mismatch = ''
    if cat and vcat and cat!=vcat:
        mismatch = 'Role conflict' if cat=='Gangs' and vcat=='Police & Law' else 'Different labels'
    name = n or f'hash_{h:08X}'
    full[short.get(cat,cat) or ('VISE only' if vk else 'Hash only')].append((name,vk,b,permission))
    if tier in views or tier=='New lead':
        section = 'P3' if tier=='New lead' else tier
        label = short.get(cat,cat)
        if tier=='P1': label = 'First 18' if n in p1[:18] else 'Next 10'
        if tier=='New lead': label = 'New leads'
        views[section][label].append(name)
    rows.append(dict(model=n,joaat=f'{h:08X}',kerosene=cat,vise=vcat,vise_key=vk,
                     dump='named' if z.get('Name') else 'hash only' if z else 'absent',
                     label_check=mismatch,body=b,rig=z.get('FragName'),personality=z.get('Personality'),
                     relationship=z.get('RelationshipGroup'),loadout=z.get('DefaultWeaponLoadout'),
                     motion=z.get('MotionTaskDataSetName'),navigation=z.get('NavCapabilitiesName'),
                     response=z.get('AmbientResponseProfile'),spawn_preference=z.get('DefaultSpawningPreference'),
                     player_personality=z.get('PlayerPersonality'),components=z.get('PedComponentSetName'),
                     lab_permission=permission,original_group=previous.get(n,{}).get('Original group',''),
                     previous=prior.get(n,policy.get(n,'')),passenger=tier,
                     native='Not assessed by this crosswalk'))
by_name = {r['model']:r for r in rows if r['model']}
assert all(by_name[n]['lab_permission']=='Batch' for n in p1[:18])
assert all(by_name[n]['lab_permission']=='Batch' for n in picks.values()), [n for n in picks.values() if by_name[n]['lab_permission']!='Batch']
assert len(rows)==2760 and len(set(picks.values()) | set(p1[:18]))==95
enabled = {'Batch','Manual'}
if prior:
    assert all(by_name[n]['lab_permission'] not in enabled for n,t in prior.items() if t=='Hold')
    holds = [r for r in rows if r['original_group']=='Hold']
    assert len(holds)==41 and all(r['lab_permission'] not in enabled for r in holds)
    for r in rows:
        if r['passenger']=='New lead':
            evidence=previous[r['model']]
            assert evidence['Broad without truncated lists']=='Yes' and not evidence['Checks']
    print('specialists',Counter(r['lab_permission'] for r in rows if r['original_group']=='Specialist review'))
assert all(r['lab_permission'] not in enabled for r in rows if r['label_check']=='Role conflict')
assert all(r['lab_permission'] in enabled for r in rows if r['passenger'] not in ('Outside','Role review'))
assert sum(r['passenger'] not in ('Outside','Role review') for r in rows)==643
assert all(r['vise_key'] and r['dump']!='absent' and r['rig']==rigs[r['body']]
           for r in rows if r['lab_permission'] in enabled)
if args.report:
    with args.report.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
for key in ('lab_permission','passenger','label_check','dump'):
    print(key,Counter(r[key] for r in rows))
print('old to new permissions',Counter((r['previous'],r['lab_permission']) for r in rows))
print('catalogue membership',Counter((bool(r['kerosene']),bool(r['vise']),r['dump']!='absent') for r in rows))

# A single packed copy per model. Both views point to the same runtime rows.
out = ['local books={{"Baseline",directGroups},{"P1",{}},{"P2",{}},{"Specialists",{}},{"Full NPC",{}}}',
       'local sample77={}', 'do', '    local base,rows={},{}',
       '    for _,g in directGroups do for _,r in g[2] do base[r[2]]=r end end',
       '    local reasons={']
codes = sorted(set(r['lab_permission'] for r in rows))
assert len(codes)<=26
out += ['        '+chr(65+i)+'="'+c+'",' for i,c in enumerate(codes)]
out += ['    }','    local packed=[[']
numbers = {}
for g in sorted(full):
    out.append(':'+g)
    for n,vk,b,permission in sorted(full[g]):
        assert re.fullmatch('[a-zA-Z0-9_]+',n)
        numbers[n] = len(numbers)+1
        code = chr(65+codes.index(permission))
        out.append(code + ('@' if n in baseline else (vk[2:] if vk else '-'*16)+(b or '-') )+n)
out += [']]',
    '    local group',
    '    for line in packed:gmatch("[^\\r\\n]+") do',
    '        if line:sub(1,1)==":" then',
    '            group={line:sub(2),{}}',
    '            table.insert(books[5][2],group)',
    '        else',
    '            local r',
    '            if line:sub(2,2)=="@" then r=assert(base[line:sub(3)])',
    '            else',
    '                local hash=line:sub(2,17)',
    '                r={if hash:sub(1,1)=="-" then "" else "0x"..hash,line:sub(19),line:sub(18,18)}',
    '            end',
    '            r[4]=assert(reasons[line:sub(1,1)])',
    '            table.insert(group[2],r)',
    '            table.insert(rows,r)',
    '        end',
    '    end',
    '    local function add(b,label,ids)',
    '        local g={label,{}}',
    '        for i in ids:gmatch("%d+") do table.insert(g[2],assert(rows[tonumber(i)])) end',
    '        table.insert(books[b][2],g)',
    '    end']
for i,(tier,section) in enumerate(views.items(),2):
    for label,names in sorted(section.items()):
        order = sorted(names,key=lambda n:rank.get(n,9999))
        ids=' '.join(str(numbers[n]) for n in order)
        out.append(f'    add({i},"{label}","{ids}")')
ids=' '.join(str(numbers[picks[i]]) for i in range(1,78))
out += ['    for i in ("'+ids+'"):gmatch("%d+") do table.insert(sample77,rows[tonumber(i)]) end','end']
generated = "\n".join(out)+"\n"
assert current==generated, 'generated catalogue drift'
