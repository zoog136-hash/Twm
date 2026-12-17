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
(stages["base"]/"tests/pivot.gd").write_text(prefix+"\tconst DEF=preload(\"res://scripts/resources/current523_definition_rows.gd\")\n\tconst NPC=preload(\"res://scripts/npc/source523_town_npc_inputs.gd\")\n\tconst TOWN=preload(\"res://scripts/npc/source523_town_npcs.gd\")\n\tconst BANK=preload(\"res://scripts/resources/current523_source_bank.gd\")\n\tconst VIEW=preload(\"res://scripts/animation/original_source_preview.gd\")\n\tconst CS=preload(\"res://scripts/resources/cooked_actor_store.gd\")\n\tconst POLICY=preload(\"res://scripts/shop/market_removal_policy523.gd\")\n\tconst REM=preload(\"res://scripts/loot/retired_runtime_items523.gd\")\n\tconst STATIC=preload(\"res://scripts/maps/current523_static_spr.gd\")\n\tvar field:Variant=world.field_map\n\tvar seen:Dictionary={}\n\tvar opts:Dictionary=BANK.options().options\n\tvar stats:Dictionary={}\n\tvar count:=0\n\tvar checked:=0\n\tfor holder:Node in world.find_children(\"*\",\"Node2D\",true,false):\n\t\tif not holder.has_meta(\"source523_npc_id\") or not holder.has_meta(\"preview\"):continue\n\t\tvar p:Variant=holder.get_meta(\"preview\")\n\t\tvar dir:int=holder.get_meta(\"direction\")\n\t\tvar who:String=holder.get_meta(\"source523_npc_id\")\n\t\tvar id:int=holder.get_meta(\"source523_sprite_id\")\n\t\tvar owner:Variant=holder.get_parent()\n\t\tvar action:int=owner._action_memo.get(id,-1)\n\t\tvar rec:Dictionary=TOWN.record(world,who)\n\t\tvar spawn:Dictionary=NPC._first(\"EarthObjectSpawn\",rec.source523_earth_object_spawn_id)\n\t\tvar territory:Dictionary=NPC._first(\"Territories\",int(spawn.TerritoriesID))\n\t\tvar src:=Vector2i(floori((territory.StartX+territory.EndX)*0.5),floori((territory.StartY+territory.EndY)*0.5))\n\t\tvar cell:Vector2=field.coordinates.to_world(Vector2(src))\n\t\tvar left:Vector2=field.coordinates.half_tile_position(src,0,0)\n\t\tvar right:Vector2=field.coordinates.half_tile_position(src,1,0)\n\t\tvar projection_delta:Vector2=cell-(left+Vector2(24,12))\n\t\tvar am:=str([action,p._cooked!=null])\n\t\tstats[am]=stats.get(am,0)+1\n\t\tvar frames:Array=p._playback_tracks.idle.directions[dir]\n\t\tif frames.is_empty():continue\n\t\tif p._cooked==null:continue\n\t\tvar other:=VIEW.new()\n\t\tCS.disabled=true\n\t\tvar ok:=other._configure_selected_roles(owner._selected(id,action,opts),\"idle\")\n\t\tCS.disabled=false\n\t\tvar native:Array=[]\n\t\tif ok and other._cooked==null:native=other._playback_tracks.idle.directions[dir]\n\t\tvar t:=0.0\n\t\tvar canvas:Transform2D=holder.get_canvas_transform()\n\t\tvar max_error:=0.0\n\t\tvar origin_error:=0.0\n\t\tvar shadow:=0\n\t\tvar shadow_at_holder:=0\n\t\tvar shadow_at_center:=0\n\t\tvar floor_min:=Vector2.INF\n\t\tvar floor_max:=-Vector2.INF\n\t\tvar misses:=0\n\t\tvar pixel_probe:Array=[]\n\t\tvar sampled:=0\n\t\tfor frame:Dictionary in frames:\n\t\t\tvar d:=preload(\"res://scripts/animation/source_presentation_policy.gd\").duration(frame)\n\t\t\tp._clock=t+d*0.5\n\t\t\tt+=d\n\t\t\tif not p.advance_reference_source(0.0,\"idle\",dir):continue\n\t\t\tsampled+=1\n\t\t\tvar labels:Dictionary={}\n\t\t\tif native.size()==frames.size():\n\t\t\t\tfor src_layer:Dictionary in native[sampled-1].get(\"layers\",[]):\n\t\t\t\t\tvar key:=Vector2i(src_layer.offset[0],src_layer.offset[1])\n\t\t\t\t\tlabels[key]=src_layer.get(\"kind\",\"unknown\")\n\t\t\tvar state:int=CS.state_for(p._cooked_entry,\"idle\",dir,int(frame.get(\"cooked_index\",sampled-1)),0.0,false)\n\t\t\tif state<0:continue\n\t\t\tvar items:PackedInt32Array=p._cooked.index.states[state]\n\t\t\tvar plan:Array=[]\n\t\t\tfor slot:int in range(0,items.size(),CS.FORMAT.ITEM_STRIDE):\n\t\t\t\tvar xy:=Vector2i(items[slot+1],items[slot+2])\n\t\t\t\tplan.append({\"kind\":labels.get(xy,\"cooked\"),\"offset\":[xy.x,xy.y]})\n\t\t\tfor layer:Dictionary in plan:\n\t\t\t\tif not layer.kind in [\"shadow\",\"body\",\"cooked\"]:continue\n\t\t\t\tvar off:=Vector2(layer.offset[0],layer.offset[1])\n\t\t\t\tvar s:Sprite2D=null\n\t\t\t\tfor child:Sprite2D in p.find_children(\"*\",\"Sprite2D\",true,false):\n\t\t\t\t\tif not child.is_visible_in_tree() or child.texture==null:continue\n\t\t\t\t\tvar pixel:Vector2=p.to_local(child.to_global(child.get_rect().position))\n\t\t\t\t\tif pixel.distance_to(off)<0.1:\n\t\t\t\t\t\ts=child\n\t\t\t\t\t\tbreak\n\t\t\t\tif s==null:\n\t\t\t\t\tmisses+=1\n\t\t\t\t\tcontinue\n\t\t\t\tchecked+=1\n\t\t\t\tvar rect:Rect2=s.get_rect()\n\t\t\t\tvar origin:Vector2=s.to_global(rect.position)\n\t\t\t\tvar screen:Vector2=s.get_global_transform_with_canvas()*rect.position\n\t\t\t\tmax_error=maxf(max_error,screen.distance_to(canvas*(cell+off)))\n\t\t\t\torigin_error=maxf(origin_error,(origin-off).distance_to(cell))\n\t\t\t\tif sampled==1:pixel_probe.append([layer.kind,off,origin,rect.size])\n\t\t\t\tif layer.kind==\"shadow\":\n\t\t\t\t\tvar shadow_area:=Rect2(origin,rect.size*s.global_scale)\n\t\t\t\t\tshadow+=1\n\t\t\t\t\tif shadow_area.has_point(cell):shadow_at_holder+=1\n\t\t\t\t\tif shadow_area.has_point(cell+(cell-left)):shadow_at_center+=1\n\t\t\t\t\tvar ct:Vector2=shadow_area.get_center()-cell\n\t\t\t\t\tfloor_min=floor_min.min(ct)\n\t\t\t\t\tfloor_max=floor_max.max(ct)\n\t\tother.free()\n\t\tcount+=1\n\t\tprint(\"PLAY_PROJ \",str(rec.name).left(30),\" sid=\",id,\" action=\",action,\" d=\",dir,\" src=\",src,\" holder=\",holder.global_position,\" delta=\",holder.global_position-cell,\" left/right=\",left,\"/\",right,\" terrain=\",projection_delta,\" view=\",p.global_position-cell,\" layers=\",pixel_probe,\" worldErr=\",origin_error,\" screenErr=\",max_error,\" frames=\",sampled,\"/\",frames.size(),\" skippedLayers=\",misses,\" shadow=\",shadow,\"/\",shadow_at_holder,\"/\",shadow_at_center,\" center=\",floor_min,\"..\",floor_max)\n\tprint(\"PLAY_COUNTS \",stats,\" total=\",count,\" layers=\",checked)\n\tvar placements:Dictionary={}\n\tfor origin:Vector2i in field._source_chunks:\n\t\tvar row:Dictionary=field._raw.read_member(field._source_chunks[origin])\n\t\tif row.is_empty():continue\n\t\tvar tail:PackedByteArray=row.sections.tail\n\t\tif tail.is_empty():continue\n\t\tvar detail:=STATIC.parse_tail(tail)\n\t\tif not detail.ok:continue\n\t\tfor spr:Dictionary in detail.records:\n\t\t\tvar pt:=Vector2i(spr.raw_x,spr.raw_y)\n\t\t\tif field.source_cell_info(pt).status==\"policy_blocked\":placements.get_or_add(spr.sprite_id,[]).append([pt.x,pt.y])\n\tvar file:=FileAccess.open(\"user://blocked.json\",FileAccess.WRITE)\n\tfile.store_string(JSON.stringify(placements))\n\tfile.close()\n\tprint(\"PIVOT_DONE \",count,\" \",placements.size())\n\tworld.queue_free()\n\tawait process_frame\n\tquit(0 if count>0 and checked>0 else 1)\n")
for kind in ['cooked']:
    args=["--phone=1","--mode=stay","--idle=380"]
    if kind=='cooked': args+=["--twilight-cooked-actors="+str(pack/"cooked")]
    ok.append(test("base","pivot","PIVOT_DONE",args,kind))
