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
print("PAIR_JOB source identity indexes", [p.name for p in pack.rglob("list_*.spr")][:4], [p.name for p in pack.rglob("*declaration*.json")][:8])
(stages["base"]/"tests/pivot.gd").write_text(prefix+"\tconst SUPPLY=preload(\"res://scripts/loot/patch523_item_inventory.gd\")\n\tconst REM=preload(\"res://scripts/loot/retired_runtime_items523.gd\")\n\tconst POL=preload(\"res://scripts/shop/market_removal_policy523.gd\")\n\tconst STATIC=preload(\"res://scripts/maps/current523_static_spr.gd\")\n\tvar f:Variant=world.field_map\n\tfor id:int in [179931,179941,181083,181093,361052,361142]:\n\t\tvar row:Dictionary=DEF.row(\"ItemClass\",id)\n\t\tvar namekey:String=str(DEF.row(\"DescData_Korean\",int(row.DescID)).get(\"Description\",\"\"))\n\t\tvar entries:Array=POL._direct_contents(id)\n\t\tvar results:Dictionary={}\n\t\tfor rid:int in entries:\n\t\t\tvar variant:int=REM.RETIRED.PERIOD.canonical(rid)\n\t\t\tvar stage:Dictionary=SUPPLY.stage(world,[{\"item_class_id\":rid,\"amount\":1,\"bless_raw\":1,\"enchant\":0}],{\"kind\":\"isolated_fixture\"})\n\t\t\tvar alt:Dictionary=SUPPLY.stage(world,[{\"item_class_id\":variant,\"amount\":1,\"bless_raw\":1,\"enchant\":0}],{\"kind\":\"isolated_fixture\"}) if rid!=variant else stage\n\t\t\tvar key:=str([REM.item(rid),stage.get(\"ok\",false),rid!=variant,alt.get(\"ok\",false)])\n\t\t\tresults[key]=results.get(key,0)+1\n\t\tprint(\"PLAY_ACTIVE_BOX \",id,\" \",namekey.left(66),\" \",entries.size(),\" \",results)\n\tvar names:Array=[]\n\tfor fn:String in DEF._archive.get_files():\n\t\tif not fn.begins_with(\"content/\") or not fn.ends_with(\".json\"):continue\n\t\tvar key:String=fn.get_file().get_basename()\n\t\tfor term in [\"Sprite\",\"Decor\",\"Foot\",\"MapObject\",\"EarthObject\",\"Anchor\",\"Obstacle\",\"Terrain\",\"Collision\",\"Tile\",\"GroundObject\",\"PropClass\",\"PropType\",\"Structure\"]:\n\t\t\tif key.contains(term):names.append(key);break\n\tprint(\"PLAY_META \",names.size(),\" \",names.slice(0,55))\n\tfor key:String in names:\n\t\tif key.contains(\"Sprite\") or key.contains(\"Decor\") or key.contains(\"Anchor\") or key.contains(\"EarthObjectClass\") or key.contains(\"MapObject\") or key.contains(\"Obstacle\") or key.contains(\"Collision\"):\n\t\t\tif DEF.row_count(key)>0:print(\"PLAY_KEYS \",key,\" \",str(DEF.row_at(key,0).keys()).left(360))\n\tvar seen:Dictionary={}\n\tvar named:Dictionary={}\n\tfor origin:Vector2i in f._source_chunks:\n\t\tvar row:Dictionary=f._raw.read_member(f._source_chunks[origin])\n\t\tif row.is_empty():continue\n\t\tvar tail:PackedByteArray=row.sections.tail\n\t\tif tail.is_empty():continue\n\t\tvar detail:=STATIC.parse_tail(tail)\n\t\tif not detail.ok:continue\n\t\tvar off:=2\n\t\tfor idx:int in tail.decode_u16(0):\n\t\t\tvar size:int=tail[off]\n\t\t\tvar token:String=tail.slice(off+1,off+1+size).get_string_from_ascii()\n\t\t\toff+=size+9\n\t\t\tnamed[token]=true\n\t\tfor spr:Dictionary in detail.records:\n\t\t\tseen[spr.sprite_id]=seen.get(spr.sprite_id,0)+1\n\tprint(\"PLAY_TAIL_LABELS \",named.size(),\" \",named.keys().slice(0,6))\n\tvar matched:Dictionary={}\n\tvar positive:Dictionary={}\n\tfor key:String in [\"NpcClass\",\"EarthObjectClass\"]:\n\t\tvar first:Dictionary=DEF.row_at(key,0)\n\t\tprint(\"PLAY_FIELDS \",key,\" \",first.keys().filter(func(k):return \"prite\" in k or \"lass\" in k or \"lock\" in k or \"ollision\" in k or \"bject\" in k or \"ateg\" in k))\n\t\tif not first.has(\"SpriteID\"):continue\n\t\tfor ix:int in DEF.row_count(key):\n\t\t\tvar r:Dictionary=DEF.row_at(key,ix)\n\t\t\tvar sid:=int(r.get(\"SpriteID\",0))\n\t\t\tif sid<=0 or not seen.has(sid):continue\n\t\t\tvar tag:String=str(r.get(\"Name\",\"\"))\n\t\t\tif not matched.has(sid):matched[sid]=[key,seen[sid],tag.left(36)]\n\t\t\tfor part in [\"장식\",\"바닥\",\"불꽃\",\"풀잎\",\"촛불\",\"잡초\",\"잔디\",\"바닥꽃\",\"낙엽\",\"데코\",\"효과\",\"Decoration\",\"decor\",\"꽃잎\",\"화분\"]:\n\t\t\t\tif tag.contains(part):positive[sid]=[key,seen[sid],tag.left(36)]\n\tfor sid:int in matched.keys().slice(0,12):print(\"PLAY_SID \",sid,\" \",matched[sid])\n\tprint(\"PLAY_TYPES \",seen.size(),\" \",matched.size(),\" \",positive.size(),\" \",str(positive).left(420))\n\tprint(\"DETAIL_DONE \",seen.size())\n\tworld.queue_free()\n\tawait process_frame\n\tquit(0)\n")
ok=test("base","pivot","DETAIL_DONE",["--phone=1","--mode=stay","--idle=90","--twilight-cooked-actors="+str(pack/"cooked")])
print("PAIR_JOB",ok)
assert ok