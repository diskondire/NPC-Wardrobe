"""Offline passenger assessment. No live calls. Run from the standalone repository with the upstream report folder as argument."""
from pathlib import Path
from collections import Counter, defaultdict
from itertools import chain
import csv, sys, re, json, html
out=Path('local/passenger-review')
ref=Path(sys.argv[1])
def read(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as f: return list(csv.DictReader(f))
def write(name,rows):
    with (out/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def unique(rows,field):
    idx={r[field]:r for r in rows}
    assert len(idx)==len(rows),field
    return idx
def join(it):return ' | '.join(it)
base=unique(read(ref/'Tested-models.csv'),'key')
new=unique([x for x in read('local/forced-results.csv') if x['status']=='exact'],'key')
pilots=unique(read('local/Ultra-Fast.csv'),'key')
assert len(base)==688 and len(new)==589 and not base.keys()&new.keys()
models=base|new
assert pilots.keys()<=new.keys() and len(pilots)==7
meta=unique([r for r in read(ref/'Three-way-crosswalk.csv') if r['vise_key'] in models],'vise_key')
prior=unique([r for r in read(ref/'NPC-classification.csv') if r['VISE key'] in models],'VISE key')
assert models.keys()==meta.keys()==prior.keys()
items=unique(read('local/combined/Item-variants.csv'),'pair')
looks=defaultdict(list)
for r in read('local/combined/Outfit-clothing.csv'):
    if r['model_key'] in models:looks[r['model_key']].append(r)
catalog=json.loads(Path('local/combined/VISE-outfits.json').read_text())['models']
assert looks.keys()==models.keys()
dups=defaultdict(lambda:defaultdict(set))
for k,m in models.items():
    assert m['model']==meta[k]['model']==prior[k]['Model']==catalog[k]['model']
    assert [r['outfit_id'] for r in looks[k]]==catalog[k]['ids']
    ids=unique(looks[k],'outfit_id')
    if k in new:
        assert new[k]['cleanup']=='confirmed' and new[k]['expected']==new[k]['actual']==ids[new[k]['target']]['components']
    if k in pilots:assert pilots[k]['table_match']=='True' and pilots[k]['outfit'] in ids
    wardrobe=[]
    heads=set()
    for r in looks[k]:
        pairs=tuple(sorted(r['pairs'].split()))
        assert len(pairs)==int(r['components']) and r['model']==m['model']
        head=tuple(p for p in pairs if items[p]['slot']=='heads')
        heads.update(head)
        wardrobe.append(pairs)
        dups['identical full outfit'][pairs].add(k)
        dups['outfit ID'][r['outfit_id']].add(k)
        dups['root kit'][r['root']].add(k)
    name=m['model'].strip().casefold()
    for field,value in [('normalized name',name),('model kit',catalog[k]['kit']),('joaat',meta[k]['joaat']),('entire wardrobe',tuple(sorted(wardrobe))),('numbered family',re.sub(r'_\d+$','',name))]:
        dups[field][value].add(k)
    if len(heads)==1 and all(any(items[p]['slot']=='heads' for p in w) for w in wardrobe):
        dups['same fixed head'][next(iter(heads))].add(k)
stats={}
groups=[]
flags=defaultdict(list)
for field,buckets in dups.items():
    rep=[(v,s) for v,s in buckets.items() if len(s)>1]
    stats[field]=dict(groups=len(rep),models=len(set().union(*(s for v,s in rep))))
    for i,(v,s) in enumerate(rep,1):
        label=field+' '+str(i)
        if field not in ('outfit ID','root kit'):
            for k in s:flags[k].append(label)
        groups.append(dict(group=label,shared_value=v if isinstance(v,str) else 'sorted component comparison',count=len(s),keys=join(sorted(s)),models=join(models[k]['model'] for k in sorted(s))))
write('Shared-records.csv',groups)
upper={'T-Shirts & Tops','Shirts','Jackets & Coats','Hoodies','Sweatshirts'}
lower={'Shorts','Pants','Skirts'}
def screen(r):
    cats=set(r['categories'].split(' | '))
    cues=set((r['cues']+' | '+r['weaker_cues']).split(' | '))
    names=(r['names']+' '+r['name_hints']).lower()
    if cats&{'Body Armor','Masks','Helmets','holstersleg','holstersarm','holstersshoulder'} or 'special role' in cues or re.search(r'\b(?:police|swat|tactical|military|badge|security|costume|pilot)\b',names):
        return 'gear review'
    if 'swim' in cues or 'Bodysuits & Swimsuits' in cats or re.search(r'\bbikini\b',names):return 'beach review'
    if 'workwear' in cues or 'Aprons' in cats or re.search(r'\buniform\b',names):return 'work review'
    if 'Shoes' not in cats or not ((cats&upper and cats&lower) or 'Dresses & Jumpsuits' in cats):return 'coverage review'
    if 'sport' in cues:return 'sport'
    return 'everyday'
audit=[]; detail=[]; candidates=[]
for k,m in models.items():
    x=meta[k]; p=prior[k]; role=p['Role cue']; name=m['model']; category=x['kerosene']
    evidence=[]
    for r in looks[k]:
        oid=r['outfit_id']
        ev=r['prior_readback']
        if k in pilots and pilots[k]['outfit']==oid:ev='pilot match'
        if k in new and new[k]['target']==oid:ev='forced match' if new[k]['initial_match']=='false' else 'already matched'
        kind=screen(r)
        pairs=r['pairs'].split()
        if kind in ('everyday','sport') and (len(set(pairs))!=len(pairs) or len(pairs)>96):kind='rebuild review'
        grade={'forced match':5,'already matched':4,'pilot match':3,'match':3,'hair color only':2,'table only':1,'differs':0}[ev]
        evidence.append((kind,grade,ev,r))
        detail.append(dict(model=name,key=k,outfit=oid,screen=kind,evidence=ev,cues=r['cues'],categories=r['categories'],garments=r['names'],unknown_components=r['unknown']))
    options=[v for v in evidence if v[0] in ('everyday','sport') and v[1]>0]
    best=max(options,key=lambda v:(v[1]>=3,v[0]=='everyday',v[1],int(v[3]['named']),-int(v[3]['unknown'])),default=None)
    concerns=[]
    if x['rig'] not in ('ambient_malebody','ambient_femalebody') or p['Scale x1000']!='1000':concerns.append('seat fit')
    if x['motion']!='standard_ped' or x['navigation']!='standard_ped' or x['response']!='standard_ped' or x['spawn_preference']!='DSP_NORMAL' or x['loadout'] not in ('','loadout_default'):concerns.append('technical profile')
    if category in ('Story Characters','Celebrities & Cameos'):concerns.append('recognizable character')
    if category in ('Story Missions','Random Events','Mission & Other','Exploration & Secrets'):concerns.append('scripted identity')
    if role in ('Weapons venue staff','Service role unclear','Performer','Entertainment role') or re.search('security|armored|hospitalpatient|tweaker|junkie|addict|dodos_rising|shooting|ammunation',name):concerns.append('special role or state')
    if x['personality'] in ('excon','biker'):concerns.append('behaviour review')
    if not options:concerns.append('no everyday or sport look cleared')
    counts=Counter(v[0] for v in evidence)
    if any(c in concerns for c in ('seat fit','technical profile')):tier='5 Fit or technical review'
    elif any(c!='no everyday or sport look cleared' for c in concerns):tier='4 Identity or role review'
    elif not options:tier='3 Clothing review'
    elif role in ('Ambient civilian','Tattoo customer') and best[0]=='everyday' and category not in ('Drivers & Transport',) and not re.search('driver|uniform|staff|operator',name):
        tier='1 General shortlist'
    else:tier='2 Context shortlist'
    route=('Sport or leisure' if best and best[0]=='sport' else 'General' if tier.startswith('1') else 'Off duty or role-specific' if tier.startswith('2') else 'Review first')
    rec=dict(model=name,key=k,tier=tier,cohort='Original 688' if k in base else 'Forced 589',role=role,category=category,prior=x['passenger'],reason=join(concerns) or route,rig=x['rig'],scale=p['Scale x1000'],personality=x['personality'] or 'unspecified',looks=len(evidence),everyday=counts['everyday'],sport=counts['sport'],beach_review=counts['beach review'],work_review=counts['work review'],gear_review=counts['gear review'],coverage_review=counts['coverage review'],rebuild_review=counts['rebuild review'],preferred_id=best[3]['outfit_id'] if best else '',preferred_evidence=best[2] if best else '',preferred_categories=best[3]['categories'] if best else '',preferred_names=best[3]['names'] if best else '',exact_readback=bool(best and best[1]>=3),all_looks_pass_screen=len(options)==len(evidence),shared_records=join(flags[k]),ride_verification='unverified')
    audit.append(rec)
    if tier[0] in '12':candidates.append(rec)
audit.sort(key=lambda r:(r['tier'],not r['exact_readback'],r['model']))
write('Model-assessment.csv',audit)
write('Outfit-assessment.csv',detail)
write('Ride-test-shortlist.csv',[x for x in audit if x in candidates])
print(stats)
print(Counter((x['tier'],x['cohort']) for x in audit))
print(len(detail),len(candidates),Counter((x['tier'],x['preferred_evidence']) for x in candidates))
print(Counter(x['category'] for x in candidates if x['tier'][0]=='1'))
print(Counter(x['category'] for x in candidates if x['tier'][0]=='2'))

assert len(audit)==1277 and len(detail)==19941
assert len({(d['key'],d['outfit']) for d in detail})==len(detail)
assert all(not b['tier'].startswith(('1','2')) or b['preferred_id'] for b in audit)
chosen={(x['key'],x['preferred_id']) for x in candidates}
assert len(chosen)==len(candidates)
assert len({tuple(sorted(r['pairs'].split())) for k in models for r in looks[k] if (k,r['outfit_id']) in chosen})==len(chosen)
summary=dict(models=len(audit),outfits=len(detail),identity=stats,tiers=Counter(x['tier'] for x in audit),preferred_evidence=Counter(x['preferred_evidence'] for x in candidates),all_looks_pass=sum(x['all_looks_pass_screen'] for x in candidates))
(out/'Summary.json').write_text(json.dumps(summary,indent=2))
page="""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Passenger review</title>
<style>
*{box-sizing:border-box}body{margin:0;font:15px/1.55 system-ui;background:#f5f7fa;color:#1b3246}main,header{padding:24px 5%}header{background:#10293b;color:white}h1{font-size:26px;margin:3px 0}header small{color:#91dfcf;letter-spacing:2px}p{max-width:95ch}section{display:flex;gap:10px;flex-wrap:wrap}section div{background:white;border:1px solid #dae5ed;padding:12px 20px;border-radius:10px;flex:1;min-width:140px}b{display:block;font-size:25px;color:#066658}input,select{font:inherit;padding:9px;border:1px solid #afc1ce;border-radius:7px;max-width:100%}input{flex:1;min-width:200px}summary{cursor:pointer;display:grid;grid-template-columns:2fr 1.3fr 1fr;gap:8px;padding:13px;overflow-wrap:anywhere}details{border-bottom:1px solid #dbe3ed;background:white}details[open]{background:#e7f3f3}article{padding:0 14px 15px}code{font-size:14px}a{color:#095a77}#count{margin:12px 0}summary:hover{background:#e1edf3}@media(max-width:760px){summary{grid-template-columns:1fr}}
</style>
<header><small>STANDALONE RESEARCH · GTA VI 1.0.2.1</small><h1>Passenger suitability review</h1>1,277 unique models · 19,941 model and outfit combinations · Offline assessment</header>
<main><section><div><b>270</b>General shortlist</div><div><b>253</b>Context shortlist</div><div><b>136</b>Clothing review</div><div><b>598</b>Identity or role review</div><div><b>20</b>Fit or technical review</div></section>
<p>Start with the 197 general candidates whose preferred clothing matched a prior readback. No vehicle entry, seat fit, ride behaviour or visual appearance was verified in this review. Expand any row for the evidence.</p>
<section><input id=q type=search placeholder="Model, key, role, garment or outfit" aria-label="Search"><select id=t aria-label="Group"><option value="">All groups</option></select><select id=e aria-label="Evidence"><option value="">All evidence</option><option value="yes">Exact preferred readback</option><option value="no">No exact preferred readback</option></select><select id=c aria-label="Population"><option value="">Both cohorts</option><option>Original 688</option><option>Forced 589</option></select></section>
<div id=count></div><div id=list></div>
<h2>How to interpret this screen</h2>
<p>The ordinary ride screen looks for shoes and either upper and lower garments or a dress or jumpsuit. It flags duty equipment, uniforms, swimwear, incomplete clothing evidence and reconstruction issues for review. A general candidate has an everyday look and an ambient or customer role. The context list includes sport and off-duty roles. Named characters, scripted roles, special states, unusual scale and larger rigs need separate checks. These are conservative research choices. A scripted label alone does not prove unsafe behaviour.</p>
<p>Exact means a prior full item and variant match. A forced match changed the initial appearance. Already matched means the requested combination was present before application. Table-only candidates have no prior matching observation for that choice. The preferred look favors observed evidence and everyday clothing. Entries under review retain their clothing leads.</p>
<p>The two cohorts have no duplicate keys, normalized names or entire wardrobes. There are 32 full outfit combinations shared across 48 models. None of the 523 preferred shortlist combinations repeat. Head and numbered family matches are clues only. An outfit ID alone is not unique.</p>
<p><a href="Model-assessment.csv">Models</a> · <a href="Ride-test-shortlist.csv">Shortlist</a> · <a href="Outfit-assessment.csv">Outfits</a> · <a href="Shared-records.csv">Shared records</a></p>
<script>
const data=__ROWS__, el=id=>document.getElementById(id);
for(const group of new Set(data.map(r=>r.tier)))el('t').add(new Option(group,group));
function draw(){
const list=el('list');list.replaceChildren();
for(const r of data){
 if(el('t').value&&r.tier!==el('t').value||el('c').value&&r.cohort!==el('c').value||el('e').value&&el('e').value!==(r.exact_readback?'yes':'no')||!Object.values(r).join(' ').toLowerCase().includes(el('q').value.trim().toLowerCase()))continue;
 const d=document.createElement('details'),s=document.createElement('summary'),a=document.createElement('article');
 for(const val of ['+ '+r.model,r.tier,r.preferred_evidence||'No selected look']){const span=document.createElement('span');span.textContent=val;s.append(span)}
 for(const val of [r.key+' · '+r.cohort+' · '+r.category+' · '+r.role,r.reason+' · '+r.rig+' · '+r.personality,r.looks+' looks · '+r.everyday+' everyday · '+r.sport+' sport · '+(r.all_looks_pass_screen?'All pass clothing screen':'Restrict outfit selection'),r.preferred_id+' '+r.preferred_categories,r.preferred_names,r.shared_records]){if(!val.trim())continue;const line=document.createElement('div');line.textContent=val;a.append(line)}
 d.append(s,a);list.append(d)}
el('count').textContent=list.children.length+' models'}
for(const id of ['q','t','c','e'])el(id).oninput=draw;draw()
</script></html>"""
assert list(summary['tiers'].values())==[270,253,136,598,20]
(out/'Passenger-review.html').write_text(page.replace('__ROWS__',json.dumps(audit).replace('<',r'\u003c')),encoding='utf8')
