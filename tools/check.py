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
(stages["base"]/"tests/pivot.gd").write_text(prefix+"\tconst DEF=preload(\"res://scripts/resources/current523_definition_rows.gd\")\n\tconst NPC=preload(\"res://scripts/npc/source523_town_npc_inputs.gd\")\n\tconst TOWN=preload(\"res://scripts/npc/source523_town_npcs.gd\")\n\tconst BANK=preload(\"res://scripts/resources/current523_source_bank.gd\")\n\tconst VIEW=preload(\"res://scripts/animation/original_source_preview.gd\")\n\tconst CS=preload(\"res://scripts/resources/cooked_actor_store.gd\")\n\tconst POLICY=preload(\"res://scripts/shop/market_removal_policy523.gd\")\n\tconst REM=preload(\"res://scripts/loot/retired_runtime_items523.gd\")\n\tconst STATIC=preload(\"res://scripts/maps/current523_static_spr.gd\")\n\tvar field:Variant=world.field_map\n\tvar seen:Dictionary={}\n\tfor parent in [361052,361142]:\n\t\tfor id:int in POLICY._direct_contents(parent):\n\t\t\tvar canonical:int=REM.RETIRED.PERIOD.canonical(id)\n\t\t\tvar reg:Dictionary=world._catalog_item_from_source_id(\"m523:item:\"+str(canonical))\n\t\t\tprint(\"PLAY_GRANT \",parent,\" \",id,\" -> \",canonical,\" gone=\",REM.item(id),\" base=\",REM.RETIRED.item(id),\" registered=\",not reg.is_empty(),\" canon_denied=\",REM.item(canonical))\n\tvar opts:Dictionary=BANK.options().options\n\tvar aligned:=0\n\tvar paired:=0\n\tvar unmatched:=0\n\tvar comparisons:=0\n\tvar deltas:=0\n\tfor holder in world.find_children(\"*\",\"Node2D\",true,false):\n\t\tif not holder.has_meta(\"source523_npc_id\") or not holder.has_meta(\"preview\"):continue\n\t\tvar p:Variant=holder.get_meta(\"preview\")\n\t\tvar dir:int=holder.get_meta(\"direction\")\n\t\tvar who:String=holder.get_meta(\"source523_npc_id\")\n\t\tvar id:int=holder.get_meta(\"source523_sprite_id\")\n\t\tvar owner:Variant=holder.get_parent()\n\t\tvar rec:Dictionary=TOWN.record(world,who)\n\t\tvar spawn:Dictionary=NPC._first(\"EarthObjectSpawn\",rec.source523_earth_object_spawn_id)\n\t\tvar territory:Dictionary=NPC._first(\"Territories\",int(spawn.TerritoriesID))\n\t\tvar source:=Vector2(floori((territory.StartX+territory.EndX)*0.5),floori((territory.StartY+territory.EndY)*0.5))\n\t\tvar expect:Vector2=field.coordinates.to_world(source)\n\t\tif expect==holder.global_position and p.global_position==expect:aligned+=1\n\t\telse:print(\"PLAY_MISPLACED \",id,\" \",expect-holder.global_position)\n\t\tif p._cooked==null or seen.has(id):continue\n\t\tseen[id]=true\n\t\tvar action:int=owner._action_memo.get(id,-1)\n\t\tvar raw:=VIEW.new()\n\t\traw.cached_frames=true\n\t\tCS.disabled=true\n\t\tvar loaded:=raw._configure_selected_roles(owner._selected(id,action,opts),\"idle\")\n\t\tCS.disabled=false\n\t\tif not loaded or raw._cooked!=null:\n\t\t\tunmatched+=1\n\t\t\traw.free()\n\t\t\tcontinue\n\t\tholder.add_child(raw)\n\t\tpaired+=1\n\t\tvar frames:Array=raw._playback_tracks.idle.directions[dir]\n\t\tvar dt:=0.0\n\t\tfor frame:Dictionary in frames:\n\t\t\tvar duration:=preload(\"res://scripts/animation/source_presentation_policy.gd\").duration(frame)\n\t\t\traw._clock=dt+0.5*duration\n\t\t\tp._clock=dt+0.5*duration\n\t\t\tdt+=duration\n\t\t\tif not raw.advance_reference_source(0.0,\"idle\",dir) or not p.advance_reference_source(0.0,\"idle\",dir):continue\n\t\t\tvar emitted:=_origins(raw)\n\t\t\tvar baked:=_origins(p)\n\t\t\tvar declared:Array=[]\n\t\t\tfor layer:Dictionary in frame.get(\"layers\",[]):\n\t\t\t\tif layer.get(\"kind\",\"\") in [\"body\",\"shadow\"]:declared.append([layer.kind,layer.offset])\n\t\t\tcomparisons+=1\n\t\t\tif emitted!=baked:deltas+=1\n\t\t\tif frame==frames.front():print(\"PLAY_ANCHOR \",id,\" d\",dir,\" \",source,\" rect=\",territory.EndX-territory.StartX,\",\",territory.EndY-territory.StartY,\" source=\",declared.slice(0,3),\" raw=\",emitted.slice(0,4),\" packed=\",baked.slice(0,4),\" frame=\",raw.last_source_frame,\"/\",p.last_source_frame,\" delta=\",raw.global_position-expect,\" \",p.global_position-expect)\n\t\traw.free()\n\tprint(\"PLAY_TOTAL \",aligned,\" \",seen.size(),\" \",paired,\" \",unmatched,\" \",comparisons,\" \",deltas)\n\tvar categories:Dictionary={}\n\tvar names:Dictionary={}\n\tfor row:Dictionary in DEF.rows(\"EarthObjectCategory\"):categories[int(row.ID)]=str(row.Name)\n\tprint(\"PLAY_CATEGORIES \",categories.values())\n\tfor row:Dictionary in DEF.rows(\"EarthObjectClass\"):\n\t\tvar sid:=int(row.get(\"SpriteID\",0))\n\t\tvar summary:Dictionary=names.get_or_add(sid,{})\n\t\tsummary[categories.get(int(row.get(\"EarthObjectCategoryID\",-1)),\"?\")]=true\n\tvar matched:Dictionary={}\n\tvar extras:Dictionary={}\n\tvar anchors:=0\n\tvar tails:=0\n\tvar hits:=0\n\tvar named:=0\n\tfor origin:Vector2i in field._source_chunks:\n\t\tvar row:Dictionary=field._raw.read_member(field._source_chunks[origin])\n\t\tif row.is_empty():continue\n\t\tvar tail:PackedByteArray=row.sections.tail\n\t\tif tail.is_empty():continue\n\t\tvar detail:=STATIC.parse_tail(tail)\n\t\tif not detail.ok:continue\n\t\tnamed+=tail.decode_u16(0)\n\t\ttails+=1\n\t\tfor spr:Dictionary in detail.records:\n\t\t\tvar sid:int=spr.sprite_id\n\t\t\tanchors+=1\n\t\t\tif names.has(sid):\n\t\t\t\thits+=1\n\t\t\t\tmatched[sid]=names[sid].keys()\n\t\t\tvar ext:Variant=spr.raw_extra\n\t\t\textras[ext]=extras.get(ext,0)+1\n\t\t\tfor target in [Vector2i(32991,33431),Vector2i(33086,32304),Vector2i(33038,33133),Vector2i(33091,32272)]:\n\t\t\t\tif Vector2i(spr.raw_x,spr.raw_y).distance_squared_to(target)<=2:print(\"PLAY_TAIL_NEAR \",target,\" \",sid,\" \",spr.raw_x,\",\",spr.raw_y,\" \",ext,\" \",names.get(sid,{}))\n\tvar cats:Dictionary={}\n\tfor vals:Array in matched.values():\n\t\tfor val in vals:cats[val]=cats.get(val,0)+1\n\tprint(\"PLAY_CLASS \",anchors,\" sprites, \",tails,\" chunks, \",named,\" named, \",hits,\" matched \",matched.size(),\" \",cats,\" extra variants \",extras.size(),\" first \",extras.keys().slice(0,5))\n\tprint(\"PIVOT_DONE \",aligned,\" \",paired)\n\tworld.queue_free()\n\tawait process_frame\n\tquit(0)\n\nfunc _origins(p:Node2D)->Array:\n\tvar out:Array=[]\n\tfor s:Sprite2D in p.find_children(\"*\",\"Sprite2D\",true,false):\n\t\tif not s.is_visible_in_tree() or s.texture==null:continue\n\t\tvar r:Rect2=s.get_rect()\n\t\tvar xy:Vector2=p.to_local(s.to_global(r.position))\n\t\tout.append([Vector2i(xy),Vector2i(r.size),s.flip_h,s.flip_v])\n\treturn out\n")
ok=test("base","pivot","PIVOT_DONE",["--phone=1","--mode=stay","--idle=380","--twilight-cooked-actors="+str(pack/"cooked")])
print("PAIR_JOB",ok)
assert ok