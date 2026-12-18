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



pinned['trial']='8b3ceaecb535d5eaada752a67208c143daa26fe2'
stage('trial')
root=stages['trial']

candidate=r"""--- a/scripts/ui/renewal_inventory.gd
+++ b/scripts/ui/renewal_inventory.gd
@@ -852,3 +852,8 @@
 func note_bag_acquisition(item_name: String, source_class: int) -> void:
-	if not _inventory_notice_seeded or source_class<=0 or WALLET_ONLY.has(item_name): return
+	if source_class<=0 or WALLET_ONLY.has(item_name): return
+	# Main may commit a physical reward after load but before the first
+	# deferred ownership snapshot. Only remember a certified incoming name,
+	# never the rest of the loaded bag.
+	if not _inventory_notice_seeded and not _observed_inventory.has(item_name):
+		_observed_inventory[item_name] = int(inventory.get(item_name,0))
 	(_pending_bag_acquisitions.get_or_add(item_name,{}) as Dictionary)[source_class] = true
@@ -894,2 +899,5 @@
 	var exact_gain: bool = false
+	if not _inventory_notice_seeded:
+		for name: String in _bag_acquired_classes:
+			gains[name] = maxi(0,int(inventory.get(name,0))-int(_observed_inventory.get(name,0)))
 	# Only a stack the bag did not hold before is new (user rule 2026-12-08):
@@ -939,3 +947,3 @@
 				grouped[key].amount += count
-		if before == 0 and acquired: candidates.append(reference)
+		if before == 0 and acquired and _inventory_notice_seeded: candidates.append(reference)
 	if not candidates.is_empty():
@@ -952,3 +960,3 @@
 	for name: String in gains:
-		if physical_names.has(name) or int(_observed_inventory.get(name,0)) > 0: continue
+		if not _inventory_notice_seeded or physical_names.has(name) or int(_observed_inventory.get(name,0)) > 0: continue
 		exact_gain = true
--- a/scripts/ui/renewal_hud.gd
+++ b/scripts/ui/renewal_hud.gd
@@ -719,3 +719,4 @@
 	super._process(delta)
-	if _notice_left > 0.0 or not _notice_fifo.is_empty(): _tick_system_loot(delta)
+	if (_notice_left > 0.0 or not _notice_fifo.is_empty()) and is_instance_valid(original_main_ui_controller):
+		_tick_system_loot(delta)
 	if not minimap_mounted:
@@ -1862,2 +1863,3 @@
 var _notice_left := 0.0
+var _notice_retry := false
 const LootSource = preload("res://scripts/resources/current523_definition_rows.gd")
@@ -1867,3 +1869,2 @@
 func _received_items(receipts: Array[Dictionary]) -> void:
-	if not is_instance_valid(original_main_ui_controller): return
 	var changed := false
@@ -1907,4 +1908,16 @@
 		return
-	var row: Dictionary = _notice_fifo.pop_front()
-	original_main_ui_controller.show_loot_notice(row.text, row.color)
+	var row: Dictionary = _notice_fifo.front()
+	if not original_main_ui_controller.show_loot_notice(row.text, row.color):
+		# The installed HUD can be transitioning. One more attempt, then
+		# retain the history only if the required layout is unavailable.
+		if not _notice_retry:
+			_notice_retry = true
+			_notice_left = 0.05
+			return
+		_notice_retry = false
+		_notice_fifo.pop_front()
+		original_main_ui_controller.hide_loot_notice()
+		return
+	_notice_retry = false
+	_notice_fifo.pop_front()
 	_notice_left = 1.8 if _notice_fifo.is_empty() else 0.65
@@ -1914,2 +1927,3 @@
 	_notice_fifo.clear()
+	_notice_retry = false
 	_notice_left = 0.0
"""
subprocess.run(["patch","--batch","-p1"],cwd=root,input=candidate,text=True,check=True)

def patch(p,old,new):
    path=root/p
    data=path.read_text()
    assert data.count(old)==1,(p,old)
    path.write_text(data.replace(old,new))