import re
files=[f for f in pack.rglob('*') if f.is_file() and f.name.lower().startswith('list_') and f.name.lower().endswith('.spr')]
import zipfile
sources=[]
for f in pack.rglob('*'):
    if not f.is_file():continue
    if f.suffix.lower() in ['.zip','.bundle'] and zipfile.is_zipfile(f):
        with zipfile.ZipFile(f) as z:
            for k in z.namelist():
                if 'list_' in k.lower() and k.lower().endswith('.spr'):
                    sources.append(z.read(k))
    if f.name.lower().endswith('.json') and any(t in f.name.lower() for t in ['spr','closure','declaration']):print("PLAY SOURCE",f.name[:65])
print('PLAY sprsources',len(sources))
blocked=next(work.rglob("blocked.json"),None)
print("PLAY lists",len(files),bool(blocked))
if blocked:
    points=json.loads(blocked.read_bytes())
    linked={}
    for raw in sources+[f.read_bytes() for f in files]:
        for m in re.finditer(rb"(?m)^[ \t]*#([0-9]+)[ \t]+([0-9]+)(?:=([0-9]+))?[ \t]*([^\r\n]{0,60})",raw):
            k=m[1].decode()
            if k in points:linked[k]=m[4].decode("utf-8","replace").split("(")[0][:32]
    for a in range(0,len(linked),10): print("PLAY named",[(k,linked[k],len(points[k]),points[k][:1]) for k in list(linked)[a:a+10]])
print("PAIR_JOB",ok)
assert all(ok)

for fn in ['scripts/npc','scripts/maps','scripts/animation','scripts/resources','scripts/original_client','tools/lineagem_original']:
    for path in (work/'base-ref'/fn).rglob('*'):
        if path.suffix not in ['.gd','.py']:continue
        for line in path.read_text().splitlines():
            if re.search(r'(?:anchor|foot|offset|sprite|position|pivot|registration).*(?:24, *-?12|half_tile_position)|(?:24, *-?12).*(?:anchor|foot|offset|position|sprite|pivot|registration)',line,re.I):print("PLAY SOURCE_OFFSET",path.name,line.strip()[:140])
