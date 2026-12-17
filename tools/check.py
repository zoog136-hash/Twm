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

def inject(path,old,new):
    src=path.read_text()
    assert old in src,old
    path.write_text(src.replace(old,new,1))
def measure(key):
    root=stages[key]
    c=root/'scripts/ui/original_ui'
    h=root/'scripts/boot/frame_hitch_log.gd'
    inject(h,'static func detail(operation:', 'static var sample_1781: Dictionary={}\nstatic func detail(operation:')
    inject(h,'if not _details.has(operation):','if operation.begins_with("card.") or operation.begins_with("ui.") or operation.begins_with("hud."):\n\t\tvar r: Array=sample_1781.get_or_add(operation,[0,0])\n\t\tr[0]+=elapsed\n\t\tr[1]+=1\n\tif not _details.has(operation):')
    f=c/'sprite_scene.gd'
    inject(f,'var tree: Dictionary={}\n\tvar scope_key:','var a1781:=Time.get_ticks_usec()\n\tvar tree: Dictionary={}\n\tvar scope_key:')
    for i,(where,label) in enumerate([('if member in _project_ancestry','scope'),('_validate(tree.get','identity'),('if not problems.is_empty():','validate'),('var root_node: Node2D=_build','textures')]):
        inject(f,'\n\t'+where,'\n\tFRAME_HITCH.detail("ui.step_'+label+'",a1781)\n\ta1781=Time.get_ticks_usec()\n\t'+where)
    src=Path('tests/card_gacha_fusion_shortcut_main_test.gd').read_text()
    src=src.replace('await frames(20)\n\tworld.hud.card_fusion_requested','await frames(20)\n\tEngine.max_fps=0\n\tseed(1781)\n\tworld.hud.card_fusion_requested')
    src=src.replace('else:await tap(point)','else:await tap_probe(point,category+"-1")').replace('await tap(again)\n\t\t\tawait tap(again)','await tap_probe(again,category+"-2")\n\t\t\tawait tap(again)').replace('await tap(again)\n\t\tawait frames(12)','await tap_probe(again,category+"-3")\n\t\tawait frames(12)')
    src=src.replace('seed(1781)','seed(1781)\n\tworld.source_shop.inventory_tickets.random.seed=1781\n\tprobe_world=world')
    src=src.replace('print("BAG_LAST "', 'print("PLAY_SAVED ",category," ",world.source_shop.inventory_tickets.random.state," ",int(world.inventory.get("다이아",0))-diamond)\n\t\tprint("BAG_LAST "')
    src+="""
var probe_world: Node
const PROBE=preload("res://scripts/boot/frame_hitch_log.gd")
func tap_probe(at: Vector2, label: String) -> void:
    PROBE.sample_1781.clear()
    var t:=Time.get_ticks_usec()
    var spans: Array=[]
    touch(at,true)
    await process_frame
    spans.append(Time.get_ticks_usec()-t)
    t=Time.get_ticks_usec()
    touch(at,false)
    for ix: int in 6:
        await process_frame
        spans.append(Time.get_ticks_usec()-t)
        t=Time.get_ticks_usec()
    var summary: Dictionary={}
    for k: String in PROBE.sample_1781:
        if k.begins_with("ui.window_") or k.begins_with("ui.step_") or k.begins_with("card.ticket_") or k in ["ui.scene_record_read","ui.scene_scope","hud.publish_stats"]:
            summary[k.get_slice(".",1)]=PROBE.sample_1781[k]
    var view: RefCounted=probe_world.hud.original_main_ui_controller.feature_window("card_gacha_result")
    if view!=null and view.is_open():
        var ids: Array=[]
        for card: Dictionary in view.results:ids.append(str(card.get("id",card.get("name",""))))
        print("PLAY_DEAL ",label," ",ids.size()," ",str(ids).sha256_text().left(16)," ",probe_world.source_shop.inventory_tickets.random.state)
    print("PLAY_CARD ",label," ",spans," ",JSON.stringify(summary))
""".replace("    ","\t")
    (root/'tests/ticket_1781.gd').write_text(src)
    return test(key,"ticket_1781","GACHA_SHORTCUT_RESULT",["--retry-pack","--native-retry","--quick"])

pinned["playback"]="b74721b6efab94f733bb9f6ed9bb8b2b0f0b904c"
results={}
for key in ["base","playback"]:
    stage(key)
    if key=="playback":
        results["timeline"]=test(key,"source_ui_timeline_selection_test","SOURCE_UI_TIMELINE_SELECTION_RESULT",[])
        results["ticket"]=test(key,"source523_ticket_hud_publish_test","SOURCE523_TICKET_HUD_PUBLISH_RESULT",[])
        results["retained"]=test(key,"card_gacha_fusion_shortcut_main_test","GACHA_SHORTCUT_RESULT",["--retry-pack","--native-retry","--quick","--block-retry"])
    results[key]=measure(key)
print("PLAY final",results,flush=True)
assert all(results.values())
