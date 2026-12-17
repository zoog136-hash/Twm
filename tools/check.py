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
        if line.startswith((marker,'AUTO_ROUTE_BENCH ','PLAY_','SHOP_LIST_BENCH ','BODY_','SCENE_','ERROR:','SCRIPT ERROR')) or '_FAIL' in line:
            print('PLAY',tag,name,line[:950],flush=True)
    print('PLAY result',tag,name,good,ok,flush=True)
    return good and ok

pinned['final']='23a1a1feda0563c8969c159da07da11d3c565af0'
results={}
def attempt(tag,case,marker,args=None,alias=None):
    try:results[tag+'-'+(alias or case)]=test(tag,case,marker,args,alias)
    except Exception:
        traceback.print_exc()
        results[tag+'-'+(alias or case)]=False

source=Path("tests/field_hotspot_landing_main_test.gd").read_text()
source=source.replace('for area: Array in regions:', 'var chosen: Array=regions[4]\n\tif int(chosen[0])!=258882:return\n\tfor area: Array in [chosen]:')
source=source.replace('move_to(location.position)','world.rng.seed=1781\n\tworld.field_population.retry_jitter.seed=1781\n\tmove_to(location.position)')
source=source.replace('for actor: Node in actors:', 'var points: Array=actors.map(func(a):return a.global_position)\n\tfor actor: Node in actors:')
source=source.replace('var refilled:=await fill(slots,expected)', '''var refilled: int=-1
    var initial: Vector2=location.position
    for test_i: int in 2:
        var visible:=0
        var static_ok:=0
        var active_ok:=0
        for point: Vector2 in points:
            if pop._source_visible(point):visible+=1
            if field.walkable(point):static_ok+=1
            if not field.is_safe(point) and field.walkable(point):active_ok+=1
        var status: Array=[]
        for s: Dictionary in slots:status.append([s.get("remaining"),s.get("spawn_failures",0),pop.pending_spawn_ids.has(s.slot_id),pop._parked.has(s.slot_id),s.get("patch523_spawn_hold","")])
        print("PLAY_BUDGET ",pop.probe_holds," ",pop._build_tokens," ",pop._spawn_tokens)
        print("PLAY_CHECK ",test_i," ",id," observer ",world.player.global_position-initial," camera ",world.player.camera.get_screen_center_position()-initial," visible ",visible," walkable ",static_ok," legal ",active_ok," active ",pop._zone_active(slots[0].region)," on_screen ",slots[0].region.get("respawn_on_screen")," rows ",status)
        if test_i>0:
            var offset_probe: Vector2=[Vector2.ZERO,Vector2.DOWN*880,Vector2.LEFT*1100,Vector2.RIGHT*1152][test_i]
            var another: Dictionary=field.nearest_clear_point(initial+offset_probe,12,func(p: Vector2)->bool:return not field.is_safe(p) and field.source_spawn_active(slots[0].region,p))
            if not another.get("ok",false) or not await world.prepare_map_point(another.position):continue
            move_to(another.position)
            await process_frame
        refilled=await fill(slots,expected)
        if refilled!=-1:
            print("PLAY_BUDGET ",pop.probe_holds," ",pop._build_tokens," ",pop._spawn_tokens)
            print("PLAY_REACHED ",test_i," ",world.player.global_position-initial," frames ",refilled)
            break'''.replace("    ","\t"))
source=source.replace("func fill(slots: Array, count: int)", "func fill(slots: Array, count: int, deadline: int=120000)").replace("previous-began<120000","previous-began<deadline").replace("refilled=await fill(slots,expected)","refilled=await fill(slots,expected,120000)")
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
    var registered: Dictionary=await drag_to_quick(name,0)
    print("PLAY_DRAG ",registered.get("error","")," ",registered.get("ok",false)," ",registered.get("slot",-1)," ",registered.get("message","")," ",hud.active_section," ",hud.original_inventory_is_open())
    if not registered.get("ok",false):
        w._on_quickslot_assignment_requested(hud.quickslot_index(0),"item",key)
        print("PLAY_DIRECT ",str(w.quickslots[hud.quickslot_index(6)]).length()," ",hud.message_label.text)
        check(false,"actual drag failed even if direct call succeeds")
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
    quick=quick.replace('w.quickslots[slot] = {}','print("PLAY_BEFORE ",slot," ",not w.quickslots[slot].is_empty()," ",not hud.original_quickslot_hit_at(quick.get_global_transform_with_canvas() * (quick.size * 0.5)).is_empty())')
    probe(quick,"current_scroll","QUICKSLOT_BAG_PARITY_RESULT")
    return all(results)


for key in ['base','final']:
    stage(key)
    if key=='base':
        results["first_slot"]=scroll_test()
    f=stages[key]/'scripts/maps/field_population.gd'
    raw=f.read_text()
    s=raw.replace('func _spawn_slot(slot:', '''var probe_holds: Dictionary={}
func probe_attempt(slot: Dictionary, reason: String) -> void:
    if int(slot.region.get("source_territory_id",-1))==258882:
        probe_holds[reason]=int(probe_holds.get(reason,0))+1
func _spawn_slot(slot:'''.replace("    ","\t"))
    for before,label in [('FRAME_HITCH.count("spawn.rate_capped")','build_cap'),('slot.search_failed = true','position'),('slot.remaining=3.0','visible'),('slot.monster = monster','admitted')]:
        pos=s.find('\n\t\t'+before,s.index('func _spawn_slot(slot:'))
        if pos<0:pos=s.find('\n\t'+before,s.index('func _spawn_slot(slot:'))
        if pos<0:continue
        pos+=1
        indent=s[pos:s.index(before,pos)]
        s=s[:pos]+indent+'probe_attempt(slot,"'+label+'")\n'+s[pos:]
    f.write_text(s)
    (stages[key]/"tests/site_check.gd").write_text(source)
    attempt(key,"site_check","HUNT_LIVE_RESULT",["--live-hunt"])
print("PLAY final",results,flush=True)
assert all(results.values())
