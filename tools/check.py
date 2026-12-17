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
    todo=[path]
    while todo:
        f=todo.pop()
        for rel in findall(r'res://(tests/[A-Za-z_0-9/]+\.gd)',f.read_text()):
            other=root/rel
            src=work/(tag+'-ref')/rel
            if not other.exists() and src.is_file():
                other.parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(src,other)
                todo.append(other)
    ok,lines=launch(name,root,cli(case)+args,work/('session-'+tag+'-'+name))
    good=False
    if not ok:print("PLAY exit",case,[s[:210] for s in lines if "ERROR" in s][:5],flush=True)
    for line in lines:
        if line.startswith(marker) and 'skip_reason' not in line:
            good=True
            if marker.startswith("AUTO_HUNT_PROFILE"):
                import json as js
                report=js.loads(line.split(" ",1)[1]).get("report",{})
                print("PLAY hunt",tag,str(report)[:720],list(report.keys()),flush=True)
        if line.startswith(('          at:',marker,'AUTO_ROUTE_BENCH ','PLAY_','BODY_','SCENE_','ERROR:','SCRIPT ERROR')) or '_FAIL' in line:
            print('PLAY',tag,name,line[:950],flush=True)
    print('PLAY result',tag,name,good,ok,flush=True)
    return good and ok


