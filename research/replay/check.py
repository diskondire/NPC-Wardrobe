"""Offline only. Run from NPC-Wardrobe with python -B local/passenger-review/offline/check.py REPORT_FOLDER."""
import json,sys,csv,re
from pathlib import Path
from collections import Counter
from itertools import groupby
from dataclasses import dataclass,field
from random import Random
sys.path.insert(0,str(Path.cwd()))
from sdk import Wardrobe
from sdk.export import make_records,serialize
from research.collect_garments import catalogue,expand
if not __debug__: raise RuntimeError('Assertions must be enabled')
here=Path('local/passenger-review/offline')
ref=Path(sys.argv[1])
dbdir=Path('local/combined')
def read(p):
    with Path(p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def save(name,rows):
    with (here/name).open('w',encoding='utf-8-sig',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
def index(rows,cols):
    by={tuple(r[k] for k in cols):r for r in rows}
    assert len(by)==len(rows)
    return by
class Stop(Exception):pass
@dataclass
class Vehicle:
    count:int
    occupants:dict=field(default_factory=lambda:{-1:'driver'})
    reserved:dict=field(default_factory=dict)
    moving:bool=False
    trip:int=0
@dataclass
class Passenger:
    key:str
    vehicle:Vehicle
    seat:int
    phase:str='waiting'
    deadline:int=0
    releases:int=0
    start:int=0
    def check(self,ok,reason):
        if not ok:raise Stop(reason)
    def reserve(self,t):
        v=self.vehicle
        self.check(self.phase=='waiting','duplicate request')
        self.check(0<=self.seat<v.count,'invalid seat')
        self.check(self.seat not in v.occupants and self.seat not in v.reserved,'unavailable')
        self.check(not v.moving,'unsafe boarding')
        v.reserved[self.seat]=self.key
        self.phase='entering'
        self.deadline=t+8000
    def observe(self,v,t,exit_confirmed=False):
        self.check(v is self.vehicle,'wrong vehicle')
        self.check(self.phase not in ('waiting','closed'),'stale event')
        self.check(v.reserved.get(self.seat)==self.key,'reservation lost')
        if self.phase in ('entering','leaving'):self.check(t<self.deadline,'timeout')
        where=[s for s,k in v.occupants.items() if k==self.key]
        if self.phase=='entering':
            self.check(not v.moving,'unsafe boarding')
            if not where and self.seat not in v.occupants:return
            self.check(where==[self.seat],'wrong seat')
            self.phase='seated'
        elif self.phase=='leaving':
            self.check(not v.moving,'unsafe exit')
            if exit_confirmed:
                self.check(not where,'exit unconfirmed')
                self.close()
        else:
            self.check(where==[self.seat],'passenger lost')
            if self.phase=='seated' and v.moving:
                self.phase='riding'
                self.start=v.trip
    def dismiss(self,t):
        self.check(self.phase=='riding' and self.vehicle.trip>self.start,'ride incomplete')
        self.check(not self.vehicle.moving,'unsafe exit')
        self.observe(self.vehicle,t)
        self.phase='leaving'
        self.deadline=t+8000
    def close(self):
        if self.phase=='closed':return
        v=self.vehicle
        if v.reserved.get(self.seat)==self.key:del v.reserved[self.seat]
        # A reservation can be released without deleting an unknown occupant.
        self.phase='closed'
        self.releases+=1

def expect_stop(fn,reason):
    try:fn()
    except Stop as e:
        assert str(e)==reason,(e,reason)
    else:raise AssertionError(reason)
def travel(p):
    v=p.vehicle
    p.reserve(0)
    p.observe(v,100)
    assert p.phase=='entering'
    v.occupants[p.seat]=p.key
    p.observe(v,250)
    assert p.phase=='seated'
    v.moving=True
    for t in (500,750,1000):
        v.trip+=10
        p.observe(v,t)
        assert p.phase=='riding'
    v.moving=False
    p.dismiss(1250)
    assert p.phase=='leaving'
    del v.occupants[p.seat]
    p.observe(v,1500,True)
    p.close()
    assert p.releases==1 and p.phase=='closed' and p.seat not in v.reserved
def faults(k):
    def fresh(i=0):return Passenger(k,Vehicle(3),i)
    p=fresh(-1);expect_stop(lambda:p.reserve(0),'invalid seat')
    p=fresh(3);expect_stop(lambda:p.reserve(0),'invalid seat')
    p=fresh();v=p.vehicle;v.occupants[0]='other';expect_stop(lambda:p.reserve(0),'unavailable')
    p.close();assert v.occupants[0]=='other'
    p=fresh();v=p.vehicle;v.moving=True;expect_stop(lambda:p.reserve(0),'unsafe boarding')
    p=fresh();v=p.vehicle;p.reserve(0)
    expect_stop(lambda:p.reserve(0),'duplicate request')
    expect_stop(lambda:Passenger('peer',v,0).reserve(0),'unavailable')
    expect_stop(lambda:p.observe(Vehicle(3),1),'wrong vehicle')
    expect_stop(lambda:p.observe(v,8000),'timeout')
    p.close();p.close();assert not v.reserved and p.releases==1
    expect_stop(lambda:p.observe(v,9000),'stale event')
    p=fresh();v=p.vehicle;p.reserve(0);v.occupants[1]=k
    expect_stop(lambda:p.observe(v,50),'wrong seat')
    p.close()
    p=fresh();v=p.vehicle;p.reserve(0);v.occupants[0]=k;p.observe(v,50)
    expect_stop(lambda:p.dismiss(100),'ride incomplete')
    v.moving=True;p.observe(v,110);v.trip+=10
    expect_stop(lambda:p.dismiss(150),'unsafe exit')
    del v.occupants[0];expect_stop(lambda:p.observe(v,200),'passenger lost')
    p.close()
    p=fresh();v=p.vehicle;p.reserve(0);v.occupants[0]=k;p.observe(v,100)
    v.moving=True;p.observe(v,120);v.trip+=5;v.moving=False;p.dismiss(140)
    expect_stop(lambda:p.observe(v,150,True),'exit unconfirmed')
    expect_stop(lambda:p.observe(v,8140),'timeout')
    p.close();assert not v.reserved and v.occupants[0]==k
    p=fresh();v=p.vehicle;p.reserve(0);v.reserved[0]='peer'
    expect_stop(lambda:p.observe(v,1),'reservation lost')
    p.close();assert v.reserved[0]=='peer'
    return 16

queue=read(here.parent/'Ride-test-shortlist.csv')
def stage(x):
    return (1 if x['tier'].startswith('1') else 3)+(x['exact_readback']!='True')
queue.sort(key=lambda x:(stage(x),x['model']))
assert Counter(map(stage,queue))=={1:197,2:73,3:198,4:55}
assert len(index(queue,['key']))==523
db=Wardrobe(dbdir)
src=catalogue(dbdir/'VISE-outfits.json')
kits=json.loads((dbdir/'VISE-garment-kits.json').read_text())
assert kits['build']=='1.0.2.1'
ped=index(json.loads(Path('local/references/durty-6052f63.json').read_text()),['Hash'])
cross=index([r for r in read(ref/'Three-way-crosswalk.csv') if r['vise_key']],['vise_key'])
allmodels=index(read(here.parent/'Model-assessment.csv'),['key'])
prior=index(read(dbdir/'Prior-readback-checks.csv'),['model_key','outfit_id'])
forced=index(read('local/forced-results.csv'),['key'])
records=[]; report=[]
for seq,r in enumerate(queue,1):
    key,oid=r['key'],r['preferred_id']
    assert allmodels[key,]==r and r['tier'][0] in '12'
    manifest=src[key]
    x=cross[key,]
    spec=ped[int(x['joaat'],16),]
    assert spec['FragName']==r['rig'] and spec['Scale']==1 and spec['PedSize']=='PS_MEDIUM'
    assert spec['PedCapsuleName'] in ('standard_female','standard_male','standard_player_male')
    assert all(spec[f]=='standard_ped' for f in ['MotionTaskDataSetName','NavCapabilitiesName','AmbientResponseProfile'])
    assert r['model']==manifest['model']==x['model']
    i=manifest['ids'].index(oid)
    kit=kits['models'][key]
    pairs=expand(kit['roots'][i],kit['kits'])
    parts=list(db.components(key,oid,include_all=True))
    assert [a['pair'] for a in parts]==pairs and len(pairs)==len(set(pairs))
    assert all(a['pack'][2:]+a['item'][2:]==a['pair'] for a in parts)
    entry,=make_records(db,key,outfit=oid)
    assert entry['pairs']==['0x'+p for p in pairs]
    assert json.loads(serialize([entry],'.json'))==[entry]
    lua=serialize([entry],'.luau')
    assert re.findall(r'model="(0x\w+)", outfit=(0x\w+)',lua)==[(key,oid)]
    assert re.findall(r'"(0x[A-F0-9]{16})"',lua)==[key,*entry['pairs']]
    if r['cohort']=='Forced 589':
        f=forced[key,]
        assert f['target']==oid and f['status']=='exact' and f['cleanup']=='confirmed'
    else:
        assert prior.get((key,oid),{}).get('result','table only')==r['preferred_evidence']
    records.append(entry)
    for count,seat in [(1,0),(3,0),(3,1),(3,2),(6,5)]:
        v=Vehicle(count);travel(Passenger(key,v,seat))
        assert v.occupants=={-1:'driver'} and not v.reserved
    checks=faults(key)
    report.append(dict(order=seq,stage=stage(r),model=r['model'],key=key,outfit=oid,components=len(pairs),
        rig=r['rig'],capsule=spec['PedCapsuleName'],age_tag=spec['AgeGroup'],prior=r['preferred_evidence'],
        all_outfits_pass=r['all_looks_pass_screen'],data_checks='pass',simulated_seat_cases=5,
        simulated_failure_checks=checks,native_passenger_test='not run'))
# Shared ride with overlapping seat reservations, rotating peers and independent drop-offs.
for i,row in enumerate(queue):
    v=Vehicle(3)
    party=[Passenger(queue[(i+j)%len(queue)]['key'],v,j) for j in range(3)]
    for p in party:
        p.reserve(0);v.occupants[p.seat]=p.key;p.observe(v,250)
    for p in reversed(party):
        v.moving=True
        for q in party:
            if q.phase!='closed':q.observe(v,500)
        v.trip+=10;v.moving=False;p.dismiss(750)
        del v.occupants[p.seat];p.observe(v,1000,True)
        assert len(v.reserved)==len(v.occupants)-1
    assert not v.reserved and v.occupants=={-1:'driver'}
save('Offline-results.csv',report)
assert len({x['model'] for x in records})==523
assert set(x['model'] for x in records).isdisjoint({k for (k,),v in allmodels.items() if v['tier'][0] not in '12'})
# Split under the VISE source size limit with headroom, without altering pair order.
for group,entries in groupby(zip(queue,records),key=lambda x:stage(x[0])):
    block=[e for _,e in entries]
    (here/f'stage-{group}.json').write_text(serialize(block,'.json'),encoding='utf8')
    for off in range(0,len(block),48):
        text=serialize(block[off:off+48],'.luau')
        assert len(text.encode())<240000
        (here/f'stage-{group}-{1+off//48}.luau').write_text(text,encoding='utf8')
print('PASS',len(records),'models',sum(len(e['pairs']) for e in records),'components',len(serialize(records,'.luau').encode()),'bytes unsplit')
print(Counter(r['capsule'] for r in report),Counter(r['age_tag'] for r in report))
print('range',min(r['components'] for r in report),max(r['components'] for r in report))
print('stages',Counter((r['stage'],r['all_outfits_pass']) for r in report))

# Deterministic stress run. Reuse one vehicle to expose leaked reservations.
rng=Random(523)
v=Vehicle(3)
for _ in range(10000):
    p=Passenger(rng.choice(queue)['key'],v,rng.randrange(3))
    travel(p)
    assert not v.reserved and not v.moving and v.occupants=={-1:'driver'}
# Read files from disk, including strings with leading zeros and unsigned high bits.
saved=[]
for group in range(1,5):
    chunk=json.loads((here/f'stage-{group}.json').read_text())
    actual=[]
    for file in sorted(here.glob(f'stage-{group}-*.luau')):
        for k,o,payload in re.findall(r'model="(0x\w+)", outfit=(0x\w+), pairs=\{(.*?)\}\}',file.read_text(encoding='utf8'),re.S):
            actual.append(dict(model=k,outfit=o,pairs=re.findall(r'"(0x[A-F0-9]{16})"',payload)))
    assert chunk==actual
    saved+=actual
assert saved==records
print('PASS repeated use and serialized file comparison')
