import subprocess, os, sys, json, hashlib, traceback, shutil
from pathlib import Path
from replay_523 import stage, engine, stages, work, temp, pack, pinned, launch, cli
pinned['base']='778d0369ef36cea22129429c117dacc3117c1a4d'
pinned['ticket']='54653270c78ccc4db6743318b27374eab44fdeee'
pinned['body']='a7d67fe16a6359ecf9ec496020e91649c5650254'
sys.path[:0] = [str(Path('tools/boot').resolve()),str(Path('tools/android').resolve())]
import startup_ota, prepare_private_startup as prep, published_startup as pub, replay_published_startup as replay
plain=work/'published.pck'
apk=temp/'1781.apk'
subprocess.run(['unzip','-q',apk,'assets/*','-d',work],check=True)
subprocess.run([engine,'--headless','--path','.', '--script','tools/android/pack_shell.gd','--',work/'assets',plain],check=True)
ticket=replay.ticket_from(Path.cwd())
pins=ticket['pin']
assert pins['release_tag']=='startup-523.1779'
raw=pub.read_apk_receipt(apk,'519526cd5124aa478f801a19457681cdcf2f66f8085278df1de0431ba1e94ce0',startup_ota.read_pack(plain))
assert json.loads(raw)==pins and set(pub.selection_bindings(pack).values())=={pins['source']}
installer=work/'verify_choice.gd'
script=Path('tools/boot/verify_private_startup_install.gd').read_text()
installer.write_text(script.replace('STARTUP.select(pack.root, "", source)','STARTUP.select(pack.root, "", source, true)').replace('STARTUP._prepared_files.keys()','STARTUP._installed_reuse.keys()'))
env=os.environ.copy()
launch_opts=dict(env,XDG_DATA_HOME=str(work/'verify'),TWILIGHT_ENTRY_RESULT=str(work/'installed.json'),TWILIGHT_PREPARED_ARCHIVES=json.dumps([str(temp/'archive/twilight523-startup-01.zip')]),TWILIGHT_PREPARED_SOURCE_KEY=pins['source'])
prep.run_game(engine,plain,installer,pack,work,launch_opts,600)
assert len(json.loads((work/'installed.json').read_text())['models'])==445
print("PLAY installer verified 445",flush=True)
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

def diagnostics():
    stage("base")
    results=[]
    def probe(source,key,marker):
        (stages['base']/'tests'/(key+'.gd')).write_text(source)
        results.append(test("base",key,marker,[]))
    menu=Path('tests/feature_menu_touch523_test.gd').read_text()
    menu=menu.replace('if not await _tap(_native_close(hud)):return "no_close/"+opened','''if section=="refine523" and controller.refine_window()!=null and controller.refine_window().chaos!=null:
            var pos: Vector2=controller.refine_window().chaos.scene.get_global_transform_with_canvas()*Vector2(-470,0)
            if not root.get_visible_rect().has_point(pos):return "outside"
            for pressed: bool in [true,false]:
                var touch:=InputEventScreenTouch.new()
                touch.position=pos
                touch.pressed=pressed
                root.push_input(touch,true)
                await process_frame
            if controller.refine_window_is_open():return "remains/choice"
        elif not await _tap(_native_close(hud)):return "no_close/"+opened'''.replace('    ','\t'))
    probe(menu,"current_menu","FEATURE_MENU_TOUCH_RESULT")
    wallet=Path("tests/clear_drops_ground_map_main_test.gd").read_text()
    wallet=wallet.replace("var at: Vector2 = world.player.global_position",'''var at: Vector2 = world.player.global_position
    var money=preload("res://scripts/loot/currency_drops.gd")
    var wallet: Dictionary=money.wallet_record(money.DIAMOND)
    wallet["hunt_reward"]=true'''.replace('    ','\t'))
    for n in (10,20):
        wallet=wallet.replace('world._spawn_ground_drop("아데나", at, %d + i)'%n,'loot.spawn(money.DIAMOND, at, %d+i, "hunt", {"item_record":wallet})'%n)
    probe(wallet,"current_floor","CLEAR_DROPS_MAP_RESULT")
    quick=Path("tests/quickslot_bag_parity523_main_test.gd").read_text()
    quick=quick[:quick.index("\tfor case: Array in CASES:",quick.index("func runtime()"))]+'''
    var grant: Array=[{"item_class_id":3192,"amount":1,"bless_raw":1,"enchant":0},{"item_class_id":6401,"amount":2,"bless_raw":1,"enchant":0}]
    if not check(preload("res://scripts/loot/patch523_item_inventory.gd").commit(w,grant,{"kind":"twilight_debug_catalog","initial_level_origin":"twilight_debug_default_zero"}),"supply"):return
    var key: String=""
    for uid: String in w.item_instances:
        var rec: Dictionary=w.item_instances[uid]
        if int(rec.get("record",{}).get("source_item_class_id",0))==6401:
            key=str(rec.name)+"@@@"+uid
    if not check(not key.is_empty(),"physical reference"):return
    w._update_hud()
    hud.refresh_inventory(w.inventory)
    await frames(5)
    var p:=await slot_point(key)
    if not check(p.is_finite(),"physical target in bag"):return
    var name:=key.get_slice("@@@",0)
    var initial: int=w.inventory.get(name,0)
    await tap(p)
    await tap(p)
    var page: String=hud.active_section
    var scroll: String=hud.enhancement_scroll_name
    print("PLAY_SCROLL bag ",page," ",scroll==key," ",initial," ",hud.message_label.text)
    check(page=="enhance" and not scroll.is_empty() and w.inventory.get(name,0)==initial,"bag target screen")
    hud._close_workspace()
    await frames()
    var registered: Dictionary=await drag_to_quick(name,0)
    if not check(registered.get("ok",false),"drag enabled "+str(registered.get("message",""))):return
    if hud.original_inventory_is_open():hud.toggle_inventory()
    await frames()
    var bar: Control=hud.original_quickslot_control(0)
    await tap(bar.get_global_transform_with_canvas()*(bar.size*0.5))
    print("PLAY_SCROLL tap ",hud.active_section," ",hud.enhancement_scroll_name==scroll," ",w.inventory.get(name,0)," ",hud.message_label.text)
    check(hud.active_section==page and hud.enhancement_scroll_name==scroll and w.inventory.get(name,0)==initial,"same owner from actual quickslot")
    w.queue_free()
    await frames()
    restore_user("user://")
'''.replace('    ','\t')+quick[quick.index('func run() -> void:'):]
    probe(quick,"current_scroll","QUICKSLOT_BAG_PARITY_RESULT")
    return all(results)

assert diagnostics()
