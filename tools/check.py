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
(stages["base"]/"tests/pivot.gd").write_text(prefix+"\tconst STATIC=preload(\"res://scripts/maps/current523_static_spr.gd\")\n\tvar f:Variant=world.field_map\n\tvar home:=Vector2i(33878,32038)\n\tvar occ:=0\n\tfor npc:Dictionary in f.data.npc_spawn:\n\t\tif Vector2i(npc.source_position[0],npc.source_position[1]).distance_squared_to(home)<=9:occ+=1\n\tfor r:Dictionary in DEF.rows(\"NpcClass\"):\n\t\tif int(r.get(\"Sprite\",0))!=764:continue\n\t\tprint(\"PLAY_FIRE_ID \",r.get(\"ID\"),\" \",r.get(\"Name\"),\" \",r.get(\"Category\"),\" \",r.get(\"MonsterClassID\"),\" \",r.get(\"TestNPC\"),\" \",r.keys().filter(func(k):return \"ovement\" in k or \"bject\" in k or \"ollis\" in k or \"assab\" in k or \"bstacle\" in k or \"lock\" in k))\n\tvar origin:Vector2i=f._source_origin(home)\n\tvar row:Dictionary=f._raw.read_member(f._source_chunks[origin])\n\tvar parts:Dictionary={}\n\tvar obj:PackedByteArray=row.sections.objects\n\tvar cover:PackedByteArray=row.sections.covers\n\tfor j in cover.decode_u16(0):\n\t\tvar ix:=2+j*6\n\t\tvar p:Vector2i=origin+Vector2i(cover[ix]>>1,cover[ix+1])\n\t\tparts.get_or_add(p,[]).append([0,-1,cover.decode_u32(ix+2)>>8])\n\tvar off:=4\n\tfor j in obj.decode_u32(0):\n\t\tvar num:=obj.decode_u16(off+2)\n\t\toff+=4\n\t\tfor part in num:\n\t\t\tvar p:Vector2i=origin+Vector2i(obj[off]>>1,obj[off+1])\n\t\t\tparts.get_or_add(p,[]).append([num,obj[off+2],obj.decode_u32(off+3)>>8])\n\t\t\toff+=7\n\tvar tx:=STATIC.parse_tail(row.sections.tail)\n\tfor r:Dictionary in tx.records:\n\t\tvar cell:=Vector2i(r.raw_x,r.raw_y)\n\t\tif cell.distance_squared_to(home)<=16:print(\"PLAY_FIRE_OTHER \",cell,\" \",r.sprite_id,\" \",r.raw_extra)\n\tprint(\"PLAY_FIRE_JOIN \",origin,\" \",f.source_cell_info(home),\" other npc=\",occ,\" world=\",world.player.global_position,\" fire=\",f.coordinates.to_world(home))\n\tfor y:int in range(-4,5):\n\t\tvar lane:Array=[]\n\t\tfor x:int in range(-4,5):\n\t\t\tvar point:=home+Vector2i(x,y)\n\t\t\tvar inf:Dictionary=f.source_cell_info(point)\n\t\t\tvar raw:Array=inf.raw_pair\n\t\t\tvar floors:Array=inf.floor_pair\n\t\t\tlane.append([raw[0],raw[1],floors[0]>>8,floors[1]>>8,parts.get(point,[]).size()])\n\t\t\tif abs(x)<=1 and abs(y)<=1:print(\"PLAY_FIRE_PART \",x,\" \",y,\" \",parts.get(point,[]).slice(0,8))\n\t\tprint(\"PLAY_FIRE_ROW \",y,\" \",lane)\n\tvar focus:Vector2=f.coordinates.to_world(home)\n\tfor step:Vector2i in [Vector2i.RIGHT,Vector2i.DOWN,Vector2i(1,1),Vector2i(-1,1)]:\n\t\tvar u:Vector2=f.coordinates.to_world(home-step)\n\t\tvar v:Vector2=f.coordinates.to_world(home+step)\n\t\tvar path:Array=[]\n\t\tfor xy:Vector2 in f.path(u,v):path.append(xy-focus)\n\t\tprint(\"PLAY_FIRE_LINE \",step,\" \",f.walkable(u),\" \",f.walkable(v),\" \",f.line_clear(u,v),\" \",path.slice(0,6))\n\tfor holder in world.find_children(\"*\",\"Node2D\",true,false):\n\t\tif holder.get_meta(\"sprite_id\",-1)==764:\n\t\t\tprint(\"PLAY_FIRE_ACTUAL \",holder.global_position-focus,\" data=\",holder.get_meta_list(),\" visible=\",holder.is_visible_in_tree())\n\tprint(\"FIRE_DONE \",f.walkable(focus))\n\tworld.queue_free()\n\tawait process_frame\n\tquit(0)\n")
ok=test("base","pivot","FIRE_DONE",["--phone=1","--mode=direct","--land=4","--x=33878","--y=32038","--idle=300","--twilight-cooked-actors="+str(pack/"cooked")])
print("PAIR_JOB",ok)
assert ok