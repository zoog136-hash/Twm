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
(stages["base"]/"tests/pivot.gd").write_text(prefix+"\tconst DEF=preload(\"res://scripts/resources/current523_definition_rows.gd\")\n\tconst NPC=preload(\"res://scripts/npc/source523_town_npc_inputs.gd\")\n\tconst TOWN=preload(\"res://scripts/npc/source523_town_npcs.gd\")\n\tconst BANK=preload(\"res://scripts/resources/current523_source_bank.gd\")\n\tconst VIEW=preload(\"res://scripts/animation/original_source_preview.gd\")\n\tconst CS=preload(\"res://scripts/resources/cooked_actor_store.gd\")\n\tconst POLICY=preload(\"res://scripts/shop/market_removal_policy523.gd\")\n\tconst REM=preload(\"res://scripts/loot/retired_runtime_items523.gd\")\n\tconst STATIC=preload(\"res://scripts/maps/current523_static_spr.gd\")\n\tvar field:Variant=world.field_map\n\tvar seen:Dictionary={}\n\tvar opts:Dictionary=BANK.options().options\n\tvar aligned:=0\n\tvar paired:=0\n\tvar unmatched:=0\n\tvar comparisons:=0\n\tvar deltas:=0\n\tvar differences:=0\n\tvar mismatch:=0\n\tvar order_only:=0\n\tvar nozero:=0\n\tvar ground_shadow:=0\n\tvar geometry_checked:=0\n\tvar ground_origin:=0\n\tvar identity_fail:=0\n\tvar denied:Dictionary={}\n\tvar placed_objects:Dictionary={}\n\tfor record:Dictionary in field.data.npc_spawn:\n\t\tif record.get(\"source523_category\")!=\"MapObject\":continue\n\t\tvar point:=Vector2i(record.source_position[0],record.source_position[1])\n\t\tvar info:Dictionary=field.source_cell_info(point)\n\t\tplaced_objects.get_or_add(str(info.status),[]).append([record.source523_sprite_id,point,record.name.left(23)])\n\tfor k:String in placed_objects:print(\"PLAY_MAP_OBJECT \",k,\" \",placed_objects[k].size(),\" \",placed_objects[k].slice(0,10))\n\tvar table:Dictionary={}\n\tfor row:Dictionary in DEF.rows(\"EarthObjectCategory\"):table[int(row.ID)]=str(row.Name)\n\tvar ids:Dictionary={}\n\tfor row:Dictionary in DEF.rows(\"EarthObjectClass\"):\n\t\tif table.get(int(row.EarthObjectCategoryID))==\"MapObject\":\n\t\t\tids[row.ID]=[row.get(\"SpriteID\"),str(row.get(\"Name\")).left(24)]\n\tprint(\"PLAY_DECLARED \",ids.size(),\" \",ids.values().slice(0,17))\n\tfor holder in world.find_children(\"*\",\"Node2D\",true,false):\n\t\tif not holder.has_meta(\"source523_npc_id\") or not holder.has_meta(\"preview\"):continue\n\t\tvar p:Variant=holder.get_meta(\"preview\")\n\t\tvar dir:int=holder.get_meta(\"direction\")\n\t\tvar who:String=holder.get_meta(\"source523_npc_id\")\n\t\tvar id:int=holder.get_meta(\"source523_sprite_id\")\n\t\tvar owner:Variant=holder.get_parent()\n\t\tvar rec:Dictionary=TOWN.record(world,who)\n\t\tvar spawn:Dictionary=NPC._first(\"EarthObjectSpawn\",rec.source523_earth_object_spawn_id)\n\t\tvar territory:Dictionary=NPC._first(\"Territories\",int(spawn.TerritoriesID))\n\t\tvar source:=Vector2(floori((territory.StartX+territory.EndX)*0.5),floori((territory.StartY+territory.EndY)*0.5))\n\t\tvar expect:Vector2=field.coordinates.to_world(source)\n\t\tif expect==holder.global_position and p.global_position==expect:aligned+=1\n\t\telse:print(\"PLAY_MISPLACED \",id,\" \",expect-holder.global_position)\n\t\tif p._cooked==null or seen.has(id):continue\n\t\tseen[id]=true\n\t\tvar action:int=owner._action_memo.get(id,-1)\n\t\tvar raw:=VIEW.new()\n\t\traw.cached_frames=true\n\t\tCS.disabled=true\n\t\tvar loaded:=raw._configure_selected_roles(owner._selected(id,action,opts),\"idle\")\n\t\tCS.disabled=false\n\t\tif not loaded or raw._cooked!=null:\n\t\t\tvar error:String=str(raw.reference_bank_status.get(\"error\",\"unavailable\"))\n\t\t\tdenied[error]=denied.get(error,0)+1\n\t\t\tunmatched+=1\n\t\t\traw.free()\n\t\t\tcontinue\n\t\tholder.add_child(raw)\n\t\tpaired+=1\n\t\tvar frames:Array=raw._playback_tracks.idle.directions[dir]\n\t\tvar dt:=0.0\n\t\tfor frame:Dictionary in frames:\n\t\t\tvar duration:=preload(\"res://scripts/animation/source_presentation_policy.gd\").duration(frame)\n\t\t\traw._clock=dt+0.5*duration\n\t\t\tp._clock=dt+0.5*duration\n\t\t\tdt+=duration\n\t\t\tif not raw.advance_reference_source(0.0,\"idle\",dir) or not p.advance_reference_source(0.0,\"idle\",dir):continue\n\t\t\tvar emitted:=_origins(raw)\n\t\t\tvar baked:=_origins(p)\n\t\t\tvar declared:Array=[]\n\t\t\tfor layer:Dictionary in frame.get(\"layers\",[]):\n\t\t\t\tif layer.get(\"kind\",\"\") in [\"body\",\"shadow\"]:declared.append([layer.kind,layer.offset])\n\t\t\tcomparisons+=1\n\t\t\tif raw.last_source_frame!=p.last_source_frame:identity_fail+=1\n\t\t\tif emitted!=baked:\n\t\t\t\tdeltas+=1\n\t\t\t\temitted.sort_custom(func(a,b):return str(a)<str(b))\n\t\t\t\tbaked.sort_custom(func(a,b):return str(a)<str(b))\n\t\t\t\tif emitted==baked:order_only+=1\n\t\t\t\telse:\n\t\t\t\t\tdifferences+=1\n\t\t\t\t\tif differences<4:print(\"PLAY_DELTA \",id,\" \",emitted,\" \",baked)\n\t\t\tfor layer in declared:\n\t\t\t\tvar off:=Vector2i(layer[1][0],layer[1][1])\n\t\t\t\tvar found:=false\n\t\t\t\tfor rect in emitted:\n\t\t\t\t\tif rect[0]!=off:continue\n\t\t\t\t\tfound=true\n\t\t\t\t\tif layer[0]==\"shadow\":\n\t\t\t\t\t\tvar area:=Rect2i(rect[0],rect[1])\n\t\t\t\t\t\tvar left:Vector2=field.coordinates.half_tile_position(Vector2i(source),0,0)\n\t\t\t\t\t\tvar ground:=Vector2i(expect-left)\n\t\t\t\t\t\tground_shadow+=1\n\t\t\t\t\t\tif area.has_point(ground):geometry_checked+=1\n\t\t\t\t\t\tif area.has_point(Vector2i.ZERO):ground_origin+=1\n\t\t\t\t\t\tif not area.has_point(ground) and not area.has_point(Vector2i.ZERO):nozero+=1\n\t\t\t\t\tbreak\n\t\t\t\tif not found:mismatch+=1\n\t\t\tif frame==frames.front():print(\"PLAY_ANCHOR \",id,\" d\",dir,\" \",source,\" rect=\",territory.EndX-territory.StartX,\",\",territory.EndY-territory.StartY,\" source=\",declared.slice(0,3),\" raw=\",emitted.slice(0,4),\" packed=\",baked.slice(0,4),\" frame=\",raw.last_source_frame,\"/\",p.last_source_frame,\" delta=\",raw.global_position-expect,\" \",p.global_position-expect)\n\t\traw.free()\n\tprint(\"PLAY_TOTAL \",aligned,\" \",seen.size(),\" \",paired,\" \",unmatched,\" \",comparisons,\" \",deltas)\n\tprint(\"PLAY_REGISTRATION \",identity_fail,\" wrong frames, \",mismatch,\" missing raw layer origin, \",differences,\" geometry mismatches \",order_only,\" permutations \",str(denied).left(190))\n\tprint(\"PLAY_SHADOW \",ground_shadow,\" \",geometry_checked,\" \",ground_origin,\" \",nozero)\n\tprint(\"PIVOT_DONE \",aligned,\" \",paired)\n\tworld.queue_free()\n\tawait process_frame\n\tquit(0)\n\nfunc _origins(p:Node2D)->Array:\n\tvar out:Array=[]\n\tfor s:Sprite2D in p.find_children(\"*\",\"Sprite2D\",true,false):\n\t\tif not s.is_visible_in_tree() or s.texture==null:continue\n\t\tvar r:Rect2=s.get_rect()\n\t\tvar xy:Vector2=p.to_local(s.to_global(r.position))\n\t\tout.append([Vector2i(xy),Vector2i(r.size),s.flip_h,s.flip_v])\n\treturn out\n")
ok=test("base","pivot","PIVOT_DONE",["--phone=1","--mode=stay","--idle=380","--twilight-cooked-actors="+str(pack/"cooked")])
print("PAIR_JOB",ok)
assert ok