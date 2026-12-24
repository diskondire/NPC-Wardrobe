from pathlib import Path
import csv
src=Path('local/streamer/npc_lab.luau')
s=src.read_text(encoding='utf8')
allow=[r for r in csv.DictReader(open('local/assessment.csv',encoding='utf-8-sig')) if r['decision']=='candidate']
assert len(allow)==7
s=s.replace('[NPC lab]','[WardTest U01]').replace('local function access(row)','local screening={\n'+''.join('    ["'+v['key']+'"]="'+v['model']+'", -- vise-validate: ignore\n' for v in allow)+'}\nlocal function access(row)').replace('    return row[4] or "Missing policy"','    if row[4]=="Manual" and screening[row[1]]==row[2] then return "Batch" end\n    return "Disabled"')
s=s.replace('for _,b in {1,2,3,4,5} do','for _,b in {5} do').replace('assert(#plan>0 and #plan<=limit','assert(#plan==7 and #plan<=limit')
s=s.replace('local announced=false','local announced=false').replace('        log("F5 NPC Laboratory ready. Full NPC 2760 / RydeME 643. Next Untested: all remaining. NUMPAD0 stops and clears lab NPCs.")','''        log("standalone screening start")
        assert(not vise.storage.get("attempted"),"already attempted")
        assert(vise.storage.set("attempted",true),"storage")
        menu.open=true
        startBatch()''')
s=s[:s.index('    if keypress("F5") then',s.index('local function tick()'))]+s[s.index('    autoTick()\n    overlapRepeat()'):]
s=s[:s.index('    if menu.open or job or lab.replace or #lab.list>0 then return end',s.index('local function tick()'))]+'''end
vise.on_tick(function(dt)
    local ok,err=pcall(tick)
    if not ok then
        log("failed %s",tostring(err))
        autoError(err)
    end
end)
'''+s[s.index('vise.on_unload(function(reason)'):]
Path('local/screen.luau').write_text(s,encoding='utf8')
