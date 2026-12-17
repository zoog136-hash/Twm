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


def probes62(key):
    project=stages[key]/"scripts"
    for path,names in {
        'loot/patch523_monster_drops.gd':'_current_item_entry _current_source_document _describe_item _current_host_condition_admission _document_item_condition _catalog_index _current_host_bindings _current_native_bindings _working_document _replay_graph _known_entry',
        'resources/current523_item_data.gd':'gacha_craft_ids describe',
    }.items():
        f=project/path
        raw=f.read_text()
        for name in names.split():
            sig=next((l for l in raw.splitlines() if l.startswith(('func '+name+'(','static func '+name+'('))),None)
            if not sig or '->' not in sig or not sig.endswith(':'):continue
            args=','.join(v.strip().split(':')[0].strip() for v in sig.split('(',1)[1].split(') ->')[0].split(',') if v.strip())
            typ=sig.split('-> ')[1][:-1]
            if typ=='void':continue
            mid='\n\tvar tick62:=Time.get_ticks_usec()\n\tvar r62:'+typ+'=_trace62'+name+'('+args+')\n\tpreload("res://scripts/boot/frame_hitch_log.gd").detail("lv62.'+name+'",tick62)\n\treturn r62\n\n'
            raw=raw.replace(sig,sig+mid+sig.replace('func '+name,'func _trace62'+name))
        f.write_text(raw)


def track(key):
    pop=stages[key]/'scripts/maps/idle_drop_read.gd'
    hook="\t\tvar t73:=Time.get_ticks_usec()\n\t\tvar done := Drops.warm_item_step(item_id, budget_usec)\n\t\tvar v73:=Time.get_ticks_usec()-t73\n\t\tif v73>7000: print(\"PLAY_ITEM \",job.identity.source_npc_id,\" \",item_id,\" \",v73,\" \",done,\" \",Drops._indexes.size(),\" \",Rows._relations.size())"
    pop.write_text(pop.read_text().replace('\t\tvar done := Drops.warm_item_step(item_id, budget_usec)',hook))
    f=stages[key]/'scripts/loot/patch523_monster_drops.gd'
    raw=f.read_text().replace('var admission: Dictionary = _document_item_condition(original,id,detail)','''var t73:=Time.get_ticks_usec()
		var admission: Dictionary = _document_item_condition(original,id,detail)
		if Time.get_ticks_usec()-t73>2000:print("PLAY_COND ",id," ",Time.get_ticks_usec()-t73)''')
    f.write_text(raw)

