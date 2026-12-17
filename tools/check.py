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
    ok,lines=launch(name,root,((["--fixed-fps","60"] if case=="benchmark_ui_cold_open" else [])+cli(case)+args),work/('session-'+tag+'-'+name))
    transcript[name]=lines
    good=False
    if not ok:print("PLAY exit",case,[s[:210] for s in lines if "ERROR" in s][:5],flush=True)
    for line in lines:
        if line.startswith(marker) and 'skip_reason' not in line:
            good=True
            if marker.startswith("AUTO_HUNT_PROFILE"):
                import json as js
                report=js.loads(line.split(" ",1)[1]).get("report",{})
                print("PLAY hunt",tag,str(report)[:720],list(report.keys()),flush=True)
        if line.startswith((marker,'UI_COLD','AUTO_ROUTE_BENCH ','PLAY_','BODY_','SCENE_','ERROR:','SCRIPT ERROR')) or '_FAIL' in line:
            print('PLAY',tag,name,line[:950],flush=True)
    print('PLAY result',tag,name,good,ok,flush=True)
    return good and ok


stage("base")
project=stages["base"]
def replace(raw,a,b):
    assert raw.count(a)==1,a
    return raw.replace(a,b)
path=project/"scripts/ui/original_ui/source_pack.gd"
data=path.read_text()
a=data.index('func texture(reference:')
b=data.index('func _page(',a)
c=data.index('func _read_verified_page(',b)
prefix='''
static var p47: Dictionary={}
static var p47_frames: Dictionary={}
static var p47_members: Dictionary={}
static var p47_outer: Dictionary={}
static var p47_depth: int=0
static var p47_on: bool=false
static func p47_begin() -> void:
	p47.clear()
	p47_frames.clear()
	p47_members.clear()
	p47_outer.clear()
	p47_depth=0
	p47_on=true
static func p47_add(k: String, n:int=1) -> void:
	p47[k]=int(p47.get(k,0))+n

func texture(reference: Dictionary, cocos_pixels: bool=false) -> Texture2D:
	if not p47_on:return _trace_texture(reference,cocos_pixels)
	var t47:=Time.get_ticks_usec()
	var tx:=_trace_texture(reference,cocos_pixels)
	p47_add("tex_us",Time.get_ticks_usec()-t47)
	if p47_depth>0:p47_add("tx_build_us",Time.get_ticks_usec()-t47)
	p47_add("requests")
	if tx!=null:
		var key:=str(reference.get("plistFile",""))+":"+str(reference.get("path",""))+":"+str(cocos_pixels)
		if not p47_frames.has(key):p47_frames[key]=[reference.duplicate(),cocos_pixels]
	else:p47_add("null")
	return tx
'''
sub=data[a:b].replace('func texture(','func _trace_texture(')
sub=replace(sub,'if cached!=null:return cached','if cached!=null:\n\t\tif p47_on:p47_add("tex_local")\n\t\treturn cached')
sub=replace(sub,'\t\t\treturn shared','\t\t\tif p47_on:p47_add("tex_shared")\n\t\t\treturn shared')
sub=replace(sub,'\t\t\tvar decoded: Dictionary=PIXELS.decode','\t\t\tvar crop47:=Time.get_ticks_usec()\n\t\t\tvar decoded: Dictionary=PIXELS.decode')
sub=replace(sub,'\t\t\tif not str(decoded.get','\t\t\tif p47_on:p47_add("crop_us",Time.get_ticks_usec()-crop47)\n\t\t\tif not str(decoded.get')
sub=replace(sub,'\tFRAME_HITCH.detail("ui.texture_new",upload_started)','\tif p47_on:\n\t\tp47_add("upload_us",Time.get_ticks_usec()-upload_started)\n\t\tp47_add("upload_n")\n\tFRAME_HITCH.detail("ui.texture_new",upload_started)')
page=data[b:c]
page=replace(page,'\t\treturn _pages[member]','\t\tif p47_on:p47_add("page_local")\n\t\treturn _pages[member]')
page=replace(page,'\t\t\treturn shared','\t\t\tif p47_on:p47_add("page_shared")\n\t\t\treturn shared')
page=replace(page,'\tFRAME_HITCH.detail("ui.page_verified_decode",started)','\tif p47_on:\n\t\tp47_add("decode_us",Time.get_ticks_usec()-started)\n\t\tp47_add("decode_n")\n\tFRAME_HITCH.detail("ui.page_verified_decode",started)')
path.write_text(data[:a]+prefix+sub+page+data[c:])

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

    data=path.read_text()
    i=data.index('func configure(pack:')
    j=data.index('\nfunc ',i+4)
    sub=data[i:j]
    sub=replace(sub,'\tvar tree: Dictionary={}', '''	if TAP47.p47_on:TAP47.p47_members[member]=int(TAP47.p47_members.get(member,0))+1
	var tree: Dictionary={}''')
    sub=replace(sub,'\tvar root_node: Node2D=_build(tree.nodeTree)', '''	var t47:=Time.get_ticks_usec()
	if TAP47.p47_on:TAP47.p47_depth+=1
	var root_node: Node2D=_build(tree.nodeTree)
	if TAP47.p47_on:
		TAP47.p47_depth-=1
		if TAP47.p47_depth==0:TAP47.p47_outer[member]=int(TAP47.p47_outer.get(member,0))+Time.get_ticks_usec()-t47''')
    path.write_text(data[:i]+'const TAP47=preload("res://scripts/ui/original_ui/source_pack.gd")\n'+sub+data[j:])
