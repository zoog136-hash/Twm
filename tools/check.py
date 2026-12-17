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
for mode,body,marker in [('stay',"\tvar towns:=0\n\tfor holder in world.find_children(\"*\",\"Node2D\",true,false):\n\t\tif not holder.has_meta(\"source523_npc_id\") or not holder.has_meta(\"preview\"):continue\n\t\tvar p:Variant=holder.get_meta(\"preview\")\n\t\tvar dir:int=holder.get_meta(\"direction\")\n\t\tvar id:String=holder.get_meta(\"source523_npc_id\")\n\t\tvar owner:Variant=holder.get_parent()\n\t\tvar rec:=preload(\"res://scripts/npc/source523_town_npcs.gd\").record(world,id)\n\t\tvar action:int=owner._action_memo.get(holder.get_meta(\"source523_sprite_id\"),-1)\n\t\tvar diff:Vector2=holder.global_position-owner.record_position(rec)\n\t\tvar seq:Array=[]\n\t\tp._clock=0.0\n\t\tfor row:Dictionary in p._playback_tracks.idle.directions[dir]:\n\t\t\tif not p.advance_reference_source(0.0,\"idle\",dir):break\n\t\t\tvar r:Rect2=p.displayed_body_bounds()\n\t\t\tseq.append(Vector2i((Vector2(r.get_center().x,r.end.y)-holder.global_position).round()))\n\t\t\tp._clock+=preload(\"res://scripts/animation/source_presentation_policy.gd\").duration(row)\n\t\tprint(\"PLAY_N \",holder.get_meta(\"source523_sprite_id\"),\" cooked=\",p._cooked!=null,\" action=\",action,\" dir=\",dir,\" delta=\",diff,\" foot=\",seq.slice(0,14))\n\t\ttowns+=1\n\tprint(\"TOWN_DONE \",towns)\n\tworld.queue_free()\n\tawait process_frame\n\tquit(0 if towns>0 else 1)\n",'TOWN_DONE'),('direct',"\tvar killed:Dictionary={}\n\tfor slot:Dictionary in population.slots:\n\t\tvar m:Variant=slot.get(\"monster\")\n\t\tif not is_instance_valid(m) or m.dead or not m.visible:continue\n\t\tvar id:=int(m.loot_source_identity.get(\"source_npc_id\",-1))\n\t\tvar view:Variant=m.source_m_view\n\t\tif killed.has(id) or not is_instance_valid(view) or not is_instance_valid(view.get(\"_preview\")):continue\n\t\tkilled[id]=true\n\t\tvar p:Variant=view._preview\n\t\tvar here:Vector2=m.global_position\n\t\tvar steps:Array[Vector2]=[]\n\t\tvar walk=preload(\"res://scripts/maps/source_walk_speed.gd\")\n\t\tvar coord:Variant=walk.coordinates_of(world.field_map)\n\t\tif coord!=null:\n\t\t\tfor step:Vector2 in walk.cell_steps(coord):steps.append(step/p.scale)\n\t\tprint(\"PLAY_M \",id,\" cooked=\",p._cooked!=null,\" cancel=\",p.cancel_walk_root_motion,\" delta=\",view.global_position-here,\" roles=\",p._playback_tracks.keys(),\" scale=\",p.scale,\" steps=\",steps)\n\t\tfor role:String in [\"idle\",\"walk\",\"attack\"]:\n\t\t\tif not p._playback_tracks.has(role) or (role==\"attack\" and view._absent_roles.has(\"attack\")):continue\n\t\t\tvar t:Dictionary=p._playback_tracks[role]\n\t\t\tfor dir:int in [1,3,5,7]:\n\t\t\t\tvar f:Array=t.directions[dir]\n\t\t\t\tif f.is_empty():continue\n\t\t\t\tvar pos:Array=[]\n\t\t\t\tvar old:bool=p.cancel_walk_root_motion\n\t\t\t\tvar oldsteps:Array[Vector2]=p.root_motion_cell_steps\n\t\t\t\tfor alt in (2 if role==\"walk\" else 1):\n\t\t\t\t\tp.cancel_walk_root_motion=old if alt==0 else true\n\t\t\t\t\tp.root_motion_cell_steps=oldsteps if alt==0 else steps\n\t\t\t\t\tp._clock=0.0\n\t\t\t\t\tvar tm:=0.0\n\t\t\t\t\tvar vals:Array=[]\n\t\t\t\t\tfor frame:Dictionary in f:\n\t\t\t\t\t\tp._clock=tm\n\t\t\t\t\t\tif not p.advance_reference_source(0.0,role,dir):break\n\t\t\t\t\t\tvar rect:Rect2=p.displayed_body_bounds()\n\t\t\t\t\t\tvar rel:=Vector2(rect.get_center().x,rect.end.y)-here\n\t\t\t\t\t\tvals.append(Vector2i(rel.round()))\n\t\t\t\t\t\ttm+=preload(\"res://scripts/animation/source_presentation_policy.gd\").duration(frame)\n\t\t\t\t\tif vals.size()>0:pos.append([vals.front(),vals.back(),vals.back()-vals.front()])\n\t\t\t\tp.cancel_walk_root_motion=old\n\t\t\t\tp.root_motion_cell_steps=oldsteps\n\t\t\t\tp.position=Vector2.ZERO\n\t\t\t\tprint(\"PLAY_DRIFT \",id,\" \",role,\" \",dir,\" \",f.size(),\" \",pos)\n\t\tif here!=m.global_position:quit(2);return\n\t\tif killed.size()>=5:break\n\tprint(\"GROUND_DONE \",killed.keys())\n\tworld.queue_free()\n\tawait process_frame\n\tquit(0 if killed.size()>0 else 1)\n",'GROUND_DONE')]:
    (stages['base']/'tests/feet.gd').write_text(prefix+body)
    for typ in ['cooked','native']:
        args=['--land=4','--x=33267','--y=32414','--phone=1','--mode='+mode,'--idle=350']
        if typ=='cooked':args+=['--twilight-cooked-actors='+str(pack/'cooked')]
        ok.append(test('base','feet',marker,args,mode+typ))
print("PAIR_JOB",ok)
assert all(ok)