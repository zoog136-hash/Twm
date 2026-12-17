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
            if marker.startswith("FEATURE_MENU_TOUCH"):
                print("PLAY menu",json.loads(line.split(" ",1)[1]).get("routes",{}),flush=True)
            if marker.startswith("AUTO_HUNT_PROFILE"):
                import json as js
                report=js.loads(line.split(" ",1)[1]).get("report",{})
                print("PLAY hunt",tag,str(report)[:720],list(report.keys()),flush=True)
        if line.startswith((marker,'AUTO_ROUTE_BENCH ','PLAY_','SHOP_LIST_BENCH ','BODY_','SCENE_','ERROR:','SCRIPT ERROR')) or '_FAIL' in line:
            print('PLAY',tag,name,line[:950],flush=True)
    print('PLAY result',tag,name,good,ok,flush=True)
    return good and ok
import re, zipfile,collections
try:
    data=json.loads(next(pack.rglob('original_ui.json')).read_bytes())
    for key in ['layout_sources','scenes']:
        names=[n for n in data.get(key,{}) if isinstance(n,str) and len(n)<140]
        print("PLAY index",key,len(names),[n for n in names if re.search(r'(WnB|Pad|Joystick|Set_Move|Dismantle|Schedule.*Report|Map_Tab_Dungeon|Move.*Setting|Control_Move)',str(n),re.I)][:32],flush=True)
    del data
    imgs=pack/'images/manifest.json'
    verified={r.get('asset_id') for r in json.loads(imgs.read_bytes()).get('assets',[]) if r.get('status')=='verified_original'} if imgs.is_file() else set()
    with zipfile.ZipFile(pack/'tables/source.zip') as z:
        tables=lambda name:json.loads(z.read('content/'+name+'.json'))['rows']
        items=tables("UIMapSpecialImageInfo")
        areas={r.get('SpecialImageInfoID') for r in tables("UIMapArea")}
        keys={r.get('AssetID') for r in items if r.get('ID') in areas}
        views=tables("AssetView")
        types={r.get("Id",r.get("ID",r.get("AssetTypeId"))):r.get("Path") for r in tables("AssetType")}
        rows=[r for r in views if r.get('AssetId') in keys]
        print("PLAY special",len(items),len(areas),len(keys),len(rows),len(keys&verified),len(verified),collections.Counter(types.get(r.get("AssetTypeId"),r.get("AssetTypeId")) for r in rows).most_common(6),list(items[0]),flush=True)
        for name,pattern in [('map','wnb|worldmap|flatmap|map.*black|black.*map|map.*white|map.*dungeon|map.*mono'),('pad','virtualpad|padmove|joystick|movepad|padposition|controlpad|pad_move|pad_setting')]:
            pool=[r for r in views if re.search(pattern,str(r.get("FilePath","")),re.I)]
            print("PLAY assets",name,len(pool),[(r["AssetId"],r["FilePath"],r["AssetId"] in verified) for r in pool][:14],flush=True)
        for name in ('UITextData_Korean','SystemMessage_Korean'):
            if 'content/'+name+'.json' not in z.namelist():continue
            rows=[str(r.get('ID',r.get('Id'))) for r in tables(name) if re.search('버추얼 패드|가상 패드|패드 위치|평면맵|가상패드|버추얼패드',str(r))]
            print("PLAY labels",name,len(rows),rows[:28],flush=True)
except Exception:traceback.print_exc()

pinned["floor"]="114511bbdf63cca89e825c9c331a7d2c453b0c74"
results={}
def attempt(tag,case,marker,args=None):
    try:results[case]=test(tag,case,marker,args)
    except Exception:
        traceback.print_exc()
        results[case]=False
stage("body")
raw=Path("tests/merchant_cart_weight_main_test.gd").read_text()
assert raw.count('await _tap(root.get_canvas_transform()*(at+Vector2(0,-28)))')==1
(stages['body']/'tests/body_edge.gd').write_text(raw.replace('await _tap(root.get_canvas_transform()*(at+Vector2(0,-28)))',"var group: Node=w._aden_play_controller()._town_npc_bodies\n\tif not check(is_instance_valid(group),\"live town rendering\"):return\n\tgroup.set_npc_names_visible(false)\n\tfor i:int in 480:\n\t\tif group.bodies.has(str(npc.id)):break\n\t\tawait process_frame\n\tprint(\"PLAY_BODY_READY \",group.metrics())\n\tif not check(group.bodies.has(str(npc.id)),\"live shopkeeper body loaded\"):return\n\tvar holder:Node=group.bodies[str(npc.id)]\n\tvar preview:Node=holder.get_meta(\"preview\")\n\tvar picker=load(\"res://scripts/input/displayed_body_pick.gd\")\n\tvar pivot: Vector2=holder.get_global_transform_with_canvas().origin\n\tvar edge:=Vector2.INF\n\tvar hits:=0\n\tfor yy:int in range(-250,12):\n\t\tfor xx:int in range(-110,111):\n\t\t\tvar screen_point:=pivot+Vector2(xx+0.5,yy+0.5)\n\t\t\tif picker.preview(preview,screen_point)!=1:continue\n\t\t\thits+=1\n\t\t\tif edge.is_finite() or not group.name_at(screen_point).is_empty() or w.hud.blocks_world_input(screen_point):continue\n\t\t\tif picker.preview(preview,screen_point+Vector2(0,1))==1 and picker.preview(preview,screen_point+Vector2(0,2))==1:edge=screen_point+Vector2(0,2)\n\tprint(\"PLAY_BODY_POINT \",holder.get_meta(\"source523_sprite_id\"),\" \",edge-pivot,\" \",hits)\n\tif not check(edge.is_finite() and hits>0 and group.name_at(edge).is_empty(),\"visible original edge without label\"):return\n\tawait _tap(edge)"))
attempt("body","body_edge","MERCHANT_CART_WEIGHT_RESULT",["--combined-cart"])
stage("floor")
attempt("floor","ground_pickup_shortlist_test","GROUND_PICKUP_SHORTLIST_RESULT")
attempt("floor","clear_drops_ground_map_main_test","CLEAR_DROPS_MAP_RESULT")
stage("base")
attempt("base","schedule_report_main_test","SCHEDULE_PRESETS_MAIN_RESULT",["--check-selected-report"])
attempt("base","field_status_board_main_test","FIELD_STATUS_BOARD_RESULT")
attempt("base","feature_menu_touch523_test","FEATURE_MENU_TOUCH_RESULT")
attempt("base","quickslot_all_items_audit_main_test","QUICKSLOT_ALL_ITEMS_RESULT")
print('PLAY final',results,flush=True)
assert all(results.values())