stage("base")
probes62('base')
track('base')
raw=(work/'base-ref/tests/benchmark_first_kill_drops.gd').read_text()
raw=raw[:raw.index('\tvar killed: Dictionary')] + "\tvar targets59:Dictionary={}\n\tfor slot:Dictionary in population.slots:\n\t\tvar monster:Variant=slot.get(\"monster\")\n\t\tif not is_instance_valid(monster) or monster.dead or not monster.visible:continue\n\t\tvar npc:int=int(monster.loot_source_identity.get(\"source_npc_id\",-1))\n\t\tif npc in [707,356,357]:\n\t\t\tif not targets59.has(npc):targets59[npc]=[]\n\t\t\ttargets59[npc].append(monster)\n\tprint(\"PLAY_ACTORS \",targets59.keys())\n\tif not targets59.has(707):quit(1);return\n\tworld.set_process(false)\n\tworld.player.set_physics_process(false)\n\tworld.player.set_auto_enabled(false)\n\tpopulation.set_process(false)\n\tfor actor:Node in world.monsters_root.get_children():actor.set_physics_process(false)\n\tHITCH.enabled=true\n\tvar order66: Array = [356,357,707] if \"--first-one\" in OS.get_cmdline_user_args() else [356,707,357]\n\tvar peak66:=0\n\tfor npc:int in order66:\n\t\tif not targets59.has(npc):continue\n\t\tvar target:Node=targets59[npc][0]\n\t\tvar view:Node=world.player.original_source_preview\n\t\tif npc==357:world.experience=world.exp_need-1\n\t\tprint(\"PLAY_OWN \",npc,\" \",DROPS.membership_cached(npc),\" \",population._idle_drop_queue.size(),\" \",DROPS._definition_lru.size(),\" \",DROPS._indexes.size())\n\t\tworld.rng.seed=761+npc\n\t\tworld._hunt_diamond_rng.seed=123+npc\n\t\tvar stats59:Array=[world.gold,world.level,world.experience]\n\t\tvar prev:Array=world.ground_loot.records.keys()\n\t\tHITCH._details.clear()\n\t\tvar t2:=Time.get_ticks_usec()\n\t\ttarget.take_damage(int(target.hp)+1)\n\t\tvar t3:=Time.get_ticks_usec()\n\t\tvar stages:Dictionary={}\n\t\tfor k:String in HITCH._details:\n\t\t\tif k.begins_with(\"lv62\") or k.begins_with(\"drop.\") or k==\"kill.level\" or k==\"kill.drop\":\n\t\t\t\tstages[k]=HITCH._details[k].slice(0,2)\n\t\tvar goods:Array=[]\n\t\tfor rid:Variant in world.ground_loot.records:\n\t\t\tif prev.has(rid):continue\n\t\t\tvar rec:Dictionary=world.ground_loot.records[rid]\n\t\t\tgoods.append([rec.item_name,rec.quantity])\n\t\tvar fp:=JSON.stringify([goods,str(world.rng.state),str(world._hunt_diamond_rng.state)]).sha256_text().left(24)\n\t\tprint(\"PLAY_KILL \",npc,\" \",t3-t2,\" \",world.gold-stats59[0],\" \",world.level-stats59[1],\" \",world.experience-stats59[2],\" \",goods.size(),\" \",fp)\n\t\tfor a in range(0,stages.size(),10):\n\t\t\tvar out73:Dictionary={}\n\t\t\tfor n:String in stages.keys().slice(a,a+10):out73[n]=stages[n]\n\t\t\tprint(\"PLAY_LV \",npc,\" \",JSON.stringify(out73))\n\t\tvar shown62:=0\n\t\tfor overlay:Variant in view._overlay_nodes:\n\t\t\tif not is_instance_valid(overlay) or overlay._reference_overlay_parent.get(\"request_key\")!=\"current523:combat_result:level_up\":continue\n\t\t\tvar layers66:Array=overlay._cooked_sprites if overlay.cooked_actor() else overlay._layers\n\t\t\tfor leaf:Sprite2D in layers66:\n\t\t\t\tif leaf.is_visible_in_tree() and leaf.texture!=null and leaf.modulate.a>0:\n\t\t\t\t\tvar pixels66:Image=leaf.texture.get_image()\n\t\t\t\t\tif pixels66!=null and (not pixels66.is_compressed() or pixels66.decompress()==OK) and pixels66.get_used_rect().has_area():shown62+=1\n\t\t\tprint(\"PLAY_BANK \",npc,\" \",overlay.reference_bank_status.get(\"source_actor_id\"),\" \",overlay.reference_bank_status.get(\"cooked\"),\" \",overlay.is_visible_in_tree(),\" \",shown62)\n\t\tprint(\"PLAY_DISPLAY \",npc,\" \",view.source_effect_status.get(\"status\"),\" \",view.source_effect_status.get(\"reason\"),\" \",view.source_effect_status.get(\"manifest_sha256\",\"\"),\" \",view.source_effect_status.get(\"action_id\"),\" \",view.source_effect_status.get(\"source_action_domain\",{}).get(\"action_ids\"))\n\t\tawait process_frame\n\t\tprint(\"PLAY_FRAME \",npc,\" \",Time.get_ticks_usec()-t2)\n\t\tvar last66:=Time.get_ticks_usec()\n\t\tpeak66=maxi(peak66,last66-t2)\n\t\tfor f:int in 100:\n\t\t\tawait process_frame\n\t\t\tvar now66:=Time.get_ticks_usec()\n\t\t\tpeak66=maxi(peak66,now66-last66)\n\t\t\tlast66=now66\n\tprint(\"PLAY_PEAK \",peak66)\n\tprint(\"FIRST_KILL_DONE \",targets59.size())\n\tworld.queue_free()\n\tawait process_frame\n\tquit(0)\n"
raw=raw.replace('var entered: Variant','world.rng.seed=1783\n\tseed(1783)\n\tvar entered: Variant')
(stages['base']/'tests/race.gd').write_text(raw)
assert test('base','race','FIRST_KILL_DONE',['--land=4','--x=33267','--y=32414','--phone=1','--mode=direct','--idle=300','--twilight-cooked-actors='+str(pack/'cooked')])
