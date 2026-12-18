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



pinned['trial']='1c6c6a145a978a125175c719764498d87d1a77f8'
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

edits=[["scripts/boot/frame_hitch_log.gd","static func summary() -> Dictionary:","## Only the three slowest idle units over the existing detail threshold.\n## The parts are disjoint per-call microseconds, not additional frame time.\nstatic var _drop_peaks: Array = []\nstatic var _drop_parts := [0,0,0,0,0]\n\nstatic func idle_sample(job: Dictionary, item: int, phase: int, start: int, done: bool) -> void:\n\tvar us := now() - start\n\tif not enabled or us < DETAIL_SPAN_USEC or OS.get_thread_caller_id() != _main_thread: return\n\tvar at := _drop_peaks.size()\n\twhile at > 0 and int(_drop_peaks[at - 1].usec) < us: at -= 1\n\tif at >= 3: return\n\tvar row := {\"frame\":_frames+1, \"npc_id\":int(job.identity.get(\"source_npc_id\",-1)), \"item_id\":item,\n\t\t\"index\":int(job.get(\"index\",0)), \"items\":job.get(\"items\",[]).size(),\n\t\t\"phase\":phase, \"done\":int(done), \"usec\":us}\n\tif phase == 1:\n\t\trow[\"key_us\"] = _drop_parts[0]\n\t\trow[\"graph_us\"] = _drop_parts[1]\n\t\trow[\"evidence_us\"] = _drop_parts[2]\n\t\trow[\"document_us\"] = _drop_parts[3]\n\t\trow[\"admission_us\"] = _drop_parts[4]\n\telif phase == 2: row[\"membership_us\"] = us\n\telse: row[\"bind_us\"] = us\n\t_drop_peaks.insert(at,row)\n\tif _drop_peaks.size() > 3: _drop_peaks.pop_back()\n\nstatic func summary() -> Dictionary:"],["scripts/boot/frame_hitch_log.gd","\t\t\"worst\":_worst.duplicate(true),","\t\t\"drop_idle_slowest\":_drop_peaks.duplicate(true), \"worst\":_worst.duplicate(true),"],["scripts/boot/frame_hitch_log.gd","\t_worst.clear()\n","\t_worst.clear()\n\t_drop_peaks.clear()\n"],["scripts/boot/performance_report_session.gd","\tlog[\"worst\"] = worst","\tlog[\"worst\"] = worst\n\tvar units: Variant = raw_log.get(\"drop_idle_slowest\")\n\tif units is Array and not units.is_empty():\n\t\tvar peaks := []\n\t\tfor sample: Variant in units.slice(0,3):\n\t\t\tif not sample is Dictionary: continue\n\t\t\tvar row := _numbers(sample, [\"frame\",\"npc_id\",\"item_id\",\"index\",\"items\",\"phase\",\"done\",\"usec\",\n\t\t\t\t\"key_us\",\"graph_us\",\"evidence_us\",\"document_us\",\"admission_us\",\"membership_us\",\"bind_us\"])\n\t\t\tif row.get(\"phase\") in [1,2,3] and row.get(\"done\") in [0,1] and row.get(\"usec\",0) >= HITCH.DETAIL_SPAN_USEC:\n\t\t\t\tpeaks.append(row)\n\t\tif not peaks.is_empty(): log[\"drop_idle_slowest\"] = peaks"],["scripts/loot/patch523_monster_drops.gd","static func warm_item_step(item_id: int, budget_usec: int) -> bool:\n\tif not _warm_graph_ids.has(item_id):\n\t\tvar reader: Script = load(\"res://scripts/resources/current523_item_data.gd\") as Script\n\t\tvar ids: Array = reader.call(\"gacha_craft_ids\", item_id) if reader != null and reader.has_method(\"gacha_craft_ids\") else []\n\t\tif ids.is_empty():\n\t\t\twarm_item(item_id)\n\t\t\treturn true\n\t\t_warm_graph_ids[item_id] = ids\n\t\treturn false\n\tfor gacha_id: Variant in _warm_graph_ids[item_id]:\n\t\tif not GACHA_GRAPHS.build_step(int(gacha_id), budget_usec): return false\n\t\tif not graph_evidence_step(int(gacha_id), budget_usec): return false\n\t_warm_graph_ids.erase(item_id)\n\twarm_item(item_id)\n\treturn true\n\n","static func warm_item_step(item_id: int, budget_usec: int, parts: Variant = null) -> bool:\n\tif not _warm_graph_ids.has(item_id):\n\t\tvar start := Time.get_ticks_usec() if parts != null else 0\n\t\tvar reader: Script = load(\"res://scripts/resources/current523_item_data.gd\") as Script\n\t\tvar ids: Array = reader.call(\"gacha_craft_ids\", item_id) if reader != null and reader.has_method(\"gacha_craft_ids\") else []\n\t\tif parts != null: parts[0] = Time.get_ticks_usec() - start\n\t\tif ids.is_empty():\n\t\t\twarm_item(item_id,parts)\n\t\t\treturn true\n\t\t_warm_graph_ids[item_id] = ids\n\t\treturn false\n\tfor gacha_id: Variant in _warm_graph_ids[item_id]:\n\t\tvar graph_start := Time.get_ticks_usec() if parts != null else 0\n\t\tvar built: bool = GACHA_GRAPHS.build_step(int(gacha_id), budget_usec)\n\t\tif parts != null: parts[1] += Time.get_ticks_usec() - graph_start\n\t\tif not built: return false\n\t\tvar evidence_start := Time.get_ticks_usec() if parts != null else 0\n\t\tvar checked: bool = graph_evidence_step(int(gacha_id), budget_usec)\n\t\tif parts != null: parts[2] += Time.get_ticks_usec() - evidence_start\n\t\tif not checked: return false\n\t_warm_graph_ids.erase(item_id)\n\twarm_item(item_id,parts)\n\treturn true\n\n"],["scripts/loot/patch523_monster_drops.gd","static func warm_item(item_id: int) -> void:\n\tif data().is_empty(): return\n\tvar entry: Array = _current_item_entry(item_id)","static func warm_item(item_id: int, parts: Variant = null) -> void:\n\tvar start := Time.get_ticks_usec() if parts != null else 0\n\tif data().is_empty():\n\t\tif parts != null: parts[3] = Time.get_ticks_usec() - start\n\t\treturn\n\tvar entry: Array = _current_item_entry(item_id)\n\tif parts != null: parts[3] = Time.get_ticks_usec() - start"],["scripts/loot/patch523_monster_drops.gd","\t\tentry[2][\"admission\"] = _current_host_condition_admission(entry[0])\n\n## True while","\t\tif parts != null: start = Time.get_ticks_usec()\n\t\tentry[2][\"admission\"] = _current_host_condition_admission(entry[0])\n\t\tif parts != null: parts[4] = Time.get_ticks_usec() - start\n\n## True while"],["scripts/maps/idle_drop_read.gd","\t\tvar done := Drops.warm_item_step(item_id, budget_usec)","\t\tvar parts: Variant = Hitch._drop_parts if Hitch.enabled else null\n\t\tif parts != null: parts.fill(0)\n\t\tvar done := Drops.warm_item_step(item_id, budget_usec, parts)\n\t\tif parts != null:\n\t\t\tHitch.idle_sample(job,item_id,1,started,done)"],["scripts/maps/idle_drop_read.gd","\tHitch.detail(\"drop.idle_membership\", started)","\tif Hitch.enabled: Hitch.idle_sample(job,0,2,started,not document.is_empty())\n\tHitch.detail(\"drop.idle_membership\", started)"],["scripts/maps/idle_drop_read.gd","\tHitch.detail(\"drop.idle_bind\", started)","\tif Hitch.enabled: Hitch.idle_sample(job,0,3,started,true)\n\tHitch.detail(\"drop.idle_bind\", started)"]]
for path,old,new in edits:patch(path,old,new)
for name in set(x[0] for x in edits):
    print('PLAY file',name,hashlib.sha256((root/name).read_bytes()).hexdigest())
