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
        if line.startswith(('          at:',marker,'AUTO_ROUTE_BENCH ','PLAY_','BODY_','SCENE_','ERROR:','SCRIPT ERROR')) or '_FAIL' in line:
            print('PLAY',tag,name,line[:950],flush=True)
    print('PLAY result',tag,name,good,ok,flush=True)
    return good and ok


def probes62(key):
    project=stages[key]/"scripts"
    for path,names in {
        'animation/original_source_preview.gd':'notify_current_source_combat_result _spawn_current523_source_effect _make_selected_current_source_effect_internal _configure_reference_bank_internal _configure_cooked _source_texture _plan_texture advance_reference_source',
        'resources/current523_source_effect_selection.gd':'_action _feedback_action _bank select_combat_result',
        'resources/checked_resource_bytes.gd':'read read_json',
        'resources/cooked_actor_store.gd':'effect_index lookup_inputs',
        'resources/reference_sp2_bank.gd':'load_bank _json _open_static',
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

ok=[]
pinned['after']=pinned['base']
for key in ['base','after']:
    stage(key)
    filed=stages[key]/"scripts/maps/field_population.gd"
    src=filed.read_text()
    assert src.count("\t\tvar groups: Dictionary = PATCH523_DROPS.prewarm(identity, loot_catalog)")==1
    use="\t\tvar groups: Dictionary\n\t\tif world.get(\"_boot_loading_finished\") == true:\n\t\t\t# Keep the live catalog and expiry guards used by an idle bind.\n\t\t\t# Retain candidates only. No choice, reward or roll happens here.\n\t\t\tvar prefs: Variant = world.get(\"ui_preferences\")\n\t\t\tvar minutes: int = int(prefs.get(\"patch523_source_clock_offset_minutes\",540)) if prefs is Dictionary else 540\n\t\t\tgroups = IDLE_DROPS.finish({\"identity\":identity}, loot_catalog, minutes)\n\t\telse:\n\t\t\tgroups = PATCH523_DROPS.prewarm(identity, loot_catalog)" if key=='after' else "\t\tvar groups: Dictionary = PATCH523_DROPS.prewarm(identity, loot_catalog)"
    src=src.replace("\t\tvar groups: Dictionary = PATCH523_DROPS.prewarm(identity, loot_catalog)",'\\t\\tvar tick71:=Time.get_ticks_usec()\\n'.encode().decode('unicode_escape') + use + "\n\t\tif npc_id in [356,357,707]:print(\"PLAY_BIND \",npc_id,\" \",world.get(\"_boot_loading_finished\"),\" \",Time.get_ticks_usec()-tick71,\" \",groups.size())")
    filed.write_text(src)
    probes62(key)
    mgr=stages[key]/'scripts/loot/ground_loot_manager.gd'
    src=mgr.read_text()
    sig='func _create_view(record: Dictionary) -> Button:'
    assert src.count(sig)==1
    src=src.replace(sig,sig+"\n\tvar started70:=Time.get_ticks_usec()\n\tvar prev70:Dictionary=FRAME_HITCH._details.duplicate(true)\n\tvar view70:=_make70(record)\n\tvar elapsed70:=Time.get_ticks_usec()-started70\n\tvar timings70:Dictionary={}\n\tfor key70:String in FRAME_HITCH._details:\n\t\tif not key70.begins_with(\"drop.\") and not key70.begins_with(\"lv62.\") and not key70.begins_with(\"sp2.\"):continue\n\t\tvar delta70:int=FRAME_HITCH._details[key70][0]-prev70.get(key70,[0])[0]\n\t\tif delta70!=0:timings70[key70]=delta70\n\tprint(\"PLAY_VIEW \",elapsed70,\" \",JSON.stringify(timings70))\n\treturn view70\n\nfunc _make70(record: Dictionary) -> Button:")
    mgr.write_text(src)
    raw=(work/(key+'-ref')/'tests/benchmark_first_kill_drops.gd').read_text()
    raw=raw[:raw.index('\tvar killed: Dictionary')] + "\tvar targets59:Dictionary={}\n\tfor slot:Dictionary in population.slots:\n\t\tvar monster:Variant=slot.get(\"monster\")\n\t\tif not is_instance_valid(monster) or monster.dead or not monster.visible:continue\n\t\tvar npc:int=int(monster.loot_source_identity.get(\"source_npc_id\",-1))\n\t\tif npc in [707,356,357]:\n\t\t\tif not targets59.has(npc):targets59[npc]=[]\n\t\t\ttargets59[npc].append(monster)\n\tprint(\"PLAY_ACTORS \",targets59.keys())\n\tif not targets59.has(707):quit(1);return\n\tworld.set_process(false)\n\tworld.player.set_physics_process(false)\n\tworld.player.set_auto_enabled(false)\n\tpopulation.set_process(false)\n\tfor actor:Node in world.monsters_root.get_children():actor.set_physics_process(false)\n\tHITCH.enabled=true\n\tfor npc:int in [356,707,357]:\n\t\tif not targets59.has(npc):continue\n\t\tvar target:Node=targets59[npc][0]\n\t\tvar view:Node=world.player.original_source_preview\n\t\tif npc==357:world.experience=world.exp_need-1\n\t\tworld.rng.seed=761+npc\n\t\tworld._hunt_diamond_rng.seed=123+npc\n\t\tvar stats59:Array=[world.gold,world.level,world.experience]\n\t\tvar prev:Array=world.ground_loot.records.keys()\n\t\tHITCH._details.clear()\n\t\tvar t2:=Time.get_ticks_usec()\n\t\ttarget.take_damage(int(target.hp)+1)\n\t\tvar t3:=Time.get_ticks_usec()\n\t\tvar stages:Dictionary={}\n\t\tfor k:String in HITCH._details:\n\t\t\tif k.begins_with(\"drop.\") or k.begins_with(\"kill.\") or k==\"kill.drop\":\n\t\t\t\tstages[k]=HITCH._details[k].slice(0,2)\n\t\tvar goods:Array=[]\n\t\tfor rid:Variant in world.ground_loot.records:\n\t\t\tif prev.has(rid):continue\n\t\t\tvar rec:Dictionary=world.ground_loot.records[rid]\n\t\t\tgoods.append([rec.item_name,rec.quantity])\n\t\tvar fp:=JSON.stringify([goods,str(world.rng.state),str(world._hunt_diamond_rng.state)]).sha256_text().left(24)\n\t\tprint(\"PLAY_KILL \",npc,\" \",t3-t2,\" \",world.gold-stats59[0],\" \",world.level-stats59[1],\" \",world.experience-stats59[2],\" \",goods.size(),\" \",fp)\n\t\tprint(\"PLAY_LV \",npc,\" \",JSON.stringify(stages))\n\t\tvar shown62:=0\n\t\tfor overlay:Variant in view._overlay_nodes:\n\t\t\tif not is_instance_valid(overlay) or overlay._reference_overlay_parent.get(\"request_key\")!=\"current523:combat_result:level_up\":continue\n\t\t\tfor leaf:Node in overlay.find_children(\"*\",\"Sprite2D\",true,false):\n\t\t\t\tif leaf.is_visible_in_tree() and leaf.texture!=null:shown62+=1\n\t\t\tprint(\"PLAY_BANK \",npc,\" \",overlay.reference_bank_status.get(\"source_actor_id\"),\" \",overlay.reference_bank_status.get(\"cooked\"),\" \",overlay.is_visible_in_tree(),\" \",shown62)\n\t\tprint(\"PLAY_DISPLAY \",npc,\" \",view.source_effect_status.get(\"status\"),\" \",view.source_effect_status.get(\"reason\"),\" \",view.source_effect_status.get(\"manifest_sha256\",\"\"),\" \",view.source_effect_status.get(\"action_id\"),\" \",view.source_effect_status.get(\"source_action_domain\",{}).get(\"action_ids\"))\n\t\tawait process_frame\n\t\tprint(\"PLAY_FRAME \",npc,\" \",Time.get_ticks_usec()-t2)\n\t\tfor f:int in 100:await process_frame\n\tprint(\"FIRST_KILL_DONE \",targets59.size())\n\tworld.queue_free()\n\tawait process_frame\n\tquit(0)\n"
    raw=raw.replace('HITCH.enabled=true',"HITCH.enabled=true\n\tprint(\"PLAY_WORLD \",world._boot_loading_finished,\" \",str(population.last_drop_prewarm).left(180))\n\tconst D71=preload(\"res://scripts/loot/patch523_monster_drops.gd\")").replace('var t2:=Time.get_ticks_usec()',"var ident71:Dictionary=target.loot_source_identity.duplicate(false)\n\t\tident71.source_clock_offset_minutes=int(world.ui_preferences.get(\"patch523_source_clock_offset_minutes\",540))\n\t\tvar memo71:Dictionary=D71._roll_memo.get(\"%d|%s\" % [ident71.hash(),true],{})\n\t\tprint(\"PLAY_BEFORE \",npc,\" \",D71.membership_cached(npc),\" \",memo71.size(),\" \",memo71.get(\"groups\",{}).size(),\" \",D71._indexes.size())\n\t\tvar t2:=Time.get_ticks_usec()" )
    raw=raw.replace('var entered: Variant','world.rng.seed=1783\n\tseed(1783)\n\tvar entered: Variant')
    (stages[key]/'tests/race.gd').write_text(raw)
    ok.append(test(key,'race','FIRST_KILL_DONE',['--land=4','--x=33267','--y=32414','--phone=1','--mode=direct','--idle=300','--twilight-cooked-actors='+str(pack/'cooked')]))
print('PAIR_JOB',ok)
assert all(ok)
