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
(stages["base"]/"tests/pivot.gd").write_text(prefix+"\tconst STATIC=preload(\"res://scripts/maps/current523_static_spr.gd\")\n\tvar f:Variant=world.field_map\n\tvar seen:Dictionary={}\n\tvar points:Dictionary={}\n\tvar records:Dictionary={}\n\tvar occupied:Dictionary={}\n\tfor npc:Dictionary in f.data.npc_spawn:\n\t\toccupied[Vector2i(npc.source_position[0],npc.source_position[1])]=npc.source523_sprite_id\n\tfor origin:Vector2i in f._source_chunks:\n\t\tvar row:Dictionary=f._raw.read_member(f._source_chunks[origin])\n\t\tif row.is_empty():continue\n\t\tvar tail:PackedByteArray=row.sections.tail\n\t\tif tail.is_empty():continue\n\t\tvar detail:=STATIC.parse_tail(tail)\n\t\tif not detail.ok:continue\n\t\tfor r:Dictionary in detail.records:\n\t\t\tvar sid:int=r.sprite_id\n\t\t\tvar p:=Vector2i(r.raw_x,r.raw_y)\n\t\t\tseen[sid]=seen.get(sid,0)+1\n\t\t\tpoints.get_or_add(p,[]).append(sid)\n\t\t\trecords.get_or_add(sid,[]).append(p)\n\tvar groups:Dictionary={}\n\tfor r:Dictionary in DEF.rows(\"SpriteGroup\"):groups[int(r.ID)]=str(r.Name)\n\tfor key:String in [\"SpecialSprite\",\"SpriteGroupData\",\"ClientMapObject\",\"EarthObjectInteractionCells\",\"EarthObjectAttribute\",\"EarthObjectAttributeType\"]:\n\t\tvar n:int=DEF.row_count(key)\n\t\tif n==0:continue\n\t\tvar first:Dictionary=DEF.row_at(key,0)\n\t\tvar counts:Dictionary={}\n\t\tvar labels:Dictionary={}\n\t\tvar exact:=0\n\t\tfor ix:int in n:\n\t\t\tvar row:Dictionary=DEF.row_at(key,ix)\n\t\t\tif key==\"EarthObjectAttributeType\":\n\t\t\t\tlabels[row.ID]=row.get(\"Name\",\"\")\n\t\t\t\tcontinue\n\t\t\tvar sid:=int(row.get(\"SpriteID\",0))\n\t\t\tif key==\"ClientMapObject\" and int(row.LandID)==4:\n\t\t\t\tvar point:=Vector2i(row.X,row.Y)\n\t\t\t\tvar info:Dictionary=f.source_cell_info(point)\n\t\t\t\tvar test:=str([info.status,occupied.has(point),points.has(point),row.SpeedBonus!=0,row.Light!=0])\n\t\t\t\tcounts[test]=counts.get(test,0)+1\n\t\t\t\tif sid in points.get(point,[]):exact+=1\n\t\t\tif not seen.has(sid):continue\n\t\t\tif key==\"SpecialSprite\":labels[sid]=str(row.Name)\n\t\t\tif key==\"SpriteGroupData\":labels[sid]=groups.get(int(row.SpriteGroupID),\"?\")\n\t\t\tif key==\"ClientMapObject\":labels[sid]=seen[sid]\n\t\tprint(\"PLAY_JOIN \",key,\" \",n,\" \",first.keys(),\" total=\",labels.size(),\" \",str(labels).left(340))\n\t\tif key==\"ClientMapObject\":print(\"PLAY_COLOCATED \",exact,\" \",str(counts).left(470))\n\t\tif key not in [\"SpecialSprite\",\"SpriteGroupData\"]:continue\n\t\tfor sid:int in labels.keys().slice(0,14):\n\t\t\tvar blocked:=0\n\t\t\tfor point:Vector2i in records[sid]:\n\t\t\t\tif f.source_cell_info(point).status==\"policy_blocked\":blocked+=1\n\t\t\tprint(\"PLAY_PLACED \",sid,\" \",labels[sid],\" \",blocked,\"/\",records[sid].size())\n\tprint(\"JOIN_DONE \",seen.size())\n\tworld.queue_free()\n\tawait process_frame\n\tquit(0)\n")
ok=test("base","pivot","JOIN_DONE",["--phone=1","--mode=stay","--idle=30","--twilight-cooked-actors="+str(pack/"cooked")])
print("PAIR_JOB",ok)
assert ok