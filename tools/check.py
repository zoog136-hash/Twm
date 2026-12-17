import subprocess, os, sys, json, hashlib, traceback, shutil
from pathlib import Path
from replay_523 import stage, engine, stages, work, temp, pack, pinned, launch, cli
pinned['base']='a5006d1e50730011a0143b1f669c74cfad3d78dc'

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
        if line.startswith((marker,'AUTO_ROUTE_BENCH ','PLAY_','BODY_','SCENE_','ERROR:','SCRIPT ERROR')) or '_FAIL' in line:
            print('PLAY',tag,name,line[:950],flush=True)
    print('PLAY result',tag,name,good,ok,flush=True)
    return good and ok


pinned["trial"]="c55ecccb362cd559cacb3b1524207765c2f286ca"
def fieldkills(key):
    project=stages[key]
    raw=(work/(key+'-ref')/'tests/benchmark_first_kill_drops.gd').read_text()
    raw=raw.replace('var idle_hitch: Dictionary = {}','var intervals:Array=[]\n\tvar stamp56:=Time.get_ticks_usec()\n\tvar idle_hitch: Dictionary = {}').replace('idle_hitch = window(','''	intervals.append(Time.get_ticks_usec()-stamp56)
		stamp56=Time.get_ticks_usec()
	intervals.sort()
	print("PLAY_FULL_IDLE ",intervals.size()," ",intervals[ceili(intervals.size()*.95)-1]," ",intervals[-1]," ",intervals.filter(func(a):return a>16000).size()," ",intervals.filter(func(a):return a>50000).size())
	idle_hitch = window(''')
    raw=raw.replace('target.take_damage(int(target.hp) + 1)','''world.rng.seed=761+npc_id
		world._hunt_diamond_rng.seed=123+npc_id
		var prev:Array=world.ground_loot.records.keys()
		var before56:int=world.experience
		target.take_damage(int(target.hp) + 1)''').replace('print("FIRST_KILL ", JSON.stringify(rows[-1]))','''var goods56:Array=[]
		for rid56: Variant in world.ground_loot.records:
			if prev.has(rid56):continue
			var rec56:Dictionary=world.ground_loot.records[rid56]
			goods56.append([rec56.item_name,rec56.quantity])
		print("PLAY_FIELD ",npc_id," ",cached_before," ",JSON.stringify([goods56,world.experience-before56,str(world.rng.state),str(world._hunt_diamond_rng.state)]).sha256_text().left(24)," ",call_ms," ",frame_ms)''').replace('print("FIRST_KILL_DONE ", rows.size())','if rows.is_empty():quit(1);return\n\tprint("FIRST_KILL_DONE ", rows.size())')
    (project/'tests/field_live.gd').write_text(raw)
    return test(key,'field_live','FIRST_KILL_DONE',['--land=4','--x=33267','--y=32414','--phone=1','--mode=direct','--idle=300','--kinds=4'])
