"""Produce a self-contained local catalogue that retains the full pair lists."""
import json
import sys
from pathlib import Path
from model_looks import read_csv


def build(folder):
    items, positions, models = [], {}, {}
    for r in read_csv(folder/'Item-variants.csv'):
        positions[r['pair']] = len(items)
        items.append([r[k] for k in ('pair','category','slot','name','evidence','kind','slot_id','cues','hints')])
    for row in read_csv(folder/'Outfit-clothing.csv'):
        d = models.setdefault(row['model_key'], [row['model'],row['kit'],[]])
        d[2].append([int(row['index_zero_based']), row['outfit_id'],row['style'],row['cues'],
                     row['weaker_cues'],row['prior_readback'],[positions[p] for p in row['pairs'].split()],row['focus']])
    payload = json.dumps([items,models],ensure_ascii=True,separators=(',',':')).replace('<',r'\u003c')
    (folder/'Clothing-catalogue.html').write_text(PAGE.replace('__DATA__',payload),encoding='utf8')


PAGE = """<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>NPC Laboratory · Clothing catalogue</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f3f5f7;color:#203145;font:15px/1.45 system-ui}
header{background:#102739;color:white;padding:20px 4vw;display:flex;align-items:center;gap:15px;flex-wrap:wrap}
header b{font-size:21px}header span{color:#a0e6dd}header strong{margin-left:auto;font-weight:500}
main{max-width:1700px;margin:auto;padding:20px 4vw;display:grid;grid-template-columns:minmax(290px,29%) minmax(0,1fr);gap:20px}
aside,article{border:1px solid #dce2e6;border-radius:10px;background:white;padding:18px;min-width:0}
aside{position:sticky;top:16px;display:flex;flex-direction:column;height:calc(100vh - 112px)}
h1{margin:2px 0;font-size:21px;overflow-wrap:anywhere}small,p,#count{color:#566e80;font-size:13px}
#count{padding:11px 4px}#models{overflow:auto}button,input,select{color:inherit;font:inherit;border:1px solid #bdcad2;border-radius:6px;padding:9px;background:white}
input{width:100%;margin-bottom:9px}.filters{display:grid;grid-template-columns:1fr 1fr;gap:6px}select{min-width:0;font-size:13px}
button{cursor:pointer;display:block;overflow-wrap:anywhere;width:100%;border:none;text-align:left;font-size:14px}
button:hover,summary:hover{background:#f3f7f8}.active{background:#ddf3ef;color:#095951;box-shadow:inset 3px 0 #007567}
details{border-top:1px solid #dce4eb}summary{padding:14px 5px;cursor:pointer;list-style:none}
summary:before{content:'+';display:inline-block;width:22px;color:#007567;font-weight:bold}details[open]>summary:before{content:'−'}
code{font-size:13px}summary code{margin:0 14px 0 8px}.cue{background:#e2f3ef;color:#0c6659;font-weight:600;border-radius:5px;padding:3px 8px;font-size:13px}
.weak{background:#f3f4f6;color:#495f70}summary small{display:block;margin:6px 0 0 22px}
table{width:100%;border-collapse:collapse;font-size:13px;text-align:left}th,td{padding:8px;background:#f6f9fa;border-bottom:1px solid white}
td small{font-size:12px}td code{white-space:nowrap}.scroll{overflow:auto;margin-bottom:14px}label{font-size:13px}
#meta{display:block;margin:4px 0 10px}#tools{display:flex;gap:10px;flex-wrap:wrap;justify-content:space-between;margin:14px 0}
@media(max-width:860px){main{display:block}aside{position:static;height:290px;margin-bottom:14px}header strong{margin:0}article{padding:12px}}
</style>
<header><b>NPC Laboratory</b><span>Clothing catalogue</span><strong id=total></strong></header>
<main><aside><input type=search id=q aria-label="Search catalogue" placeholder="Model, garment, outfit ID or item">
<div class=filters><select id=style aria-label="Style"><option value="">All styles</option></select>
<select id=prior aria-label="Readback"><option value="">All records</option><option>match</option><option>hair color only</option><option>differs</option><option>table only</option></select></div>
<div id=count></div><div id=models></div></aside>
<article><h1 id=title></h1><small id=meta></small>
<p>VISE · GTA VI 1.0.2.1 · Predefined components. Style cues come from slots and catalogue names. Family and item hints are weaker. “Match” compares all pairs with an earlier in-game readback. Visibility and fit remain unverified.</p>
<div id=tools><b id=shown></b><label><input style="width:auto" type=checkbox id=all> Include base and unknown components</label></div>
<div id=looks></div></article></main>
<script>
const [items,models]=__DATA__;
const el=id=>document.getElementById(id), node=(type,text,cls='')=>{const e=document.createElement(type);e.textContent=text;e.className=cls;return e};
const keys=Object.keys(models).sort((a,b)=>models[a][0].localeCompare(models[b][0]));
const num=x=>x.toLocaleString('en-US'), total=keys.reduce((n,k)=>n+models[k][2].length,0);
el('total').textContent=num(keys.length)+' models  ·  '+num(total)+' outfits';
const styles=new Set(); keys.forEach(k=>models[k][2].forEach(r=>styles.add(r[2])));
[...styles].sort().forEach(s=>el('style').add(new Option(s,s)));
const text=items.map(v=>[...v,'0x'+v[0].slice(8),'0x'+v[0].slice(0,8)].join(' ').toLowerCase());
let active='0x05FE32FB3876D61D',matches=new Map(),openID='0x0340C39B';
function display(){
 const m=models[active], rows=matches.get(active)||[];
 el('title').textContent=m?.[0]||'No results';
 el('meta').textContent=m?active+'   ·   Kit '+m[1]:'';
 el('shown').textContent=m?rows.length+' of '+m[2].length+' outfits':'Try another term or clear the filters.';
 const dest=el('looks');dest.replaceChildren();
 for(const [i,id,style,cue,hint,prior,refs,focus] of rows){
  const d=document.createElement('details'),s=node('summary','#'+i);
  const parts=refs.map(x=>items[x]),clothes=parts.filter(v=>v[1]);
  s.append(node('code',id),node('span',cue||style,'cue'+(cue?'':' weak')),node('small',prior+(focus!==style?' · specific cue '+focus:'')+' · '+clothes.length+' clothing and accessory slots · '+parts.length+' components'+(hint?' · weaker hints: '+hint:'')));
  s.append(node('small',clothes.map(v=>v[1]).join('  /  ')));
  d.append(s);dest.append(d);
  function fill(){
   if(d.children.length>1)return;
   const box=node('div','','scroll'),t=document.createElement('table'),head=t.createTHead().insertRow();
   for(const h of ['Category','Catalogue name','Evidence','Item / variant'])head.append(node('th',h));
   const body=t.createTBody();
   for(const [pair,cat,slot,name,evidence,kind,slotID,cues,hints] of (el('all').checked?parts:clothes)){
    const tr=body.insertRow();tr.insertCell().append(node('b',cat||kind),node('br',''),node('small',slot||slotID));
    tr.insertCell().append(node('span',name||'—'),node('br',''),node('small',cues||(hints?'Hint · '+hints:'')));
    tr.insertCell().textContent=evidence==='unmapped'&&cat?'slot only':evidence;
    tr.insertCell().append(node('code','0x'+pair.slice(8)),node('br',''),node('code','0x'+pair.slice(0,8)));
   }
   box.append(t);d.append(box);
  }
  d.ontoggle=()=>{if(d.open){openID=id;fill()}};
  if(id===openID||rows.length===1){fill();d.open=true}
 }
}
function search(){
 const q=el('q').value.trim().toLowerCase(),style=el('style').value,p=el('prior').value;
 const hits=q?text.map(s=>s.includes(q)):null;
 matches.clear();let n=0;
 for(const k of keys){
  const m=models[k],ok=!q||[k,m[0],m[1]].join(' ').toLowerCase().includes(q);
  const rows=m[2].filter(r=>(!style||r[2]===style)&&(!p||r[5]===p)&&(ok||r[1].toLowerCase().includes(q)||r[6].some(j=>hits[j])));
  if(rows.length){matches.set(k,rows);n+=rows.length}
 }
 if(!matches.has(active))active=matches.keys().next().value;
 el('count').textContent=num(matches.size)+' models · '+num(n)+' outfits';
 const list=el('models');list.replaceChildren();
 for(const [k,rows] of matches){
  const b=node('button',models[k][0],active===k?'active':'');b.append(node('br',''),node('small',rows.length+' outfits'));
  b.onclick=()=>{list.querySelector('.active')?.classList.remove('active');active=k;b.classList.add('active');openID=rows[0][1];display()};
  list.append(b);
 }
 display();
}
let timer;el('q').oninput=()=>{clearTimeout(timer);timer=setTimeout(search,120)};
el('style').onchange=el('prior').onchange=search;el('all').onchange=display;search();
</script></html>"""

if __name__ == '__main__':
    build(Path(sys.argv[1]))
