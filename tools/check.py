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
pinned["trial"]="f8f32a33d866e459b2f7f5884a43ccbcdc1f8ba6"
stage("trial")
(stages["trial"]/'tests/village_support_main_test.gd').write_text("extends \"res://tests/field_ui52_main_test.gd\"\n\n## Fresh profile with the original pack and UI52. Never touch a player's save.\nfunc run() -> void:\n\tif FileAccess.file_exists(\"user://twilight_v20_save.json\") or OS.get_environment(\"XDG_DATA_HOME\").is_empty():\n\t\tquit(2)\n\t\treturn\n\troot.size=Vector2i(2048,919)\n\tvar w: Node=load(\"res://Main.tscn\").instantiate()\n\troot.add_child(w)\n\tw.set_process(false)\n\tw.save_timer=-100000\n\tcheck(QA.enter_game(w),\"entry\")\n\tfor i in 200:\n\t\tif w.hud.original_main_ui_controller!=null and w.loading_readiness().get(\"ready\",false): break\n\t\tawait process_frame\n\tawait frames(14)\n\tw.player.set_physics_process(false)\n\tw.field_population.set_process(false)\n\tw._clear_monsters()\n\tvar hud: Node=w.hud\n\tprint(\"PLAY_VILLAGE \",w.field_map.is_safe(w.player.global_position),\" \",w._source_combat_targets_hidden())\n\tcheck(w.field_map.is_safe(w.player.global_position),\"original village\")\n\tw.level=85\n\tw._update_hud()\n\tawait frames(4)\n\tawait palette(w,hud)\n\tawait support(w,hud)\n\tawait test_zone(w,hud)\n\tawait finish52(w)\n\nfunc palette(w: Node,hud: Node) -> void:\n\tvar controller: Object=hud.original_main_ui_controller\n\tvar button: Node=controller._menu_scene.source_nodes[preload(\"res://scripts/ui/original_ui/source_main_menu_bindings.gd\").SKILL]\n\tawait tap(center(button.get_meta(\"source_button\")._input_area))\n\tawait frames(16)\n\tif not check(controller.skill_window_is_open(),\"skill window touch\"):return\n\tvar win: Object=controller.skill_window()\n\tvar seen: Dictionary={}\n\tprint(\"PLAY_LIST \",win._slots.size(),\" \",win._records.size(),\" \",win._scroll_min,\" \",hud.job_skills.size())\n\tfor i84 in 7:\n\t\tfor index: int in win._slots:\n\t\t\tvar slot: Dictionary=win._slots[index]\n\t\t\tvar at:=center(slot.area)\n\t\t\tvar hit:Dictionary=hud.original_skill_window_hit_at(at)\n\t\t\tif index%4==0:print(\"PLAY_ENTRY \",index,\" \",at,\" \",slot.id,\" \",hit.get(\"id\",\"\"),\" \",win._records[index].get(\"grade\",\"-\"))\n\t\t\tif hit.get(\"id\")!=slot.id:continue\n\t\t\tvar rec: Dictionary=win._records[index]\n\t\t\tvar original: Dictionary=preload(\"res://scripts/loot/current523_item_grade.gd\").color_info(rec)\n\t\t\tif not original.ok or seen.has(original.grade_id):continue\n\t\t\tvar mp_before:int=w.mp\n\t\t\tawait tap(at)\n\t\t\tif not check(win.name_hint!=null and win.name_hint.text==str(rec.name),\"specific skill selected\"):continue\n\t\t\tvar expected: Color=original.color\n\t\t\tcheck(win.name_hint.get_theme_color(\"font_color\").to_html(false)==expected.to_html(false),\"label palette\")\n\t\t\tvar line: Object=win._line_desc\n\t\t\tif is_instance_valid(line._scene):\n\t\t\t\tvar rgb: Array=line._scene.source_nodes[line.TITLE].get_meta(\"source_rgba\")\n\t\t\t\tcheck(rgb.slice(0,3)==[expected.r8,expected.g8,expected.b8],\"authored line palette\")\n\t\t\tcheck(w.mp==mp_before,\"name inspection never spends\")\n\t\t\tseen[original.grade_id]=expected.to_html(false)\n\t\t\tif seen.size()>=3:break\n\t\tif seen.size()>=3 or win._scroll<=win._scroll_min:break\n\t\tvar mid:Vector2=center(win._scroll_area())\n\t\tawait gesture(mid+Vector2(0,94),mid-Vector2(0,94),0.0,6)\n\tprint(\"PLAY_GRADE \",seen)\n\tcheck(seen.size()>=2,\"visible original palette\")\n\tcontroller.close_skill_window()\n\tawait frames(6)\n\nfunc support(w: Node,hud: Node) -> void:\n\tvar catalog: Object=w.original_skills.catalog\n\tw.level=85\n\tfor record: Dictionary in catalog.class_records():\n\t\tif record.get(\"activation\")==\"active\":catalog.learned[str(record.id)]=1\n\tw._rebuild_skill_record_index()\n\tw.mp=w._effective_max_mp()\n\tw.hp=w._effective_max_hp()\n\tw.skill_cooldowns.clear()\n\tw.skill_global_cooldown=0.0\n\tvar chosen: Dictionary={}\n\tfor record: Dictionary in catalog.class_records():\n\t\tif record.get(\"mode\")!=\"buff\" or not catalog.permitted(record) or not w.original_skills.auto_wants(record): continue\n\t\tif not w._quickslot_auto_allowed({\"kind\":\"skill\",\"id\":str(record.name)}):continue\n\t\tchosen=record\n\t\tbreak\n\tif not check(not chosen.is_empty(),\"available original self buff\"):return\n\tvar pos:=empty_visible(w,hud)\n\tif not check(pos>=0,\"vacant slot\"):return\n\tw._on_quickslot_assignment_requested(hud.quickslot_index(pos),\"skill\",str(chosen.name))\n\tawait frames(6)\n\tvar pt:=center(slot_control(hud,pos))\n\tvar mp:int=w.mp\n\tawait tap(pt)\n\tprint(\"PLAY_BUFF \",chosen.id,\" \",mp,\" \",w.mp,\" \",w.active_skill_buffs.has(chosen.name))\n\tcheck(w.active_skill_buffs.has(chosen.name) and w.pending_attack.is_empty(),\"manual village buff\")\n\tvar paid:int=w.mp\n\tawait tap(pt)\n\tcheck(w.mp==paid,\"cooldown respected\")\n\tw.active_skill_buffs.erase(chosen.name)\n\tw.skill_cooldowns.clear()\n\tw.skill_global_cooldown=0.0\n\tw.mp=w._effective_max_mp()\n\tawait gesture(pt,pt+Vector2(0,L.AUTO_DISTANCE+20),0.0,5)\n\tw._run_auto_buff_quickslots(1.0)\n\tcheck(w.active_skill_buffs.has(chosen.name) and w.pending_attack.is_empty(),\"automatic village buff\")\n\thud.quickslot_edit_requested.emit(\"clear\",hud.quickslot_index(pos),-1)\n\tawait frames(4)\n")
ok=[test("trial","village_support_main_test","FIELD_UI52_RESULT",[])]
ok.append(test("trial","skill_area_combat_main_test","SKILL_AREA_COMBAT_MAIN_RESULT",[]))
stage("base")
shutil.copyfile(stages['trial']/'tests/village_support_main_test.gd',stages['base']/'tests/village_support_main_test.gd')
old=test("base","village_support_main_test","FIELD_UI52_RESULT",[])
print("PAIR_JOB",ok,old)
assert all(ok)