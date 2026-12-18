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
    for line in lines:
        if line.startswith(marker) and 'skip_reason' not in line:
            good=True
            if marker.startswith("AUTO_HUNT_PROFILE"):
                import json as js
                report=js.loads(line.split(" ",1)[1]).get("report",{})
                print("PLAY hunt",tag,str(report)[:720],list(report.keys()),flush=True)
        if line.startswith((marker,'AUTO_ROUTE_BENCH ','SHOP_LIST_BENCH ','PLAY_','BODY_','SCENE_','ERROR:','SCRIPT ERROR')) or '_FAIL' in line:
            print('PLAY',tag,name,line[:950],flush=True)
    print('PLAY result',tag,name,good,ok,flush=True)
    return good and ok

stage("base")
root=stages["base"]
changes=[["scripts/shop/source523_shop_runtime.gd","func merchant_listing(ids: Array[int], preview_only: bool=false) -> Dictionary:","func merchant_listing(ids: Array[int], preview_only: bool=false, shelf: Dictionary={}) -> Dictionary:"],["scripts/shop/source523_shop_runtime.gd","var quote: Dictionary=_quote_merchant_ready(id,1,preview_only) if ready.ok else ready","var quote: Dictionary=_quote_merchant_ready(id,1,preview_only,shelf.get(id,{}) if preview_only else {}) if ready.ok else ready"],["scripts/shop/source523_shop_runtime.gd","func _quote_merchant_ready(id: int, quantity: int, preview_only: bool=false) -> Dictionary:\n\tvar offer: Dictionary=catalog.merchant_offer(id)","func _quote_merchant_ready(id: int, quantity: int, preview_only: bool=false, listed: Dictionary={}) -> Dictionary:\n\t# Only a synchronous general-store preview can borrow the original shelf\n\t# rows. All payment, reservation and revalidation paths read a fresh offer.\n\tvar offer: Dictionary=listed if preview_only and not listed.is_empty() else catalog.merchant_offer(id)"],["scripts/ui/original_ui/source_main_store_window.gd","\tvar general:=_general_purchase()\n\tvar rows: Array=[]","\tvar general:=_general_purchase()\n\tvar shelf: Dictionary={}\n\tvar rows: Array=[]"],["scripts/ui/original_ui/source_main_store_window.gd","\t\tids.append(id)\n\t\tvar entry: Dictionary=","\t\tif general:shelf[id]={\"goods\":row,\"item\":item}\n\t\tids.append(id)\n\t\tvar entry: Dictionary="],["scripts/ui/original_ui/source_main_store_window.gd","runtime.call(\"merchant_listing\",ids,true) if general","runtime.call(\"merchant_listing\",ids,true,shelf) if general"]]
def patch(path,old,new):
    f=root/path
    s=f.read_text()
    assert s.count(old)==1,old
    f.write_text(s.replace(old,new))
for tag in ['trial']:
    stages[tag]=root
    (work/(tag+'-ref')).symlink_to(work/'base-ref',target_is_directory=True)
case='merchant_cart_weight_main_test'
for name in ['store_sell523_test',case]:
    path=root/('tests/'+name+'.gd')
    if not path.exists():shutil.copyfile(work/'base-ref'/('tests/'+name+'.gd'),path)
catalog="scripts/shop/source523_shop_input.gd"
patch(catalog,"func record(table: String, id: int) -> Dictionary:",'''static var _calls62:Dictionary={}
func record(table: String, id: int) -> Dictionary:
    _calls62[table]=int(_calls62.get(table,0))+1'''.replace("    ","\t"))
shop="scripts/ui/original_ui/source_main_store_window.gd"
patch(shop,'var phase: int=Time.get_ticks_usec()\n\tif not filter_only:', '''var phase: int=Time.get_ticks_usec()
    var start62:=phase
    const COUNTS=preload("res://scripts/shop/source523_shop_input.gd")
    COUNTS._calls62.clear()
    if not filter_only:'''.replace("    ","\t"))
patch(shop,'phase=HITCH.detail_next("store.goods",phase)','''var goods62:=Time.get_ticks_usec()-start62
    var reads62:=COUNTS._calls62.duplicate()
    phase=HITCH.detail_next("store.goods",phase)'''.replace("    ","\t"))
patch(shop,'HITCH.detail_next("store.attach",phase)','''HITCH.detail_next("store.attach",phase)
    print("PLAY_SHELF ",goods62," ",Time.get_ticks_usec()-start62," ",_goods.size()," ",JSON.stringify(_goods,"",true,true).sha256_text()," ",JSON.stringify(reads62))'''.replace("    ","\t"))
route="tests/"+case+".gd"
patch(route,'await _tap(root.get_canvas_transform()*(at+Vector2(0,-28)))','''var at62:=Time.get_ticks_usec()
    var spans62:Array=[]
    await _tap(root.get_canvas_transform()*(at+Vector2(0,-28)))
    spans62.append(Time.get_ticks_usec()-at62)
    for i62:int in 24:
        at62=Time.get_ticks_usec()
        await process_frame
        spans62.append(Time.get_ticks_usec()-at62)
    print("PLAY_SPANS ",spans62)'''.replace("    ","\t"))
for i,tag in enumerate(['base','trial','trial','base','base','trial']):
    if tag=='trial':
        for change in changes:patch(*change)
    ok=test(tag,case,'MERCHANT_CART_WEIGHT_RESULT',['--combined-cart'],str(i))
    if tag=='trial':
        for p,a,b in reversed(changes):patch(p,b,a)
    assert ok
