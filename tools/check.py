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
ok=[]
for key in ['base','trial']:
    stage(key)
    raw=(work/(key+'-ref')/'tests/benchmark_first_kill_drops.gd').read_text()
    raw=raw[:raw.index('\tvar killed: Dictionary')] + "\tvar targets59:Dictionary={}\n\tfor slot:Dictionary in population.slots:\n\t\tvar monster:Variant=slot.get(\"monster\")\n\t\tif not is_instance_valid(monster) or monster.dead or not monster.visible:continue\n\t\tvar npc:int=int(monster.loot_source_identity.get(\"source_npc_id\",-1))\n\t\tif npc in [707,356,357]:\n\t\t\tif not targets59.has(npc):targets59[npc]=[]\n\t\t\ttargets59[npc].append(monster)\n\tprint(\"PLAY_ACTORS \",targets59.keys())\n\tif not targets59.has(707):quit(1);return\n\tworld.set_process(false)\n\tworld.player.set_physics_process(false)\n\tworld.player.set_auto_enabled(false)\n\tpopulation.set_process(false)\n\tfor actor:Node in world.monsters_root.get_children():actor.set_physics_process(false)\n\tHITCH.enabled=true\n\tfor npc:int in [356,357,707]:\n\t\tif not targets59.has(npc):continue\n\t\tvar target:Node=targets59[npc][0]\n\t\tvar actual:Dictionary=target.loot_source_identity\n\t\tvar ready:=DROPS.membership_cached(npc)\n\t\tpopulation._idle_drop_queue.clear()\n\t\tDROPS._current_documents.clear()\n\t\tDROPS._roll_memo.clear()\n\t\tDROPS._definition_lru.clear()\n\t\tDROPS._definition_ids.clear()\n\t\tvar resident60:Array=[]\n\t\tfor kind:String in [\"ItemBonus:ItemClassID\",\"DescData_Korean:ID\",\"NpcItemDropView:NpcClassID\",\"ItemCategory:ID\",\"ItemClass:ID\",\"Bonus:ID\"]:\n\t\t\tif DEF._relations.has(kind):resident60.append(kind)\n\t\tprint(\"PLAY_PRIOR \",npc,\" \",resident60)\n\t\tpopulation.IDLE_DROPS.append_kind(population._idle_drop_queue,actual)\n\t\tpopulation._idle_drop_unit(1)\n\t\tvar job:Dictionary=population._idle_drop_queue[0]\n\t\tif job.items.is_empty():continue\n\t\tworld.rng.seed=761+npc\n\t\tseed(1783)\n\t\tworld._hunt_diamond_rng.seed=123+npc\n\t\tvar rng_before:Array=[world.rng.state,world._hunt_diamond_rng.state]\n\t\tvar stats59:Array=[world.gold,world.level,world.experience]\n\t\tvar prev:Array=world.ground_loot.records.keys()\n\t\tHITCH._details.clear()\n\t\tvar t:=Time.get_ticks_usec()\n\t\tpopulation._idle_prewarm_step()\n\t\tvar pause:=Time.get_ticks_usec()-t\n\t\tvar joined:int=job.index\n\t\tawait process_frame\n\t\tif [world.rng.state,world._hunt_diamond_rng.state]!=rng_before:print(\"PLAY_RNG_MOVE \",npc);quit(1);return\n\t\tHITCH._details.clear()\n\t\tvar t2:=Time.get_ticks_usec()\n\t\ttarget.take_damage(int(target.hp)+1)\n\t\tvar t3:=Time.get_ticks_usec()\n\t\tvar stages:Dictionary={}\n\t\tfor k:String in HITCH._details:\n\t\t\tif int(HITCH._details[k][0])>1000:stages[k]=int(HITCH._details[k][0])\n\t\tpopulation._idle_drop_unit(1)\n\t\tvar goods:Array=[]\n\t\tfor rid:Variant in world.ground_loot.records:\n\t\t\tif prev.has(rid):continue\n\t\t\tvar rec:Dictionary=world.ground_loot.records[rid]\n\t\t\tgoods.append([rec.item_name,rec.quantity])\n\t\tvar fp:=JSON.stringify([goods,str(world.rng.state),str(world._hunt_diamond_rng.state)]).sha256_text().left(24)\n\t\tprint(\"PLAY_RACE \",npc,\" \",ready,\" \",job.items.size(),\" \",joined,\" \",pause,\" \",t3-t2,\" \",world.gold-stats59[0],\" \",world.level-stats59[1],\" \",world.experience-stats59[2],\" \",goods.size(),\" \",fp,\" \",population._idle_drop_queue.size())\n\t\tprint(\"PLAY_DETAIL \",npc,\" \",JSON.stringify(stages))\n\t\tif not population._idle_drop_queue.is_empty() or not target.dead:quit(1);return\n\tprint(\"FIRST_KILL_DONE \",targets59.size())\n\tworld.queue_free()\n\tawait process_frame\n\tquit(0)\n"
    raw=raw.replace('var entered: Variant','world.rng.seed=1783\n\tseed(1783)\n\tvar entered: Variant')
    (stages[key]/'tests/race.gd').write_text(raw)
    ok.append(test(key,'race','FIRST_KILL_DONE',['--land=4','--x=33267','--y=32414','--phone=1','--mode=direct','--idle=300']))
print('PAIR_JOB',ok)
assert all(ok)
