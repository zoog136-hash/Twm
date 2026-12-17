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
        if line.startswith((marker,'AUTO_ROUTE_BENCH ','PLAY_','BODY_','SCENE_','ERROR:','SCRIPT ERROR')) or '_FAIL' in line:
            print('PLAY',tag,name,line[:1070],flush=True)
    print('PLAY result',tag,name,good,ok,flush=True)
    return good and ok


def measure(key):
    root=stages[key]
    src=Path('tests/card_gacha_fusion_shortcut_main_test.gd').read_text()
    src=src.replace('await frames(20)\n\tworld.hud.card_fusion_requested','await frames(20)\n\tseed(1781)\n\tworld.hud.card_fusion_requested')
    src=src.replace('else:await tap(point)','else:await tap_probe(point,category+"-1")').replace('await tap(again)\n\t\t\tawait tap(again)','await tap_probe(again,category+"-2")\n\t\t\tawait tap(again)').replace('await tap(again)\n\t\tawait frames(12)','await tap_probe(again,category+"-3")\n\t\tawait frames(12)')
    src=src.replace('seed(1781)','seed(1781)\n\tCASH.rng.seed=1783\n\tworld.source_shop.inventory_tickets.random.seed=1781\n\tprobe_world=world')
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
    var state: Dictionary=probe_world.hud.character_state
    var check_state: Array=[probe_world.card_collections.totals,probe_world.card_collections._completed]
    for field: String in ["str","dex","max_hp","max_mp","attack","defense","level","inventory_weight","carried_points","gold","card_collection_bonuses"]:check_state.append(state.get(field))
    print("PLAY_OUTCOME ",label_1781," ",JSON.stringify(check_state).sha256_text().left(24))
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
    probe_world.hud.probe_refresh_calls=0\n    probe_world.hud.probe_refresh_us=0\n    touch(at,true)
    await process_frame
    spans.append(Time.get_ticks_usec()-t)
    t=Time.get_ticks_usec()
    touch(at,false)
    var up:=Time.get_ticks_usec()-t\n    var sync_calls:int=probe_world.hud.probe_refresh_calls\n    var sync_us:int=probe_world.hud.probe_refresh_us
    var stats: Dictionary=PROBE._details.duplicate(true)
    var first:=0
    for ix: int in 6:
        await process_frame
        var live: RefCounted=probe_world.hud.original_main_ui_controller.feature_window("card_gacha_result")
        if first==0 and live!=null and live.is_open() and live._scene.is_visible_in_tree():first=Time.get_ticks_usec()-began_1781
        spans.append(Time.get_ticks_usec()-t)
        t=Time.get_ticks_usec()
        if ix==0 and not stats.has("card.ticket_reveal_setup") and not stats.has("ui.window_configure"):stats=PROBE._details.duplicate(true)
    print("PLAY_REFRESH ",label," ",sync_calls," ",sync_us," ",probe_world.hud.probe_refresh_calls," ",probe_world.hud.probe_refresh_us)\n    print("PLAY_RELEASE ",label," ",up," ",Engine.max_fps," ",first)
    var summary: Dictionary={}
    for k: String in stats:
        if k.begins_with("ui.window_") or k.begins_with("ui.step_") or k.begins_with("card.ticket_") or k.begins_with("cash.") or k.begins_with("card.skill_") or k in ["ui.scene_record_read","ui.scene_scope","hud.publish_stats"]:
            summary[k.get_slice(".",1)]=stats[k].slice(0,2)
    print("PLAY_PHASE ",label," ",JSON.stringify(summary))
    var view: RefCounted=probe_world.hud.original_main_ui_controller.feature_window("card_gacha_result")
    if view!=null and view.is_open():
        var ids: Array=[]
        for card: Dictionary in view.results:ids.append(str(card.get("id",card.get("name",""))))
        print("PLAY_DEAL ",label," ",ids.size()," ",str(ids).sha256_text().left(16)," ",probe_world.source_shop.inventory_tickets.random.state," ",CASH.rng.state)
    print("PLAY_CARD ",label," ",spans," ",JSON.stringify(summary))