def bench(tag):
    project=stages[tag]
    field=project/"scripts/maps/field_population.gd"
    data=field.read_text()
    assert data.count('if FRAME_HITCH.now() - started >= DROP_PREWARM_LOADING_USEC:')==1
    field.write_text(data.replace('if FRAME_HITCH.now() - started >= DROP_PREWARM_LOADING_USEC:','if FRAME_HITCH.now() - started >= 0:'))
    script=Path('tests/field_hotspot_landing_main_test.gd').read_text()
    script=script.replace('\tvar holds: Array=[]',"\tconst D=preload(\"res://scripts/loot/patch523_monster_drops.gd\")\n\tconst H=preload(\"res://scripts/boot/frame_hitch_log.gd\")\n\tvar p50:Node=world.field_population\n\tprint(\"PLAY_LIVE_QUEUE \",p50._idle_drop_queue.size(),\" \",p50._preadmit_records.size())\n\tD._current_documents.clear()\n\tD._roll_memo.clear()\n\tD._definition_lru.clear()\n\tD._definition_ids.clear()\n\tp50._idle_drop_queue.clear()\n\tp50._idle_ground_queue.clear()\n\tp50._idle_ground_seen.clear()\n\tvar cat50=world.patch523_npc_spells.catalog\n\tvar visited50: Dictionary={}\n\tfor spot50: Vector2 in [world.player.global_position,field.coordinates.to_world(Vector2(33267,32414)),field.coordinates.to_world(Vector2(33440,32789))]:\n\t\tp50._preadmit_active_kinds(spot50)\n\t\tfor nm50: String in p50._preadmit_records:\n\t\t\tif visited50.has(nm50):continue\n\t\t\tvisited50[nm50]=true\n\t\t\tp50._queue_idle_drop(p50._preadmit_records[nm50],{},cat50)\n\tcheck(p50._idle_drop_queue.size()>0,\"actual queued items\")\n\tprint(\"PLAY_RECORDED \",visited50.size())\n\tif OS.get_cmdline_user_args().has(\"--released\"):\n\t\tworld._release_idle_original_models()\n\tvar spans:Array=[]\n\tvar gaps:Array=[]\n\tvar descr:Array=[]\n\tvar kinds50:int=p50._idle_drop_queue.size()\n\tH.enabled=true\n\tvar trace50:Dictionary={}\n\tvar state50:Array=[world.rng.state,world._hunt_diamond_rng.state]\n\tprint(\"PLAY_ENTER \",p50.last_drop_prewarm,\" \",kinds50)\n\twhile not p50._idle_drop_queue.is_empty() and spans.size()<12000:\n\t\tvar instant:=Time.get_ticks_usec()\n\t\tH._details.clear()\n\t\tp50._idle_prewarm_step()\n\t\tspans.append(Time.get_ticks_usec()-instant)\n\t\tfor key50:String in H._details:\n\t\t\tif key50.begins_with(\"drop.idle_\"):trace50[key50]=maxi(int(trace50.get(key50,0)),int(H._details[key50][2]))\n\t\tif H._details.has(\"drop.idle_describe\"):descr.append(H._details[\"drop.idle_describe\"][2])\n\t\tawait process_frame\n\t\tgaps.append(Time.get_ticks_usec()-instant)\n\tprint(\"PLAY_TIMES \",JSON.stringify(trace50))\n\tcheck(p50._idle_drop_queue.is_empty() and kinds50>0,\"drain pending admitted kinds\")\n\tcheck(state50==[world.rng.state,world._hunt_diamond_rng.state],\"idle does not roll\")\n\tfor pair:Array in [[\"idle_step\",spans],[\"idle_frame\",gaps],[\"describe\",descr]]:\n\t\tvar list50:Array=pair[1]\n\t\tlist50.sort()\n\t\tif list50.is_empty(): continue\n\t\tprint(\"PLAY_SPANS \",pair[0],\" \",JSON.stringify({\"n\":list50.size(),\"p95\":list50[ceili(list50.size()*.95)-1],\"max\":list50[-1],\"sum\":list50.reduce(func(x,y):return x+y,0),\"gt16\":list50.filter(func(x):return x>16000).size(),\"gt50\":list50.filter(func(x):return x>50000).size()}))\n"+'\tvar holds: Array=[]')
    script=script[:script.index('\tfor actor: Node in actors:')]+"\tworld.rng.seed=761\n\tworld._hunt_diamond_rng.seed=123\n\tvar deaths:=0\n\tvar kill_start:=Time.get_ticks_usec()\n\tvar old_xp:int=world.experience\n\tvar old_gold:int=world.gold\n\tvar npcs:Array=[]\n\tfor actor: Node in actors:\n\t\tnpcs.append(int(actor.loot_source_identity.get(\"source_npc_id\",-1)))\n\t\tcheck(field.walkable(actor.global_position) and not field.is_safe(actor.global_position) and not actor.shows_boss_marker(),\"legal ordinary actor\")\n\t\tactor.take_damage(99999999)\n\t\tdeaths+=1\n\t\tif deaths==1 or deaths==actors.size():\n\t\t\tvar kill_us:=Time.get_ticks_usec()-kill_start\n\t\t\tvar goods:Array=[]\n\t\t\tfor rec:Dictionary in world.ground_loot.records.values():\n\t\t\t\tgoods.append([rec.item_name,rec.quantity,rec.get(\"item_record\",{}).get(\"source_m_drop_proof\",{})])\n\t\t\tvar fp:=JSON.stringify([goods,npcs,world.experience-old_xp,world.gold-old_gold,str(world.rng.state),str(world._hunt_diamond_rng.state)]).sha256_text()\n\t\t\tawait process_frame\n\t\t\tprint(\"PLAY_ROLL \",deaths,\" \",kill_us,\" \",Time.get_ticks_usec()-kill_start,\" \",npcs,\" \",goods.size(),\" \",fp.left(24))\n\t\t\tkill_start=Time.get_ticks_usec()\n"+script[script.index('\tif not check(live(slots).is_empty(),"group killed")'):]
    script=script.replace('\tmove_to(location.position)','\tworld.rng.seed=1783\n\tseed(1783)\n\tmove_to(location.position)')
    (project/'tests/drops_live.gd').write_text(script)
ok=[]
for key in ["trial","base"]:
    stage(key)
    for path in ['scripts/maps/idle_drop_read.gd','tests/drop_idle_prewarm_main_test.gd']:
        if (stages[key]/path).exists():assert (stages[key]/path).read_bytes()==(work/(key+'-ref')/path).read_bytes()
    ok.append(fieldkills(key))
    ok.append(test(key,"drop_idle_prewarm_main_test","DROP_IDLE_PREWARM_RESULT",[]))
    bench(key)
    ok.append(test(key,"drops_live","HUNT_LIVE_RESULT",["--live-hunt"]))
for key in ["base","trial"]:
    ok.append(test(key,"drops_live","HUNT_LIVE_RESULT",["--live-hunt","--released"],"released"))
print("PAIR_JOB",ok)
assert all(ok)