ctrl="scripts/ui/original_ui/source_main_hud.gd"
hud="scripts/ui/renewal_hud.gd"
patch(ctrl,"func hide_loot_notice() -> void:\n","""func hide_loot_notice() -> void:
	if is_instance_valid(_loot_notice) and _loot_notice.visible:
		Engine.set_meta("hides",int(Engine.get_meta("hides",0))+1)
		print("PLAY_HIDE ",Time.get_ticks_usec()-int(Engine.get_meta("begin",0))," frames=",Engine.get_process_frames()-int(Engine.get_meta("frame",0)))
""")
patch(ctrl,"func show_loot_notice(value: String, color: Color) -> bool:\n","""func show_loot_notice(value: String, color: Color) -> bool:
	if is_instance_valid(_loot_notice) and _loot_notice.visible:
		print("PLAY_REPLACED ",Time.get_ticks_usec()-int(Engine.get_meta("begin",0))," frames=",Engine.get_process_frames()-int(Engine.get_meta("frame",0)))
	var injected:=int(Engine.get_meta("reject_count",0))
	if injected>0:
		Engine.set_meta("reject_count",injected-1)
		print("PLAY_REJECT ",injected)
		return false
	var t:=Time.get_ticks_usec()
	var ok:=_timed_show(value,color)
	var key:="shows" if ok else "failed"
	Engine.set_meta(key,int(Engine.get_meta(key,0))+1)
	Engine.set_meta("begin",Time.get_ticks_usec())
	Engine.set_meta("frame",Engine.get_process_frames())
	print("PLAY_SHOW ",ok," tree=",is_instance_valid(_loot_notice) and _loot_notice.is_visible_in_tree()," cost=",Time.get_ticks_usec()-t)
	return ok

func _timed_show(value: String, color: Color) -> bool:
""")
patch(hud,'\toriginal_main_ui_controller=candidate','\toriginal_main_ui_controller=candidate\n\tprint("PLAY_MOUNT ",Engine.get_process_frames())')
patch(hud,'func _received_items(receipts: Array[Dictionary]) -> void:\n','func _received_items(receipts: Array[Dictionary]) -> void:\n\tprint("PLAY_LOOT ",Engine.get_process_frames()," mounted=",is_instance_valid(original_main_ui_controller)," pending=",_notice_fifo.size())\n')
(root/'tests/reel_dwell.gd').write_text("extends \"res://tests/card_gacha_fusion_shortcut_main_test.gd\"\n## Mounted pack, clean profile, --native-retry --only=변신\n## Exercise the original inventory, result and close controls while an\n## unrelated physical receipt arrives. Registration itself is not loot.\n\nfunc acquire(world: Node) -> bool:\n\treturn SUPPLY.commit(world,[{\"item_class_id\":274,\"amount\":1,\"bless_raw\":1,\"enchant\":0}],\n\t\t{\"kind\":\"twilight_debug_catalog\",\"initial_level_origin\":\"twilight_debug_default_zero\"})\n\nfunc exercise(world: Node, key: String, category: String) -> void:\n\tif not check(physical,\"physical pack required\"): return\n\tvar hud: Node=world.hud\n\tvar controller: Node=hud.original_main_ui_controller\n\tworld._update_hud()\n\thud.refresh_inventory(world.inventory)\n\tawait frames(4)\n\tvar menu: Node=controller._menu_scene.source_nodes[preload(\"res://scripts/ui/original_ui/source_main_menu_bindings.gd\").INVENTORY]\n\tvar owner: Control=menu.get_meta(\"source_button\")._input_area\n\tawait tap(owner.get_global_transform_with_canvas()*(owner.size*0.5))\n\tif not check(hud.original_inventory_is_open(),\"inventory button\"): return\n\tawait frames(20)\n\tvar point:=await slot_point(hud,reference_of(world,key))\n\tif not check(point.is_finite(),\"bag slot \"+category): return\n\tif not check(acquire(world),\"prior actual receipt\"): return\n\tawait frames(3)\n\tvar notice: Node2D=controller._loot_notice\n\tif not check(is_instance_valid(notice) and notice.visible,\"notice before draw\"): return\n\tvar n:int=hud.system_loot.size()\n\tawait tap(point)\n\tawait tap(point)\n\tawait frames(10)\n\tvar window: RefCounted=controller.feature_window(\"card_gacha_result\")\n\tif not check(window!=null and window.is_open() and window.category==category,\"real result\"): return\n\tcheck(world.inventory.get(key,0)==2 and hud.system_loot.size()==n,\"one debit, no line for registration\")\n\tcheck(not notice.visible,\"draw hides old notice\")\n\tfor ix:int in 3:\n\t\tif not check(window.is_open() and world.inventory.get(key,0)==2-ix,\"correct pack \"+str(ix)):return\n\t\tif not check(acquire(world),\"receipt during draw\"):return\n\t\tawait frames(3)\n\t\tcheck(hud.system_loot.size()==n+ix+1 and not notice.visible,\"log only during reveal\")\n\t\tif not window.page_open():await tap(window_point(window,\"Nd_ButtonSet/Btn_Open\"))\n\t\tif not check(await settled(window),\"settled faces\"):return\n\t\tawait frames(6)\n\t\tprint(\"PLAY_REEL \",ix,\" stock=\",world.inventory.get(key,0),\" history=\",hud.system_loot.size(),\" showing=\",notice.visible,\" pending=\",hud._notice_fifo.size())\n\t\tcheck(not notice.visible,\"faces remain unobstructed\")\n\t\tif ix<2:\n\t\t\tvar again:=window_point(window,WINDOW.RETRY_BUTTON)\n\t\t\tif not check(again.is_finite(),\"real retry\"):return\n\t\t\tawait tap(again)\n\t\t\tawait frames(9)\n\tawait tap(window_point(window,\"Nd_TopMenu/Btn_Close\"))\n\tawait frames(5)\n\tprint(\"PLAY_AFTER \",hud.system_loot.size(),\" \",hud._notice_fifo.size(),\" \",notice.visible)\n\tcheck(not window.is_open() and notice.visible and hud.system_loot.size()==n+3,\"release\")\n\tawait create_timer(5.0).timeout\n\tprint(\"PLAY_TOTAL \",hud.system_loot.size(),\" \",Engine.get_meta(\"shows\",0),\" \",Engine.get_meta(\"hides\",0),\" \",Engine.get_meta(\"failed\",0),\" \",notice.visible)\n\tcheck(not notice.visible and hud.system_loot.size()==Engine.get_meta(\"shows\",0),\"once each\")\n\tevidence[category]=n\n")
(root/'tests/first_dwell.gd').write_text("extends \"res://tests/item_stacking523_test.gd\"\n\nfunc frames(n: int=4) -> void:\n\tfor i in n: await process_frame\n\nfunc supply(w: Node,id:int,qty:int=1) -> bool:\n\treturn INVENTORY.commit(w,[{\"item_class_id\":id,\"amount\":qty,\"bless_raw\":1,\"enchant\":0}],{\"kind\":\"twilight_debug_catalog\",\"initial_level_origin\":\"twilight_debug_default_zero\"})\n\nfunc run()->void:\n\tif not check(not FileAccess.file_exists(\"user://twilight_v20_save.json\"),\"isolated profile\"):\n\t\tquit(1)\n\t\treturn\n\troot.size=Vector2i(2048,919)\n\tvar w: Node=load(\"res://Main.tscn\").instantiate()\n\troot.add_child(w)\n\tcurrent_scene=w\n\tw.set_process(false)\n\tw.save_timer=-100000\n\tcheck(QA.enter_game(w),\"entry\")\n\tw.field_population.set_process(false)\n\tw.player.set_physics_process(false)\n\tw._clear_monsters()\n\tw._clear_drops()\n\tvar hud:Node=w.hud\n\tprint(\"PLAY_BOOT owner=\",is_instance_valid(hud.original_main_ui_controller),\" world=\",w.loading_readiness().get(\"ready\",false),\" counter=\",hud.system_loot.size())\n\tvar granted:=supply(w,274)\n\tprint(\"PLAY_EARLY \",granted,\" owner=\",is_instance_valid(hud.original_main_ui_controller),\" world=\",w.loading_readiness().get(\"ready\",false))\n\tfor i in 180:\n\t\tawait process_frame\n\t\tif is_instance_valid(hud.original_main_ui_controller) and w.loading_readiness().get(\"ready\",false):break\n\tawait frames(4)\n\tprint(\"PLAY_READY \",hud.system_loot.size(),\" \",Engine.get_meta(\"shows\",0),\" \",Engine.get_meta(\"failed\",0))\n\tcheck(supply(w,262),\"real addition after mount\")\n\tawait create_timer(5.0).timeout\n\tprint(\"PLAY_TOTAL \",hud.system_loot.size(),\" \",Engine.get_meta(\"shows\",0),\" \",Engine.get_meta(\"hides\",0),\" \",Engine.get_meta(\"failed\",0),\" \",slots(w,274),\" \",slots(w,262))\n\tcheck(hud.system_loot.size()==Engine.get_meta(\"shows\",0) and hud.system_loot.size()==(2 if granted else 1),\"timing probe\")\n\tEngine.set_meta(\"reject_count\",1)\n\tcheck(supply(w,274),\"transient\")\n\tawait create_timer(2.4).timeout\n\tprint(\"PLAY_ONCE \",hud.system_loot.size(),\" \",Engine.get_meta(\"shows\",0),\" \",hud._notice_fifo.size())\n\tcheck(hud.system_loot.size()==3 and Engine.get_meta(\"shows\",0)==3 and hud._notice_fifo.is_empty(),\"retry once\")\n\tEngine.set_meta(\"reject_count\",3)\n\tcheck(supply(w,262),\"unavailable\")\n\tawait create_timer(0.8).timeout\n\tprint(\"PLAY_TWICE \",hud.system_loot.size(),\" \",Engine.get_meta(\"shows\",0),\" \",Engine.get_meta(\"reject_count\",0),\" \",hud._notice_fifo.size())\n\tcheck(hud.system_loot.size()==4 and Engine.get_meta(\"shows\",0)==3 and Engine.get_meta(\"reject_count\",0)==1 and hud._notice_fifo.is_empty(),\"bounded\")\n\tEngine.set_meta(\"reject_count\",0)\n\tcheck(supply(w,274),\"recovered\")\n\tawait frames(12)\n\tcheck(hud.system_loot.size()==5 and Engine.get_meta(\"shows\",0)==4,\"recovered display\")\n\tw.queue_free()\n\tawait frames()\n\tprint(\"PLAY_SYSTEM_RESULT \",JSON.stringify({\"checks\":checks,\"failures\":failures}))\n\tquit(0 if failures.is_empty() else 1)\n")
assert all([test('trial','reel_dwell','GACHA_SHORTCUT_RESULT',['--native-retry','--only=변신'],'reel'),test('trial','first_dwell','PLAY_SYSTEM_RESULT',[],'early')])
