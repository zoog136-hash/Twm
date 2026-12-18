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
        if line.startswith('PLAY_ROLL '):seen.setdefault((mode,line.split()[1]),set()).add(line.split()[-1])
        if line.startswith('PLAY_RACE '):seen.setdefault((mode,line.split()[1]),set()).add(tuple(line.split()[7:12]))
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



pinned['trial']='86bc8d1df2646c167c9247dbe293b614b237d114'
stage('trial')
root=stages['trial']

def patch(p,old,new):
    path=root/p
    data=path.read_text()
    assert data.count(old)==1,(p,old)
    path.write_text(data.replace(old,new))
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
    script=script.replace('world._release_idle_original_models()', '''var mark:=Time.get_ticks_usec()
		world._release_idle_original_models()
		print("PLAY_RELEASE ",Time.get_ticks_usec()-mark)''')
    script=script.replace('var state50:Array=', '''var reads0:=preload("res://scripts/resources/current523_definition_rows.gd").relation_disk_reads
	var state50:Array=''').replace('print("PLAY_TIMES ','''print("PLAY_READS ",preload("res://scripts/resources/current523_definition_rows.gd").relation_disk_reads-reads0)
	print("PLAY_TIMES ''')
    (project/'tests/drops_live.gd').write_text(script)

order=[["after","steady"],["before","steady"],["before","race"],["after","race"]]
source=work/'trial-ref'
original=(root/'scripts/world.gd').read_text()
updated=original
original=Path('scripts/world.gd').read_text()
assert original.replace('preload("res://scripts/resources/current523_definition_rows.gd").release_caches()','preload("res://scripts/resources/current523_field_release.gd").release()')==updated
for a in ('scripts/world.gd','scripts/resources/current523_field_release.gd','tests/drop_idle_prewarm_main_test.gd','tests/current523_npc_relation_index_test.gd'):
    assert (root/a).read_bytes()==(source/a).read_bytes()
bands=subprocess.check_output(['python3','tools/bake_producer_impact.py','--base',pinned['base'],'--head',pinned['trial']],text=True,cwd=source)
print("PLAY",bands.replace('\n',' | ')[:600])
assert 'BAKE_PRODUCER_IMPACT 1' in bands and 'scripts/world.gd -> world_initial_item_weights (item records)' in bands and 'BAKE_CODE_KEY_IMPACT none' in bands
sys.path.insert(0,str(source/'tools/boot'))
from build_startup_bakes import collect,REQUIRED
import prepare_private_startup as prep
opts=work/'options.json'
opts.write_text(json.dumps(prep.make_options(pack)))
probe=(source/'tools/boot/benchmark_full_startup.gd').read_text()
(root/'tests/fullcold.gd').write_text(probe)
models={}
for mode in ['before','after']:
    (root/'scripts/world.gd').write_text(original if mode=='before' else updated)
    os.environ.update(TWILIGHT_ENTRY_OPTIONS=str(opts),TWILIGHT_ENTRY_RESULT=str(work/(mode+'.json')),TWILIGHT_FULLSTARTUP_CONDITION='first',TWILIGHT_FULLSTARTUP_MOVEMENT_PROBE='1',TWILIGHT_FULLSTARTUP_BAG_PROBE='1')
    folder=work/('cold-'+mode)
    ok,lines=launch(mode,root,cli('fullcold'),folder)
    for line in lines:
        if line.startswith(('FULLSTARTUP','SCRIPT ERROR','ERROR:')):print('PLAY',mode,line[:320])
    assert ok and json.loads((work/(mode+'.json')).read_text())['ok']
    cache=next((folder/'data').rglob('current523_bake'))
    models[mode]={}
    for name,(meta,datum) in collect(cache,only=REQUIRED).items():
        with datum.open('rb') as stream:
            digest=hashlib.sha256(stream.read()).hexdigest()
        assert meta['sha256']==digest
        models[mode][name]=meta
        print('PLAY model',mode,name,meta['key'],digest,meta['bytes'])
