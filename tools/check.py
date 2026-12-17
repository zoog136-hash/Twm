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

def measure(key):
    root=stages[key]
    src=Path('tests/card_gacha_fusion_shortcut_main_test.gd').read_text()
    src=src.replace('await frames(20)\n\tworld.hud.card_fusion_requested','await frames(20)\n\tseed(1781)\n\tworld.hud.card_fusion_requested')
    src=src.replace('else:await tap(point)','else:await tap_probe(point,category+"-1")').replace('await tap(again)\n\t\t\tawait tap(again)','await tap_probe(again,category+"-2")\n\t\t\tawait tap(again)').replace('await tap(again)\n\t\tawait frames(12)','await tap_probe(again,category+"-3")\n\t\tawait frames(12)')
    src=src.replace('seed(1781)','seed(1781)\n\tworld.source_shop.inventory_tickets.random.seed=1781\n\tprobe_world=world')
    src=src.replace('print("BAG_LAST "', 'print("PLAY_SAVED ",category," ",world.source_shop.inventory_tickets.random.state," ",int(world.inventory.get("다이아",0))-diamond)\n\t\tprint("BAG_LAST "')
    src=src.replace('await settled(window)','await observed_settle(window)')
    src+="""
var label_1781: String
var stamp_1781: int
var began_1781: int
var samples_1781: Array=[]
func observe_frame() -> void:
    var instant:=Time.get_ticks_usec()
    samples_1781.append(instant-stamp_1781)
    stamp_1781=instant
func observed_settle(window: RefCounted) -> bool:
    var settled_ok:=await settled(window)
    if process_frame.is_connected(observe_frame):process_frame.disconnect(observe_frame)
    var elapsed:=Time.get_ticks_usec()-began_1781
    var visible: bool=window.is_open() and window._scene.is_visible_in_tree() and window.page_open() and window._pending_faces.is_empty()
    var n:=samples_1781.size()
    if n>0:
        samples_1781.sort()
        print("PLAY_SETTLED ",label_1781," ",JSON.stringify({"visible":visible,"done":settled_ok,"duration":elapsed,"n":n,"p95":samples_1781[ceili(n*0.95)-1],"max":samples_1781[-1],"gt16":samples_1781.filter(func(a):return a>16000).size(),"gt50":samples_1781.filter(func(a):return a>50000).size()}))
    return settled_ok and visible

var probe_world: Node
const PROBE=preload("res://scripts/boot/frame_hitch_log.gd")
func tap_probe(at: Vector2, label: String) -> void:
    PROBE._details.clear()
    samples_1781.clear()
    stamp_1781=Time.get_ticks_usec()
    began_1781=stamp_1781
    label_1781=label
    process_frame.connect(observe_frame)
    var t:=Time.get_ticks_usec()
    var spans: Array=[]
    touch(at,true)
    await process_frame
    spans.append(Time.get_ticks_usec()-t)
    t=Time.get_ticks_usec()
    touch(at,false)
    var up:=Time.get_ticks_usec()-t
    var stats: Dictionary=PROBE._details.duplicate(true)
    for ix: int in 6:
        await process_frame
        spans.append(Time.get_ticks_usec()-t)
        t=Time.get_ticks_usec()
        if ix==0 and not stats.has("card.ticket_reveal_setup") and not stats.has("ui.window_configure"):stats=PROBE._details.duplicate(true)
    print("PLAY_RELEASE ",label," ",up," ",Engine.max_fps)
    var summary: Dictionary={}
    for k: String in stats:
        if k.begins_with("ui.window_") or k.begins_with("ui.step_") or k.begins_with("card.ticket_") or k in ["ui.scene_record_read","ui.scene_scope","hud.publish_stats"]:
            summary[k.get_slice(".",1)]=stats[k].slice(0,2)
    var view: RefCounted=probe_world.hud.original_main_ui_controller.feature_window("card_gacha_result")
    if view!=null and view.is_open():
        var ids: Array=[]
        for card: Dictionary in view.results:ids.append(str(card.get("id",card.get("name",""))))
        print("PLAY_DEAL ",label," ",ids.size()," ",str(ids).sha256_text().left(16)," ",probe_world.source_shop.inventory_tickets.random.state)
    print("PLAY_CARD ",label," ",spans," ",JSON.stringify(summary))
""".replace("    ","\t")
    (root/'tests/ticket_1781.gd').write_text(src)
    return test(key,"ticket_1781","GACHA_SHORTCUT_RESULT",["--retry-pack","--native-retry","--quick"])


def scroll_test():
    results=[]
    def probe(source,key,marker):
        (stages['base']/'tests'/(key+'.gd')).write_text(source)
        results.append(test("base",key,marker,[]))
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
    var registered: Dictionary=await drag_to_quick(name,6)
    print("PLAY_DRAG ",registered.get("error","")," ",registered.get("ok",false)," ",registered.get("slot",-1)," ",registered.get("message","")," ",hud.active_section," ",hud.original_inventory_is_open())
    if not registered.get("ok",false):
        w._on_quickslot_assignment_requested(hud.quickslot_index(6),"item",key)
        print("PLAY_DIRECT ",str(w.quickslots[hud.quickslot_index(6)]).length()," ",hud.message_label.text)
        check(false,"actual drag failed even if direct call succeeds")
    if hud.original_inventory_is_open():hud.toggle_inventory()
    await frames()
    var bar: Control=hud.original_quickslot_control(6)
    await tap(bar.get_global_transform_with_canvas()*(bar.size*0.5))
    print("PLAY_SCROLL tap ",hud.active_section," ",hud.enhancement_scroll_name==scroll," ",w.inventory.get(name,0)," ",hud.message_label.text)
    check(hud.active_section==page and hud.enhancement_scroll_name==scroll and w.inventory.get(name,0)==initial,"same owner from actual quickslot")
    w.queue_free()
    await frames()
    restore_user("user://")
'''.replace('    ','\t')+quick[quick.index('func run() -> void:'):]
    probe(quick,"current_scroll","QUICKSLOT_BAG_PARITY_RESULT")
    return all(results)

pinned["playback"]="37889e6f202be1fcaadc466c2c649cd00e6fde99"
results={}
for key in ["base","playback"]:
    stage(key)
    results[key]=measure(key)
    if key=="base":results["scroll"]=scroll_test()
print("PLAY final",results,flush=True)
assert all(results.values())