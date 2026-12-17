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
print('PLAY inventories',[(x.name,str(x.parent.relative_to(pack))[:65]) for x in pack.rglob('list_0.spr')][:4])
for mode in ['stay','direct']:
    (stages['base']/'tests/decor.gd').write_text(prefix+"\tvar field:Variant=world.field_map\n\tvar loaded:Dictionary={}\n\tvar totals:Dictionary={}\n\tfor holder:Node in world.find_children(\"Current523BankMapObjects\",\"\",true,false):\n\t\tprint(\"PLAY_HOLDERS \",mode,\" \",holder.get_child_count(),\" \",holder.manifest_path.get_file())\n\t\tfor child in holder.get_children():\n\t\t\tif not child.has_meta(\"sprite_id\"):continue\n\t\t\tvar k:String=child.get_meta(\"record_key\")\n\t\t\tvar parts:=k.split(\":\")\n\t\t\tvar id:int=child.get_meta(\"sprite_id\")\n\t\t\tvar cell:=Vector2i(int(parts[1]),int(parts[2]))\n\t\t\tvar c:Dictionary=field.source_cell_info(cell)\n\t\t\tvar entry:Array=totals.get_or_add(id,[0,0,0])\n\t\t\tif c.walkable:entry[0]+=1\n\t\t\telse:entry[1]+=1\n\t\t\tvar ring:=0\n\t\t\tfor step in field.DIRECTIONS:\n\t\t\t\tif field.source_cell_info(cell+step).walkable:ring+=1\n\t\t\tif not c.walkable and ring>=7:entry[2]+=1\n\t\t\tif loaded.has(id) and (c.walkable or ring<7):continue\n\t\t\tvar d:Dictionary=child.get_meta(\"shown_sprite\",{})\n\t\t\tvar decl:Dictionary=d.get(\"static_declaration\",{})\n\t\t\tif loaded.is_empty():\n\t\t\t\tprint(\"PLAY_KEYS \",field.policy,\" \",k,\" \",d.keys(),\" \",decl.keys(),\" \",d.frames[0].layers[0].keys())\n\t\t\t\tvar actor:Variant=holder._bank.call(\"_actor_registry\",\"sprite:\"+str(id))\n\t\t\t\tif actor is Dictionary:print(\"PLAY_REG \",actor.keys().slice(0,20))\n\t\t\tloaded[id]=true\n\t\t\tprint(\"PLAY_DECOR \",mode,\" \",k,\" \",c.raw_pair,\" \",ring,\" \",decl.get(\"source_name_raw\",decl.get(\"name\",\"\")),\" \",d.frames[0].layers[0].get(\"source_name\",\"\"))\n\tprint(\"PLAY_COUNTS \",mode,\" \",totals)\n\tprint(\"DECOR_DONE \",mode,\" \",loaded.size())\n\tworld.queue_free()\n\tawait process_frame\n\tquit(0 if loaded.size()>0 else 1)\n")
    args=['--land=4','--x=33267','--y=32414','--phone=1','--mode='+mode,'--idle=350','--twilight-cooked-actors='+str(pack/'cooked')]
    ok.append(test('base','decor','DECOR_DONE',args,mode))
print("PAIR_JOB",ok)
assert all(ok)