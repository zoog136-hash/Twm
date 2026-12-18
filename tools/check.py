import subprocess, os, sys, json, hashlib, traceback, shutil
from pathlib import Path
from replay_523 import stage, engine, stages, work, temp, pack, pinned, launch, cli
pinned['base']='af9edfb06b23f864bfa20a735cba6d40760d2637'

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
    trace=[line for line in lines if line.startswith(('PLAY_DEAL ','PLAY_SAVED ','PLAY_OUTCOME '))]
    print('PLAY digest',tag,name,len(trace),hashlib.sha256(str(trace).encode()).hexdigest())
    for line in lines:
        if line.startswith(marker) and 'skip_reason' not in line:
            good=True
            if marker.startswith("AUTO_HUNT_PROFILE"):
                import json as js
                report=js.loads(line.split(" ",1)[1]).get("report",{})
                print("PLAY hunt",tag,str(report)[:720],list(report.keys()),flush=True)
        if line.startswith((marker,'PLAY_CARD ','PLAY_SETTLED ','PLAY_OPEN ','PLAY_SAVED ','ERROR:','SCRIPT ERROR')) or '_FAIL' in line:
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
    src=src.replace("await tap(open_point)","await open_probe(open_point)").replace('await tap(window_point(window,"Nd_ButtonSet/Btn_Open"))','await open_probe(window_point(window,"Nd_ButtonSet/Btn_Open"))')
    src+="""
func open_probe(at: Vector2) -> void:
    touch(at,true)
    await process_frame
    var at55:=Time.get_ticks_usec()
    touch(at,false)
    var release55:=Time.get_ticks_usec()-at55
    await process_frame
    print("PLAY_OPEN ",label_1781," ",release55," ",Time.get_ticks_usec()-at55)
    await frames(5)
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
        if k.begins_with("ui.window_") or k in ["card.ticket_reveal_setup","card.skill_reveal_setup","card.ticket_hud_publish"]:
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

stage("base")
edits=[["func _fill(root: Node2D, out: Dictionary) -> Dictionary:","# Keep the same ordered bindings and full projection chains. All lookups for\n# one result (including its reel and outline) start at that authored cell.\n# Do not retain node references or share a page between deals.\nvar _cell_bindings: Dictionary={}\n\nfunc _index_cells(out: Dictionary, node: String) -> void:\n\t_cell_bindings.clear()\n\tif out.size()<2 or page_cells().size()<2:return\n\tvar prefix: String=\"/\"+node+\"/Card_\"\n\tfor path: String in out:\n\t\tvar start: int=path.find(prefix)\n\t\tif start<0:continue\n\t\tvar end: int=path.find(\"/\",start+prefix.length())\n\t\tvar cell: String=path.substr(start+1) if end<0 else path.substr(start+1,end-start-1)\n\t\tif not _cell_bindings.has(cell):_cell_bindings[cell]={}\n\t\t_cell_bindings[cell][path]=out[path]\n\nfunc _fill(root: Node2D, out: Dictionary) -> Dictionary:"],["\tvar pictures: int=0","\t_index_cells(out,node)\n\tvar pictures: int=0"],["\t\tshown+=1","\t\tvar bindings: Dictionary=_cell_bindings.get(cell,out)\n\t\tshown+=1"],["GradeFx.project(self,root,out,cell)","GradeFx.project(self,root,bindings,cell)"],["_show_skill_face(root,out,cell,card,false)","_show_skill_face(root,bindings,cell,card,false)"],["GradeFx.prepare_face(self,root,out,cell,card,is_opened(result_index))","GradeFx.prepare_face(self,root,bindings,cell,card,is_opened(result_index))"],["_reveal(root,out,cell,card)","_reveal(root,bindings,cell,card)"],["_show_back(root,out,cell,str(card.get(\"category\",category)))","_show_back(root,bindings,cell,str(card.get(\"category\",category)))"],["\tvar nested: Node2D=GradeFx.project(self,_scene,_out,cell)\n\tif not is_instance_valid(nested):return {\"lit\":false}\n\tvar scene: Node2D=_scene\n\tvar out: Dictionary=_out","\tvar out: Dictionary=_cell_bindings.get(cell,_out)\n\tvar nested: Node2D=GradeFx.project(self,_scene,out,cell)\n\tif not is_instance_valid(nested):return {\"lit\":false}\n\tvar scene: Node2D=_scene"],["\t\t\tvar settled: Callable = _settle_face","\t\t\tvar bindings: Dictionary=_cell_bindings.get(cell,_out)\n\t\t\tvar settled: Callable = _settle_face"],["_play_card_effect(reveal_effect, _scene, _out, cell","_play_card_effect(reveal_effect, _scene, bindings, cell"],["GradeFx.start_reel(self,_scene,_out,cell)","GradeFx.start_reel(self,_scene,bindings,cell)"],["_reveal(_scene,_out,cell,card)","_reveal(_scene,_cell_bindings.get(cell,_out),cell,card)"],["\t_pending_faces.clear()\n\tsuper.close()","\t_pending_faces.clear()\n\t_cell_bindings.clear()\n\tsuper.close()"]]
def modify(key):
    path=stages[key]/'scripts/ui/original_ui/source_main_card_gacha_window.gd'
    code=path.read_text()
    assert Path('scripts/ui/original_ui/source_main_card_gacha_window.gd').read_text()==code
    for a,b in edits:
        assert a in code
        code=code.replace(a,b,1)
    path.write_text(code)
    print('PLAY TRIAL_SHA',subprocess.check_output(['git','hash-object',path],text=True).strip())
pinned['trial']=pinned['base']
stage("trial")
modify("trial")
for key in ("base","trial"):
    assert measure(key)
for name,order in [('second',('trial','base')),('third',('base','trial'))]:
    for key in order:assert test(key,"ticket_1781","GACHA_SHORTCUT_RESULT",["--retry-pack","--native-retry","--quick"],name)
assert test("trial","card_gacha_fusion_shortcut_main_test","GACHA_SHORTCUT_RESULT",["--retry-pack","--native-retry","--block-retry","--detail"],'failure')