assert len(models['before'])==9 and models['before']==models['after']
print('PLAY SEALED_COLD_KEYS_AND_CONTENT_EQUAL 9')
for k in ('TWILIGHT_ENTRY_OPTIONS','TWILIGHT_ENTRY_RESULT','TWILIGHT_FULLSTARTUP_CONDITION','TWILIGHT_FULLSTARTUP_MOVEMENT_PROBE','TWILIGHT_FULLSTARTUP_BAG_PROBE'):os.environ.pop(k)
assert test('trial','current523_npc_relation_index_test','NPC_RELATION_INDEX_RESULT',[],'bounded')
assert test('trial','drop_idle_prewarm_main_test','DROP_IDLE_PREWARM_RESULT',[],'candidates')
field=root/'scripts/maps/field_population.gd'
natural=field.read_text()
raw=(source/'tests/benchmark_first_kill_drops.gd').read_text()
raw=raw[:raw.index('\tvar killed: Dictionary')] + "\tvar targets59:Dictionary={}\n\tfor slot:Dictionary in population.slots:\n\t\tvar monster:Variant=slot.get(\"monster\")\n\t\tif not is_instance_valid(monster) or monster.dead or not monster.visible:continue\n\t\tvar npc:int=int(monster.loot_source_identity.get(\"source_npc_id\",-1))\n\t\tif npc in [707,356,357]:\n\t\t\tif not targets59.has(npc):targets59[npc]=[]\n\t\t\ttargets59[npc].append(monster)\n\tprint(\"PLAY_ACTORS \",targets59.keys())\n\tif not targets59.has(356) or not targets59.has(357):quit(1);return\n\tworld.set_process(false)\n\tworld.player.set_physics_process(false)\n\tworld.player.set_auto_enabled(false)\n\tpopulation.set_process(false)\n\tfor actor:Node in world.monsters_root.get_children():actor.set_physics_process(false)\n\tHITCH.enabled=true\n\tfor npc:int in [356,357]:\n\t\tif not targets59.has(npc):continue\n\t\tvar target:Node=targets59[npc][0]\n\t\tvar actual:Dictionary=target.loot_source_identity\n\t\tvar ready:=DROPS.membership_cached(npc)\n\t\tpopulation._idle_drop_queue.clear()\n\t\tDROPS._current_documents.clear()\n\t\tDROPS._roll_memo.clear()\n\t\tDROPS._definition_lru.clear()\n\t\tDROPS._definition_ids.clear()\n\t\tawait process_frame\n\t\tvar rel:=Time.get_ticks_usec()\n\t\tworld._release_idle_original_models()\n\t\tvar rel_us:=Time.get_ticks_usec()-rel\n\t\tvar rd:=DEF.relation_disk_reads\n\t\tawait process_frame\n\t\tvar before_ids:=Time.get_ticks_usec()\n\t\tpopulation.IDLE_DROPS.append_kind(population._idle_drop_queue,actual)\n\t\tpopulation._idle_drop_unit(1)\n\t\tvar ids_time:=Time.get_ticks_usec()-before_ids\n\t\tvar job:Dictionary=population._idle_drop_queue[0]\n\t\tif job.items.is_empty():continue\n\t\tworld.rng.seed=761+npc\n\t\tseed(1783)\n\t\tworld._hunt_diamond_rng.seed=123+npc\n\t\tvar rng_before:Array=[world.rng.state,world._hunt_diamond_rng.state]\n\t\tvar stats59:Array=[world.gold,world.level,world.experience]\n\t\tvar prev:Array=world.ground_loot.records.keys()\n\t\tHITCH._details.clear()\n\t\tawait process_frame\n\t\tvar t:=Time.get_ticks_usec()\n\t\tif npc==356: population._idle_drop_unit(1)\n\t\tvar pause:=Time.get_ticks_usec()-t\n\t\tvar joined:int=job.index\n\t\tif [world.rng.state,world._hunt_diamond_rng.state]!=rng_before:quit(1);return\n\t\tHITCH._details.clear()\n\t\tawait process_frame\n\t\tvar early_frame:=Time.get_ticks_usec()-t\n\t\tvar t2:=Time.get_ticks_usec()\n\t\ttarget.take_damage(int(target.hp)+1)\n\t\tvar t3:=Time.get_ticks_usec()\n\t\tvar stages:Dictionary={}\n\t\tfor k:String in HITCH._details:\n\t\t\tif int(HITCH._details[k][0])>1000:stages[k]=int(HITCH._details[k][0])\n\t\tawait process_frame\n\t\tvar late_frame:=Time.get_ticks_usec()-t2\n\t\tprint(\"PLAY_PART \",npc,\" \",rel_us,\" \",ids_time,\" \",early_frame,\" \",late_frame,\" reads=\",DEF.relation_disk_reads-rd)\n\t\tpopulation._idle_drop_unit(1)\n\t\tvar goods:Array=[]\n\t\tfor rid:Variant in world.ground_loot.records:\n\t\t\tif prev.has(rid):continue\n\t\t\tvar rec:Dictionary=world.ground_loot.records[rid]\n\t\t\tgoods.append([rec.item_name,rec.quantity])\n\t\tvar fp:=JSON.stringify([goods,str(world.rng.state),str(world._hunt_diamond_rng.state)]).sha256_text().left(24)\n\t\tprint(\"PLAY_RACE \",npc,\" \",ready,\" \",job.items.size(),\" \",joined,\" \",pause,\" \",t3-t2,\" \",world.gold-stats59[0],\" \",world.level-stats59[1],\" \",world.experience-stats59[2],\" \",goods.size(),\" \",fp,\" \",population._idle_drop_queue.size())\n\t\tprint(\"PLAY_DETAIL \",npc,\" \",JSON.stringify(stages))\n\t\tif not population._idle_drop_queue.is_empty() or not target.dead:quit(1);return\n\tprint(\"FIRST_KILL_DONE \",targets59.size())\n\tworld.queue_free()\n\tawait process_frame\n\tquit(0)\n"
raw=raw.replace('var entered: Variant','world.rng.seed=1783\n\tseed(1783)\n\tvar entered: Variant')
(root/'tests/race.gd').write_text(raw)
bench('trial')
capped=field.read_text()
seen={}
ok=[]
for ix,(branch,mode) in enumerate(order):
    (root/'scripts/world.gd').write_text(original if branch=='before' else updated)
    field.write_text(natural if mode=='race' else capped)
    label=branch+mode+str(ix)
    if mode=='race':
        ok.append(test('trial','race','FIRST_KILL_DONE',['--land=4','--x=33267','--y=32414','--phone=1','--mode=direct','--idle=300'],label))
    else:
        ok.append(test('trial','drops_live','HUNT_LIVE_RESULT',['--live-hunt']+(['--released'] if mode=='released' else []),label))
print('PAIR_JOB',ok)
assert all(ok) and not any(len(x)!=1 for x in seen.values()) and len(seen)==len(set(x[1] for x in order))*2