pinned['trial']=pinned['base']
ok=[]
for key in ['base','trial']:
    stage(key)
    f=stages[key]/"scripts/maps/field_population.gd"
    if key=='trial':
        content=f.read_text().replace("func _idle_prewarm_step() -> void:","## An admitted target can be at the end of the map's queue. Move only its\n## existing job, once per target change. Never preempt staged data or a graph\n## walk. Remaining jobs keep their order, identity and original frame budget.\nvar _last_drop_focus: int = -1\n\nfunc _focus_pending_drop() -> void:\n\tif _idle_drop_queue.size() < 2 or not is_instance_valid(world): return\n\tvar target: TwilightMonster = world.get(\"selected_monster\") as TwilightMonster\n\tif not is_instance_valid(target) or target.dead:\n\t\ttarget = world.get(\"auto_target\") as TwilightMonster\n\tif not is_instance_valid(target) or target.dead:\n\t\t_last_drop_focus = -1\n\t\treturn\n\tvar id: int = int(target.loot_source_identity.get(\"source_npc_id\",-1))\n\tif id < 0 or id == _last_drop_focus: return\n\t_last_drop_focus = id\n\tvar head: Dictionary = _idle_drop_queue[0]\n\tif int(head.identity.source_npc_id) == id or PATCH523_DROPS.membership_cached(id): return\n\tvar at := 1 if head.items != null else 0\n\tfor i: int in range(1, _idle_drop_queue.size()):\n\t\tvar candidate: Dictionary = _idle_drop_queue[i]\n\t\tif int(candidate.identity.source_npc_id) != id: continue\n\t\tif i > at:\n\t\t\t_idle_drop_queue.remove_at(i)\n\t\t\t_idle_drop_queue.insert(at,candidate)\n\t\treturn\n\nfunc _idle_prewarm_step() -> void:").replace("var units: int = 0\n\twhile idle_prewarm_pending()", "var units: int = 0\n\t_focus_pending_drop()\n\twhile idle_prewarm_pending()").replace("_idle_drop_queue.clear()", "_idle_drop_queue.clear()\n\t_last_drop_focus = -1")
        assert content.count('_focus_pending_drop()')==2
        f.write_text(content)
    raw=(work/(key+'-ref')/'tests/benchmark_first_kill_drops.gd').read_text()
    raw=raw[:raw.index('\tvar killed: Dictionary')] + "\tvar targets59:Dictionary={}\n\tfor slot:Dictionary in population.slots:\n\t\tvar monster:Variant=slot.get(\"monster\")\n\t\tif not is_instance_valid(monster) or monster.dead or not monster.visible:continue\n\t\tvar npc:int=int(monster.loot_source_identity.get(\"source_npc_id\",-1))\n\t\tif npc in [707,356,357]:\n\t\t\tif not targets59.has(npc):targets59[npc]=[]\n\t\t\ttargets59[npc].append(monster)\n\tprint(\"PLAY_ACTORS \",targets59.keys())\n\tif not targets59.has(707):quit(1);return\n\tworld.set_process(false)\n\tworld.player.set_physics_process(false)\n\tworld.player.set_auto_enabled(false)\n\tpopulation.set_process(false)\n\tfor actor:Node in world.monsters_root.get_children():actor.set_physics_process(false)\n\tHITCH.enabled=true\n\tvar target75:Node2D=targets59[707][0]\n\tprint(\"PLAY_INITIAL \",population._idle_drop_queue.map(func(q):return [q.identity.source_npc_id,q.index]),\" \",DROPS.membership_cached(707))\n\tvar pos75:Vector2=target75.get_global_transform_with_canvas()*Vector2(0,-18)\n\tprint(\"PLAY_ONSCREEN \",pos75,\" \",world.hud.blocks_world_input(pos75))\n\tif not world.hud.blocks_world_input(pos75) and root.get_visible_rect().has_point(pos75):\n\t\tfor down75:bool in [true,false]:\n\t\t\tvar e75:=InputEventScreenTouch.new()\n\t\t\te75.index=2\n\t\t\te75.position=pos75\n\t\t\te75.pressed=down75\n\t\t\troot.push_input(e75,true)\n\t\t\tawait process_frame\n\tprint(\"PLAY_TOUCH \",world.selected_monster==target75)\n\tif world.selected_monster!=target75:world._select_monster(target75)\n\tprint(\"PLAY_ACTUAL \",world.selected_monster==target75)\n\tvar gaps75:Array=[]\n\tvar times75:Array=[]\n\tvar details75:Dictionary={}\n\tworld.rng.seed=1468\n\tworld._hunt_diamond_rng.seed=830\n\tvar start75:Array=[world.rng.state,world._hunt_diamond_rng.state]\n\tvar prev75:Array=world.ground_loot.records.keys()\n\tvar g75:int=world.gold\n\tvar warmed75:bool=false\n\tfor f75:int in 181:\n\t\tHITCH._details.clear()\n\t\tvar t75:=Time.get_ticks_usec()\n\t\tif f75==36:\n\t\t\tprint(\"PLAY_BEFORE \",DROPS.membership_cached(707),\" \",population._idle_drop_queue.map(func(q):return [q.identity.source_npc_id,q.index]),\" \",[world.rng.state,world._hunt_diamond_rng.state]==start75)\n\t\t\tif [world.rng.state,world._hunt_diamond_rng.state]!=start75:quit(1);return\n\t\t\ttarget75.take_damage(int(target75.hp)+1)\n\t\t\tvar elapsed75:=Time.get_ticks_usec()-t75\n\t\t\tvar goods75:Array=[]\n\t\t\tfor rid75:Variant in world.ground_loot.records:\n\t\t\t\tif prev75.has(rid75):continue\n\t\t\t\tvar rec75:Dictionary=world.ground_loot.records[rid75]\n\t\t\t\tgoods75.append([rec75.item_name,rec75.quantity])\n\t\t\tprint(\"PLAY_KILL \",elapsed75,\" \",world.gold-g75,\" \",world.level,\" \",world.experience,\" \",goods75.size(),\" \",JSON.stringify([goods75,str(world.rng.state),str(world._hunt_diamond_rng.state)]).sha256_text().left(24))\n\t\telif population.idle_prewarm_pending():population._idle_prewarm_step()\n\t\ttimes75.append(Time.get_ticks_usec()-t75)\n\t\tfor k75:String in HITCH._details:\n\t\t\tif k75.begins_with(\"drop.idle\") or k75 in [\"kill.drop\",\"kill.level\",\"kill.rewards\",\"drop.view\",\"drop.candidates\"]:details75[k75]=maxi(int(details75.get(k75,0)),int(HITCH._details[k75][0]))\n\t\tawait process_frame\n\t\tgaps75.append(Time.get_ticks_usec()-t75)\n\tprint(\"PLAY_TIMES \",details75)\n\tfor a75:Array in [gaps75,times75]:\n\t\tprint(\"PLAY_VICINITY \",a75.slice(34,40))\n\t\ta75.sort()\n\t\tprint(\"PLAY_STATS \",a75.size(),\" \",a75[ceili(a75.size()*.95)-1],\" \",a75[-1],\" \",a75.filter(func(x):return x>16000).size(),\" \",a75.filter(func(x):return x>50000).size(),\" \",a75.reduce(func(x,y):return x+y,0))\n\tprint(\"FIRST_KILL_DONE \",targets59.size())\n\tworld.queue_free()\n\tawait process_frame\n\tquit(0)\n"
    raw=raw.replace('var entered: Variant','world.rng.seed=1783\n\tseed(1783)\n\tvar entered: Variant')
    (stages[key]/'tests/race.gd').write_text(raw)
    ok.append(test(key,'race','FIRST_KILL_DONE',['--land=4','--x=33267','--y=32414','--phone=1','--mode=direct','--idle=300','--twilight-cooked-actors='+str(pack/'cooked')]))
assert all(ok)