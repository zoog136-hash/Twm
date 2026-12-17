import subprocess, os, sys, json, hashlib, traceback, shutil
from pathlib import Path
from replay_523 import stage, engine, stages, work, temp, pack, pinned, launch, cli
pinned['base']='b1d084aedf3944037bc7b2179fec0a58b9d53a64'

def test(tag,case,marker,args=None,alias=None):
    root=stages[tag]
    name=alias or case
    if args is None:args=json.loads(Path('tools/ci_source523_pack_checks.json').read_bytes())['checks'].get(case,{}).get('args',[])
    path=root/'tests'/(case+'.gd')
    if not path.exists():shutil.copyfile(work/(tag+'-ref')/'tests'/(case+'.gd'),path)
    from re import findall
    scanned={path}
    todo=[path]
    while todo:
        f=todo.pop()
        for rel in findall(r'res://(tests/[A-Za-z_0-9/]+\.gd)',f.read_text()):
            other=root/rel
            src=work/(tag+'-ref')/rel
            if src.is_file() and other not in scanned:
                other.parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(src,other)
                scanned.add(other)
                todo.append(other)
    try:ok,lines=launch(name,root,cli(case)+args,work/('session-'+tag+'-'+name))
    except subprocess.TimeoutExpired as err:
        print("PLAY timeout",name,flush=True)
        ok=False
        lines=(err.output or b'').decode('utf-8','ignore').splitlines()
    good=False
    if not ok:print("PLAY exit",case,[s[:210] for s in lines if "ERROR" in s][:5],flush=True)
    for line in lines:
        if line.startswith(marker) and 'skip_reason' not in line:
            good=True
            if marker.startswith("AUTO_HUNT_PROFILE"):
                import json as js
                report=js.loads(line.split(" ",1)[1]).get("report",{})
                print("PLAY hunt",tag,str(report)[:720],list(report.keys()),flush=True)
        if line.startswith((marker,'AUTO_ROUTE_BENCH ','PLAY_','BODY_','SCENE_','ERROR:','SCRIPT ERROR')) or '_FAIL' in line:
            print('PLAY',tag,name,line[:950],flush=True)
    print('PLAY result',tag,name,good,ok,flush=True)
    return good and ok


pinned["trial"]="b1d084aedf3944037bc7b2179fec0a58b9d53a64"
stage('base')
src=(work/'base-ref'/'tests/benchmark_first_kill_drops.gd').read_text()
prefix=src[:src.index('\tvar killed: Dictionary')].replace('var entered: Variant','world.rng.seed=1783\n\tseed(1783)\n\tvar entered: Variant')
ok=[]
(stages["base"]/"tests/pivot.gd").write_text(prefix+"\tconst STATIC=preload(\"res://scripts/maps/current523_static_spr.gd\")\n\tvar f:Variant=world.field_map\n\tvar seen:Dictionary={}\n\tvar matched:Dictionary={}\n\tvar tails:Dictionary={}\n\tvar refs:Dictionary={}\n\tvar same:=0\n\tvar classes:Dictionary={}\n\tfor idx:int in DEF.row_count(\"NpcClass\"):\n\t\tvar row:Dictionary=DEF.row_at(\"NpcClass\",idx)\n\t\tvar sid:=int(row.get(\"Sprite\",0))\n\t\tif sid>0:classes.get_or_add(sid,[]).append(row)\n\tfor origin:Vector2i in f._source_chunks:\n\t\tvar row:Dictionary=f._raw.read_member(f._source_chunks[origin])\n\t\tif row.is_empty():continue\n\t\tvar tail:PackedByteArray=row.sections.tail\n\t\tif tail.is_empty():continue\n\t\tvar detail:=STATIC.parse_tail(tail)\n\t\tif not detail.ok:continue\n\t\tfor spr:Dictionary in detail.records:\n\t\t\tvar sid:int=spr.sprite_id\n\t\t\tvar p:=Vector2i(spr.raw_x,spr.raw_y)\n\t\t\tseen[sid]=seen.get(sid,0)+1\n\t\t\tvar tag:Variant=spr.raw_extra\n\t\t\tif tag!=null:tails.get_or_add(tag,{})[sid]=true\n\t\t\tif not classes.has(sid):continue\n\t\t\tvar info:Dictionary=f.source_cell_info(p)\n\t\t\tvar matches:Dictionary=matched.get_or_add(sid,{})\n\t\t\tmatches[info.status]=matches.get(info.status,0)+1\n\t\t\tif info.status==\"policy_blocked\":refs.get_or_add(sid,[]).append(p)\n\t\t\tfor placed:Dictionary in f.data.npc_spawn:\n\t\t\t\tif Vector2i(placed.source_position[0],placed.source_position[1])==p:same+=1\n\tfor sid:int in matched.keys().slice(0,30):\n\t\tvar row:Dictionary=classes[sid][0]\n\t\tvar descid:=int(row.get(\"DescId\",row.get(\"DescID\",-1)))\n\t\tvar desc:Dictionary=DEF.row(\"DescData_Korean\",descid) if descid>0 else {}\n\t\tprint(\"PLAY_NPC_CLASS \",sid,\" \",matched[sid],\" \",classes[sid].size(),\" \",str(row.get(\"Name\",\"\")).left(30),\" \",str(desc.get(\"Description\",\"\")).left(30),\" \",refs.get(sid,[]).slice(0,2))\n\tfor tag in tails:\n\t\tvar ids:Array=tails[tag].keys()\n\t\tprint(\"PLAY_METADATA \",tag,\" \",ids.size(),\" \",ids.slice(0,4))\n\tprint(\"META_DONE \",seen.size(),\" \",classes.size(),\" \",matched.size(),\" \",same)\n\tworld.queue_free()\n\tawait process_frame\n\tquit(0)\n")
ok=test("base","pivot","META_DONE",["--phone=1","--mode=stay","--idle=80","--twilight-cooked-actors="+str(pack/"cooked")])
print("PAIR_JOB",ok)
assert ok