inject(project)

bench=(work/'base-ref/tests/benchmark_ui_cold_open.gd').read_text()
(proj:=project/'tests/benchmark_ui_cold_open.gd').write_text(bench)
base_src=Path("tests/card_gacha_fusion_shortcut_main_test.gd").read_text()
extra=r'''
const TAP47=preload("res://scripts/ui/original_ui/source_pack.gd")
const PRE47=preload("res://scripts/ui/original_ui/source_window_prewarm.gd")
var profile47: String=OS.get_environment("RUNNER_TEMP")+"/t47"
var kind47: String="cold"
var prep47: Array=[]
var prior47: int=0
func gap47() -> void:
	var t:=Time.get_ticks_usec()
	prep47.append(t-prior47)
	prior47=t
func prep_ticket47(world:Node, ticket:int) -> void:
	var members: Array[String]=[]
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--prewarm="):members.assign(arg.trim_prefix("--prewarm=").split(",",false))
		if arg.begins_with("--probe="):kind47=arg.trim_prefix("--probe=")
	if kind47=="cold":
		check(world._save_game(true)==OK,"baseline fixture")
		check(DirAccess.copy_absolute(ProjectSettings.globalize_path(world.save_path()),profile47+".sav")==OK,"same save")
	else:check(DirAccess.copy_absolute(profile47+".sav",ProjectSettings.globalize_path(world.save_path()))==OK,"restore fixture")
	print("PLAY_PROFILE ",kind47," ",ticket," ",FileAccess.get_sha256(world.save_path()).left(16))
	world._load_game(true)
	await frames(20)
	var pack:RefCounted=world.hud.original_main_ui_controller.get("_pack")
	probe_world=world
	world.source_shop.inventory_tickets.random.seed=1781
	seed(1781)
	TAP47.p47_begin()
	var t0:=Time.get_ticks_usec()
	prior47=t0
	process_frame.connect(gap47)
	var started:=false
	var calls:=0
	var missed:=0
	var worst:=0
	var frames_waited:=0
	if not members.is_empty():
		started=PRE47.warm(pack,members)
		while PRE47.running() and frames_waited<3000:
			await process_frame
			frames_waited+=1
	if kind47=="exact":
		var handle:=FileAccess.open(profile47+".bin",FileAccess.READ)
		var refs:Array=handle.get_var()
		handle.close()
		var slice:=Time.get_ticks_usec()
		for pair:Array in refs:
			var item_start:=Time.get_ticks_usec()
			if pack.texture(pair[0],pair[1])==null:missed+=1
			worst=maxi(worst,Time.get_ticks_usec()-item_start)
			calls+=1
			if Time.get_ticks_usec()-slice>=3000:
				await process_frame
				slice=Time.get_ticks_usec()
	var total:=Time.get_ticks_usec()-t0
	TAP47.p47_on=false
	await frames(60)
	process_frame.disconnect(gap47)
	prep47.sort()
	print("PLAY_PREP ",kind47," ",JSON.stringify({"total_us":total,"warm":started,"frames_waited":frames_waited,"warm_stats":PRE47.last_run,"replay":calls,"miss":missed,"worst_call":worst,"count":prep47.size(),"peak":prep47[-1],"p95":prep47[ceili(.95*prep47.size())-1],"gt50":prep47.filter(func(a):return a>50000).size(),"trace":TAP47.p47}))
'''
def make_touch():
    src=base_src
    assert 'only in' in src
    src=replace(src,'\t\tawait exercise(world,key,category)','\t\tawait prep_ticket47(world,int(world._find_catalog_item_record(key).source_item_class_id))\n\t\tawait exercise(world,key,category)')
    src=replace(src,'else:await tap(point)','else:await tap_probe(point,category+"-1")')
    src=replace(src,'await tap(again)\n\t\t\tawait tap(again)','await tap_probe(again,category+"-2")\n\t\t\tawait tap(again)')
    src=replace(src,'await tap(again)\n\t\tawait frames(12)','await tap_probe(again,category+"-3")\n\t\tawait frames(12)')
    src=src.replace('await settled(window)','await observed_settle(window)')
    src=replace(src,'\tworld.queue_free()',r'''	if kind47=="secondcold":
		var scoped:Dictionary={}
		for id: int in [91924,65212,89694,89714,89724]:
			var offer:Dictionary=world.source_shop.catalog.market_offer(id)
			if offer.is_empty():continue
			var goods:Dictionary=world.source_shop._products(offer,1)
			var items:Array=[]
			for key:Variant in goods.get("source_items",{}):
				var item_def:Dictionary=CASH.definition(int(key))
				items.append([key,item_def.get("kind","other")])
			scoped[id]=items.slice(0,4)
		print("PLAY_SKILL_GOODS ",JSON.stringify(scoped))
	world.queue_free()''')
    src+=extra
    src+="\nvar label_1781: String\nvar stamp_1781: int\nvar began_1781: int\nvar samples_1781: Array=[]\nfunc observe_frame() -> void:\n\tvar instant:=Time.get_ticks_usec()\n\tsamples_1781.append(instant-stamp_1781)\n\tstamp_1781=instant\nfunc observed_settle(window: RefCounted) -> bool:\n\tvar settled_ok:=await settled(window)\n\tif process_frame.is_connected(observe_frame):process_frame.disconnect(observe_frame)\n\tvar elapsed:=Time.get_ticks_usec()-began_1781\n\tvar visible: bool=window.is_open() and window._scene.is_visible_in_tree() and window.page_open() and window._pending_faces.is_empty()\n\tvar n:=samples_1781.size()\n\tif n>0:\n\t\tsamples_1781.sort()\n\t\tprint(\"PLAY_SETTLED \",label_1781,\" \",JSON.stringify({\"visible\":visible,\"done\":settled_ok,\"duration\":elapsed,\"n\":n,\"p95\":samples_1781[ceili(n*0.95)-1],\"max\":samples_1781[-1],\"gt16\":samples_1781.filter(func(a):return a>16000).size(),\"gt50\":samples_1781.filter(func(a):return a>50000).size()}))\n\tvar state: Dictionary=probe_world.hud.character_state\n\tvar check_state: Array=[probe_world.card_collections.totals,probe_world.card_collections._completed]\n\tfor field: String in [\"str\",\"dex\",\"max_hp\",\"max_mp\",\"attack\",\"defense\",\"level\",\"inventory_weight\",\"carried_points\",\"gold\",\"card_collection_bonuses\"]:check_state.append(state.get(field))\n\tprint(\"PLAY_OUTCOME \",label_1781,\" \",JSON.stringify(check_state).sha256_text().left(24))\n\treturn settled_ok and visible\n\nvar probe_world: Node\nconst PROBE=preload(\"res://scripts/boot/frame_hitch_log.gd\")\nfunc tap_probe(at: Vector2, label: String) -> void:\n\tPROBE._details.clear()\n\tsamples_1781.clear()\n\tstamp_1781=Time.get_ticks_usec()\n\tbegan_1781=stamp_1781\n\tlabel_1781=label\n\tprocess_frame.connect(observe_frame)\n\tvar t:=Time.get_ticks_usec()\n\tvar spans: Array=[]\n\ttouch(at,true)\n\tawait process_frame\n\tspans.append(Time.get_ticks_usec()-t)\n\tt=Time.get_ticks_usec()\n\ttouch(at,false)\n\tvar up:=Time.get_ticks_usec()-t\n\tvar stats: Dictionary=PROBE._details.duplicate(true)\n\tvar first:=0\n\tfor ix: int in 6:\n\t\tawait process_frame\n\t\tvar live: RefCounted=probe_world.hud.original_main_ui_controller.feature_window(\"card_gacha_result\")\n\t\tif first==0 and live!=null and live.is_open() and live._scene.is_visible_in_tree():first=Time.get_ticks_usec()-began_1781\n\t\tspans.append(Time.get_ticks_usec()-t)\n\t\tt=Time.get_ticks_usec()\n\t\tif ix==0 and not stats.has(\"card.ticket_reveal_setup\") and not stats.has(\"ui.window_configure\"):stats=PROBE._details.duplicate(true)\n\tprint(\"PLAY_RELEASE \",label,\" \",up,\" \",Engine.max_fps,\" \",first)\n\tvar summary: Dictionary={}\n\tfor k: String in stats:\n\t\tif k.begins_with(\"ui.window_\") or k.begins_with(\"ui.step_\") or k.begins_with(\"card.ticket_\") or k in [\"ui.scene_record_read\",\"ui.scene_scope\",\"hud.publish_stats\"]:\n\t\t\tsummary[k.get_slice(\".\",1)]=stats[k].slice(0,2)\n\tprint(\"PLAY_PHASE \",label,\" \",JSON.stringify(summary))\n\tvar view: RefCounted=probe_world.hud.original_main_ui_controller.feature_window(\"card_gacha_result\")\n\tif view!=null and view.is_open():\n\t\tvar ids: Array=[]\n\t\tfor card: Dictionary in view.results:ids.append(str(card.get(\"id\",card.get(\"name\",\"\"))))\n\t\tprint(\"PLAY_DEAL \",label,\" \",ids.size(),\" \",str(ids).sha256_text().left(16),\" \",probe_world.source_shop.inventory_tickets.random.state)\n\tprint(\"PLAY_CARD \",label,\" \",spans,\" \",JSON.stringify(summary))\n"
    src=replace(src,'\ttouch(at,false)','\tTAP47.p47_begin()\n\ttouch(at,false)')
    src=replace(src,'\tvar stats: Dictionary=PROBE._details.duplicate(true)','\tTAP47.p47_on=false\n\tvar stats: Dictionary=PROBE._details.duplicate(true)')
    src=replace(src,'\tprint("PLAY_RELEASE "',r'''	print("PLAY_ACCESS ",kind47," ",label," ",JSON.stringify(TAP47.p47)," ",TAP47.p47_frames.size()," ",stats.get("ui.page_verified_decode")," ",stats.get("ui.texture_new"))
	if label.ends_with("-1"):
		print("PLAY_MEM ",kind47," ",JSON.stringify(TAP47.p47_members))
		print("PLAY_BUILD ",kind47," ",JSON.stringify(TAP47.p47_outer))
		if kind47=="cold":
			var f:=FileAccess.open(profile47+".bin",FileAccess.WRITE)
			f.store_var(TAP47.p47_frames.values())
			f.close()
	print("PLAY_RELEASE "''')
    (project/'tests/touch47.gd').write_text(src)
make_touch()

transcript={}
args=['--only=변신','--retry-pack','--native-retry','--quick']
result=[test('base','touch47','GACHA_SHORTCUT_RESULT',args+['--probe=cold'],'cold')]
def row(prefix):return next(x for x in transcript['cold'] if x.startswith(prefix))
ticket=row('PLAY_PROFILE ').split()[2]
members=list(json.loads(row('PLAY_MEM ').split(' ',2)[-1]))
assert members
for m in ['UI/BMShop/BM_Gacha.csb','UI/Change/Change_Fusion_Card.csb']:
    if m not in members:members.append(m)
arg='--prewarm='+','.join(members)
for probe in ['warm','exact','secondcold']:
    opts=args+['--probe='+probe]+([arg] if probe!='secondcold' else [])
    result.append(test('base','touch47','GACHA_SHORTCUT_RESULT',opts,probe))
for kind in ["direct","primed"]:
    opts=['--only=ticket','--ticket='+ticket,'--repeat=2','--bag=0']+([arg] if kind=="primed" else [])
    result.append(test('base','benchmark_ui_cold_open','UI_COLD_DONE',opts,kind))
print("PAIR_JOB results",result,flush=True)
assert all(result)