""".replace("    ","\t")
    (root/'tests/ticket_1781.gd').write_text(src)
    box=src[:src.index('\tvar only:=')]+"""\tawait commercial(world)\n"""+src[src.index('\tworld.queue_free()'):]+'\nfunc commercial(world: Node) -> void:\n'+"\tvar class_id: int=CASH.current_class(world)\n\tvar pack_name: String=\"\"\n\tfor record: Dictionary in world.catalog_db.get(\"아이템\",[]):\n\t\tif record.get(\"source\")!=CASH.TAG: continue\n\t\tvar spec: Dictionary=CASH.definition(int(record.get(\"source_item_class_id\",0)))\n\t\tif spec.get(\"kind\")!=\"gotcha\":continue\n\t\tif spec.entries.all(func(entry: Dictionary) -> bool:\n\t\t\treturn CASH.skill_draw_allows_class(DEF.row(\"BuffCard\",int(entry.get(\"spell_card_id\",0))),class_id)):\n\t\t\tpack_name=str(record.name)\n\t\t\tvar rolls: int=0\n\t\t\tfor draw: Dictionary in spec.draws:rolls+=int(draw.count)\n\t\t\tif rolls>10:break\n\tif not check(not pack_name.is_empty(),\"source skill draw package for current class\"):return\n\tvar hud: Node=world.hud\n\tvar ctl: Node=hud.original_main_ui_controller\n\tvar id:=int(world._find_catalog_item_record(pack_name).source_item_class_id)\n\tworld.inventory[pack_name]=2\n\tvar diamond:=int(world.inventory.get(\"다이아\",0))\n\tfor index in 2:\n\t\tvar before:=grants(world,WINDOW.SKILL_CATEGORY)\n\t\tworld._update_hud()\n\t\thud.refresh_inventory(world.inventory)\n\t\tif not hud.original_inventory_is_open():\n\t\t\tvar menu: Node=ctl._menu_scene.source_nodes[preload(\"res://scripts/ui/original_ui/source_main_menu_bindings.gd\").INVENTORY]\n\t\t\tvar owner: Control=menu.get_meta(\"source_button\")._input_area\n\t\t\tawait tap(owner.get_global_transform_with_canvas()*(owner.size*0.5))\n\t\tawait frames(30)\n\t\tvar point: Vector2=await slot_point(hud,reference_of(world,pack_name))\n\t\tif not check(point.is_finite(),\"commercial skill box\"):return\n\t\tawait tap(point)\n\t\tawait tap_probe(point,\"box-\"+str(index+1))\n\t\tvar result: RefCounted=ctl.feature_window(\"card_gacha_result\")\n\t\tif not check(result!=null and result.is_open() and result.category==WINDOW.SKILL_CATEGORY,\"commercial results\"):return\n\t\tcheck(int(world.inventory.get(pack_name,0))==1-index,\"once\")\n\t\tif not result.page_open():await tap(window_point(result,\"Nd_ButtonSet/Btn_Open\"))\n\t\tcheck(await observed_settle(result),\"visible faces\")\n\t\tcheck(before!=grants(world,WINDOW.SKILL_CATEGORY) and int(world.inventory.get(\"다이아\",0))==diamond,\"awards\")\n\t\tprint(\"PLAY_COMMERCIAL \",id,\" \",index,\" \",result.results.size(),\" \",world.inventory.get(pack_name,0))\n\t\tawait tap(window_point(result,\"Nd_TopMenu/Btn_Close\"))\n\t\tawait frames(20)\n\tvar after:=grants(world,WINDOW.SKILL_CATEGORY)\n\tworld._load_game(true)\n\tcheck(not world.source_save_blocked and stock(world,pack_name,id)==0 and grants(world,WINDOW.SKILL_CATEGORY)==after,\"reload\")"+'\n'
    (root/'tests/paid_skill.gd').write_text(box)
    return test(key,"ticket_1781","GACHA_SHORTCUT_RESULT",["--retry-pack","--native-retry","--quick","--only=스킬"])




pinned["trial"]="7596d46fca3f72bbf2b8c21830f8f8e9b36d30e4"
for key in ["base","trial"]:stage(key)
def inject(project):
    # Instrument both stages identically. No change to UI flow.
    path=project/'scripts/ui/original_ui/sprite_scene.gd'
    data=path.read_text()
    a=data.index('func configure(')
    b=data.index('\nfunc ',a+4)
    sub=data[a:b]
    for marker,hook in [
        ('var tree: Dictionary={}','var art_phase: int=FRAME_HITCH.now() if _nested_build_depth==0 else 0'),
        ('source_pack=pack','if art_phase!=0:art_phase=FRAME_HITCH.detail_next("ui.window_read",art_phase)'),
        ('var root_node: Node2D=_build(tree.nodeTree)','if art_phase!=0:art_phase=FRAME_HITCH.detail_next("ui.window_check",art_phase)'),
        ('if root_node==null:','if art_phase!=0:art_phase=FRAME_HITCH.detail_next("ui.window_nodes",art_phase)'),
        ('return {"ok":true,"nodes":source_nodes.size()','if art_phase!=0:FRAME_HITCH.detail("ui.window_initial",art_phase)')]:
        assert sub.count('\n\t'+marker)==1,marker
        sub=sub.replace('\n\t'+marker,'\n\t'+hook+'\n\t'+marker)
    path.write_text(data[:a]+sub+data[b:])
    path=project/'scripts/ui/renewal_hud.gd'
    data=path.read_text()
    start=data.index("func refresh_inventory(items: Dictionary)")
    end=data.index("\nfunc ",start+3)
    sub=data[start:end].rstrip().replace('\tsuper.refresh_inventory(items)','\tvar probe_us:=Time.get_ticks_usec()\n\tprobe_refresh_calls+=1\n\tsuper.refresh_inventory(items)')+'\n\tprobe_refresh_us+=Time.get_ticks_usec()-probe_us\n'
    assert 'var probe_us' in sub
    path.write_text(data[:start]+'var probe_refresh_calls:=0\nvar probe_refresh_us:=0\n'+sub+data[end:])
    if project==stages["base"]:
        path=project/'scripts/ui/renewal_hud.gd'
        data=path.read_text()
        a=data.index('func present_skill_card_draw(')
        b=data.index('\nfunc ',a+4)
        sub=data[a:b].replace('\tvar cards: Array[Dictionary] = []','\tvar started := FRAME_HITCH.now()\n\t_present_skill_results(results,title)\n\tFRAME_HITCH.detail("card.skill_reveal_setup",started)\n\nfunc _present_skill_results(results: Array, title: String) -> void:\n\tvar cards: Array[Dictionary] = []',1)
        assert 'card.skill_reveal_setup' in sub
        path.write_text(data[:a]+sub+data[b:])
        path=project/'scripts/shop/source523_inventory_tickets.gd'
        data=path.read_text()
        marker='\t\tif runtime.world.hud.has_method("present_skill_card_draw"): runtime.world.hud.present_skill_card_draw(results,name)'
        assert data.count(marker)==2
        data=data.replace(marker,'\t\tmeasure=HITCH.now()\n'+marker+'\n\t\tHITCH.detail("card.ticket_reveal_setup",measure)',1)
        path.write_text(data)
for key in ["base","trial"]:inject(stages[key])
ok=[]
for key in ("base","trial"):
    ok.append(measure(key))
    ok.append(test(key,"paid_skill","GACHA_SHORTCUT_RESULT",[]))
for key in ("trial","base"):
    ok.append(test(key,"paid_skill","GACHA_SHORTCUT_RESULT",[],"cash_repeat"))

print("PAIR_JOB",ok,flush=True)
assert all(ok)