(root/'tests/idle_limit.gd').write_text("extends SceneTree\nconst H=preload(\"res://scripts/boot/frame_hitch_log.gd\")\nconst R=preload(\"res://scripts/boot/performance_report_session.gd\")\nfunc _initialize()->void:\n\tcall_deferred(\"run\")\nfunc run()->void:\n\tvar job:Dictionary={\"identity\":{\"source_npc_id\":356,\"label\":\"private-probe\"},\"index\":1,\"items\":[1,9]}\n\tvar frame:=H.now()\n\tH.enabled=false\n\tH.idle_sample(job,9,1,frame-500000,false)\n\tassert(H._drop_peaks.is_empty())\n\tH.enabled=true\n\tH._drop_parts=[2100,1800,2600,14100,385]\n\tfor dur:int in [1000,26000,48000,32000,29000]:\n\t\tH.idle_sample(job,9,1,H.now()-dur,false)\n\tassert(H._drop_peaks.size()==3)\n\tvar ordered:Array=H._drop_peaks.duplicate(true)\n\tassert(ordered[0].usec>ordered[1].usec and ordered[1].usec>ordered[2].usec)\n\tH.idle_sample(job,0,2,H.now()-72000,true)\n\tH.idle_sample(job,0,3,H.now()-80000,true)\n\tvar raw:=H.summary()\n\traw.drop_idle_slowest[0][\"untrusted\"]=\"private-probe\"\n\traw.drop_idle_slowest[1][\"npc_id\"]=\"private-probe\"\n\traw.drop_idle_slowest.append(raw.drop_idle_slowest[1])\n\tvar result:=R.clean_snapshot({\"hitch_log\":raw})\n\tvar printed:=JSON.stringify(result)\n\tassert(not printed.contains(\"private-probe\") and not printed.contains(\"untrusted\"))\n\tvar rows:Array=result.hitch_log.drop_idle_slowest\n\tassert(rows.size()==3 and rows[1].npc_id==0 and rows[0].has(\"bind_us\") and rows[1].has(\"membership_us\") and rows[2].has(\"key_us\"))\n\tassert(rows[2].done==0 and rows[2].item_id==9 and rows[2].npc_id==356)\n\tprint(\"PLAY_LIMIT \",JSON.stringify(rows))\n\tvar costs:Array=[]\n\tfor cycle in 7:\n\t\tvar start:=H.now()\n\t\tfor i in 30000:\n\t\t\tvar mark:=H.now()\n\t\t\tH._drop_parts.fill(0)\n\t\t\tvar k:=H.now()\n\t\t\tH._drop_parts[0]=H.now()-k\n\t\t\tk=H.now()\n\t\t\tH._drop_parts[3]=H.now()-k\n\t\t\tk=H.now()\n\t\t\tH._drop_parts[4]=H.now()-k\n\t\t\tH.idle_sample(job,9,1,mark,true)\n\t\tcosts.append(float(H.now()-start)/30000.0)\n\tcosts.sort()\n\tprint(\"PLAY_MICRO_US \",costs)\n\tprint(\"DROP_LIMIT_OK\")\n\tquit(0)\n")
assert test("trial","idle_limit","DROP_LIMIT_OK",[])
bench('trial')
benchfile=root/'tests/drops_live.gd'
instrumented=benchfile.read_text()
assert instrumented.count('print("PLAY_TIMES ') == 1
benchfile.write_text(instrumented.replace('\tprint("PLAY_TIMES ',"\tvar snapshot89:Dictionary=H.summary()\n\tvar report89:Script=load(\"res://scripts/boot/performance_report_session.gd\")\n\tvar filtered89:Dictionary=report89.clean_snapshot({\"hitch_log\":snapshot89})\n\tvar peaks89:Array=filtered89.hitch_log.get(\"drop_idle_slowest\",[])\n\tcheck(peaks89.size()<=3,\"bounded diagnostics\")\n\tfor peak89:Dictionary in peaks89:\n\t\tvar sum89:=0\n\t\tfor field89:String in [\"key_us\",\"graph_us\",\"evidence_us\",\"document_us\",\"admission_us\",\"membership_us\",\"bind_us\"]:\n\t\t\tsum89+=int(peak89.get(field89,0))\n\t\tcheck(sum89<=int(peak89.usec) and int(peak89.npc_id)>0 and (peak89.phase!=1 or peak89.item_id>0),\"exclusive stage timings on real input\")\n\t\tprint(\"PLAY_PEAK \",JSON.stringify(peak89))\n"+'\tprint("PLAY_TIMES '))
for path,old,new in reversed(edits):patch(path,new,old)
for path in set(x[0] for x in edits):
    assert (root/path).read_bytes()==(work/'trial-ref'/path).read_bytes()
seen={}
ok=[]
for ix,(branch,mode) in enumerate([('before','released'),('after','released'),('after','steady'),('before','steady')]):
    if branch=='after':
        for path,old,new in edits:patch(path,old,new)
    label=branch+mode+str(ix)
    ok.append(test('trial','drops_live','HUNT_LIVE_RESULT',['--live-hunt']+(['--released'] if mode=='released' else []),label))
    if branch=='after':
        for path,old,new in reversed(edits):patch(path,new,old)
print('PAIR_JOB',ok)
assert all(ok) and all(len(x)==1 for x in seen.values()) and len(seen)==4
