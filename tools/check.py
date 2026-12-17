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
    src+="""
var probe_world: Node
const PROBE=preload("res://scripts/boot/frame_hitch_log.gd")
func tap_probe(at: Vector2, label: String) -> void:
    PROBE._details.clear()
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
    for prefix: String in ["p.","q.","hud."]:
        var detail: Dictionary={}
        for k: String in stats:
            if k.begins_with(prefix):detail[k]=stats[k].slice(0,2)
        print("PLAY_HUD ",label," ",JSON.stringify(detail))
    var view: RefCounted=probe_world.hud.original_main_ui_controller.feature_window("card_gacha_result")
    if view!=null and view.is_open():
        var ids: Array=[]
        for card: Dictionary in view.results:ids.append(str(card.get("id",card.get("name",""))))
        print("PLAY_DEAL ",label," ",ids.size()," ",str(ids).sha256_text().left(16)," ",probe_world.source_shop.inventory_tickets.random.state)
    print("PLAY_CARD ",label," ",spans," ",JSON.stringify(summary))
""".replace("    ","\t")
    (root/'tests/ticket_1781.gd').write_text(src)
    return test(key,"ticket_1781","GACHA_SHORTCUT_RESULT",["--retry-pack","--native-retry","--quick"])


def trace(key):
    import re
    root=stages[key]
    world=root/"scripts/world.gd"
    src=world.read_text()
    for name in ["_inventory_weight_units","_refresh_speed_modifiers","_character_stats_snapshot","_all_equipped_records","_effective_max_hp","_effective_max_mp","_effective_attack","_effective_defense","_equipment_record_for_stats","_effective_attribute_uncached","_catalog_stat_sum_uncached","_equipment_inven_sum_uncached","_refresh_equipment_effects","_sync_item_instances","_equipped_items_snapshot","_inventory_encumbrance_multiplier","_effective_ac","_mastery_actual_weapon_type_uncached","_equipped_numeric_sum","_verified_catalog_record_uncached"]:
        found=re.search(r'\nfunc '+name+r'\(([^)]*)\) -> (.+?):\n',src)
        if not found:continue
        args=','.join(a.strip().split(':')[0] for a in found[1].split(','))
        head=found[0]
        measured='\tvar mt0:=Time.get_ticks_usec()\n\t'+('var outv: '+found[2]+'=' if found[2]!='void' else '')+'probed'+name+'('+args+')\n\tFRAME_HITCH.detail("q.'+name[1:]+'",mt0)\n'+('\treturn outv\n' if found[2]!='void' else '')
        src=src.replace(head,head+measured+head.replace('func _','func probed_'),1)
    start=src.index("func _publish_player_hud(")
    end=src.index('func _card_collection_state_hash',start)
    block=src[start:end]
    block=block.replace('\t_stat_memo_begin()', '\tvar tick1781:=Time.get_ticks_usec()\n\t_stat_memo_begin()')
    for line,label in [("var display_max_hp:","speed"),("hud.update_player(","maxima"),("var character_state:","quick"),("character_state[\"class_index\"]","snapshot"),("_stat_memo_end()","extras")]:
        assert '\n\t'+line in block
        block=block.replace('\n\t'+line,'\n\ttick1781=FRAME_HITCH.detail_next("p.'+label+'",tick1781)\n\t'+line,1)
    src=src[:start]+block+src[end:]
    world.write_text(src)
    return measure(key)
stage("base")
assert trace('base')
