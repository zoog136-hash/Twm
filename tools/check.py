import subprocess, os, sys, json, hashlib, traceback, shutil
from pathlib import Path
from replay_523 import stage, engine, stages, work, temp, pack, pinned, launch, cli
pinned['base']='1c6c6a145a978a125175c719764498d87d1a77f8'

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



pinned['trial']='1c6c6a145a978a125175c719764498d87d1a77f8'
stage('trial')
root=stages['trial']

def patch(p,old,new):
    path=root/p
    data=path.read_text()
    assert data.count(old)==1,(p,old)
    path.write_text(data.replace(old,new))

src=(work/'trial-ref'/'tests/benchmark_first_kill_drops.gd').read_text()
prefix=src[:src.index('\tvar killed: Dictionary')].replace('var entered: Variant','world.rng.seed=1783\n\tseed(1783)\n\tvar entered: Variant')
(root/"tests/scan.gd").write_text(prefix+"\tconst STATIC=preload(\"res://scripts/maps/current523_static_spr.gd\")\n\tvar f:Variant=world.field_map\n\tvar fire:=Vector2i(33878,32038)\n\tvar named:Dictionary={}\n\tfor n:Dictionary in DEF.rows(\"NpcClass\"):\n\t\tvar sid:=int(n.get(\"Sprite\",-1))\n\t\tif sid<1:continue\n\t\tnamed.get_or_add(sid,[]).append([int(n.ID),str(n.get(\"Name\",\"\")).left(42),n.get(\"Category\"),n.get(\"TestNPC\")])\n\tvar occupied:Dictionary={}\n\tvar portals:Array=world.current523_aden_source_portals()\n\tfor row:Dictionary in f.data.npc_spawn+portals:\n\t\tvar v:Variant=row.get(\"source_position\",[])\n\t\tif v is Array and v.size()==2:occupied[Vector2i(v[0],v[1])]=true\n\tprint(\"PLAY_PORTALS \",portals.size(),\" occupied=\",occupied.size(),\" \",portals[0].keys() if not portals.is_empty() else [])\n\tvar places:Dictionary={}\n\tvar sharing:Dictionary={}\n\tvar by_member:Dictionary={}\n\tvar collisions:Dictionary={}\n\tvar why:Dictionary={}\n\tvar total:=0\n\tfor origin:Vector2i in f._source_chunks:\n\t\tvar path:String=f._source_chunks[origin]\n\t\tvar row:Dictionary=f._raw.read_member(path)\n\t\tif row.is_empty():continue\n\t\tvar tail:PackedByteArray=row.sections.tail\n\t\tvar details:=STATIC.parse_tail(tail,int(row.source_bytes)-tail.size())\n\t\tif not details.ok:continue\n\t\tfor spr:Dictionary in details.records:\n\t\t\tvar p:=Vector2i(spr.raw_x,spr.raw_y)\n\t\t\ttotal+=1\n\t\t\tsharing.get_or_add(p,[]).append(spr.sprite_id)\n\t\t\tplaces[p]=int(places.get(p,0))+1\n\t\t\tby_member.get_or_add(origin,[]).append([p,spr.sprite_id,spr.source_byte_offset])\n\tvar fire_count:=0\n\tvar isolated:=0\n\tvar blocked_sites:=0\n\tfor origin:Vector2i in by_member:\n\t\tvar path:String=f._source_chunks[origin]\n\t\tvar row:Dictionary=f._raw.read_member(path)\n\t\tvar a:PackedByteArray=row.sections.attributes\n\t\tvar floor_refs:PackedByteArray=row.sections.floor\n\t\tvar art:Dictionary={}\n\t\tvar obj:PackedByteArray=row.sections.objects\n\t\tvar cov:PackedByteArray=row.sections.covers\n\t\tfor j in cov.decode_u16(0):\n\t\t\tvar off:=2+j*6\n\t\t\tart[Vector2i(cov[off]>>1,cov[off+1])]=true\n\t\tvar offset:=4\n\t\tfor j in obj.decode_u32(0):\n\t\t\tvar n:=obj.decode_u16(offset+2)\n\t\t\toffset+=4\n\t\t\tfor ix in n:\n\t\t\t\tart[Vector2i(obj[offset]>>1,obj[offset+1])]=true\n\t\t\t\toffset+=7\n\t\tfor rec:Array in by_member[origin]:\n\t\t\tvar raw:Vector2i=rec[0]\n\t\t\tvar local:=raw-origin\n\t\t\tvar sid:int=rec[1]\n\t\t\tvar mark:Vector2=f.coordinates.to_world(Vector2(raw),false)\n\t\t\tvar refpos:Vector2=f.coordinates.to_world(Vector2(raw),true)\n\t\t\tvar control:=raw==fire and sid==764\n\t\t\tif local.x<4 or local.y<4 or local.x>60 or local.y>60:\n\t\t\t\twhy.edge=int(why.get(\"edge\",0))+1\n\t\t\t\tcontinue\n\t\t\tvar footprint:Dictionary={}\n\t\t\tvar outer:=0\n\t\t\tvar obstruction:=0\n\t\t\tvar nearby:=0\n\t\t\tvar other:=0\n\t\t\tvar guard:=0\n\t\t\tvar dist:=INF\n\t\t\tvar peers9:Array=[]\n\t\t\tfor y in range(-3,4):\n\t\t\t\tfor x in range(-3,4):\n\t\t\t\t\tvar d:=Vector2i(x,y)\n\t\t\t\t\tvar c:=local+d\n\t\t\t\t\tvar i:int=c.y*64+c.x\n\t\t\t\t\tvar att:=a.decode_u32(i*4)\n\t\t\t\t\tvar solid:bool=(att&65537)!=0\n\t\t\t\t\tif occupied.has(raw+d):nearby+=1\n\t\t\t\t\tother+=int(places.get(raw+d,0))\n\t\t\t\t\tif sharing.has(raw+d):peers9.append([d,sharing[raw+d]])\n\t\t\t\t\tif floor_refs.decode_u32(i*8)==4294967295 or floor_refs.decode_u32(i*8+4)==4294967295:guard+=1\n\t\t\t\t\tif abs(x)<=1 and abs(y)<=1:\n\t\t\t\t\t\tif art.has(c):obstruction+=1\n\t\t\t\t\t\tif solid:\n\t\t\t\t\t\t\tfootprint[str(d)]=att\n\t\t\t\t\t\t\tdist=minf(dist,mark.distance_to(f.coordinates.to_world(Vector2(raw+d),true)))\n\t\t\t\t\telif abs(x)<=2 and abs(y)<=2 and solid:outer+=1\n\t\t\tif not footprint.is_empty():blocked_sites+=1\n\t\t\tvar reason:=\"empty\" if footprint.is_empty() else \"wall\" if outer>0 or guard>0 else \"occupant\" if nearby>0 else \"overlap\" if other>1 else \"other_art\" if obstruction>0 else \"ok\"\n\t\t\twhy[reason]=int(why.get(reason,0))+1\n\t\t\tif control:\n\t\t\t\tprint(\"PLAY_CONTROL \",path,\" \",row.source_sha256,\" \",rec,\" \",mark,\" vs \",refpos,\" \",footprint,\" \",[reason,outer,nearby,other,guard,obstruction])\n\t\t\t\tif row.source_sha256==\"c096e10eaf01cf623a122ece873214c4e1f35e1549c62758a92236ca7c56d92b\" and footprint.size()==3 and f.walkable(refpos):fire_count+=1\n\t\t\tif reason in [\"overlap\",\"other_art\",\"ok\"]:\n\t\t\t\tprint(\"PLAY_PASS2 \",reason,\" \",path,\" \",row.source_sha256,\" \",rec,\" \",mark,\" \",refpos,\" \",dist,\" \",footprint,\" \",named.get(sid,[]).slice(0,4),\" parts=\",obstruction,\" group=\",peers9)\n\t\t\tif reason!=\"ok\":continue\n\t\t\tisolated+=1\n\t\t\tcollisions[sid]=int(collisions.get(sid,0))+1\n\t\t\tif collisions[sid]<=2 or named.has(sid):\n\t\t\t\tprint(\"PLAY_SITE \",path,\" \",row.source_sha256,\" \",rec,\" \",mark,\" \",refpos,\" \",dist,\" \",footprint,\" \",named.get(sid,[]).slice(0,4))\n\tprint(\"PLAY_SUMMARY \",total,\" \",blocked_sites,\" \",isolated,\" \",why,\" \",collisions,\" \",fire_count)\n\tworld.queue_free()\n\tawait process_frame\n\tquit(0 if fire_count==1 else 1)\n")
assert test("trial","scan","PLAY_SUMMARY",["--phone=1","--mode=direct","--land=4","--x=33878","--y=32038","--idle=200","--twilight-cooked-actors="+str(pack/"cooked")])
