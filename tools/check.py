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
            print('PLAY',tag,name,line[:950],flush=True)
    print('PLAY result',tag,name,good,ok,flush=True)
    return good and ok


stage("base")
shutil.copyfile('.validation/tools/validation/kent_source.gd',stages['base']/'tests/kent_source.gd')
for asset in pack.rglob("original_ui.json"):
    content=asset.read_bytes()
    print("PLAY UI52",hashlib.sha256(content).hexdigest(),{k:content.count(k.encode()) for k in ['Tab_Dismantle','DismantleBox','Domination']},flush=True)
results={}
for name,marker in {
    'merchant_cart_weight_main_test':'MERCHANT_CART_WEIGHT_RESULT',
    'hero_buyback523_test':'HERO_BUYBACK_RESULT',
    'world_tree_craft_main_test':'WORLD_TREE_CRAFT_RESULT',
    'bag_box_quantity_main_test':'BAG_BOX_QUANTITY_RESULT',
    'shop_bag_openings_main_test':'BAG_BOX_QUANTITY_RESULT',
    'chaos_trade_main_test':'CHAOS_MENU_RESULT',
    'kent_source':'KENT_SOURCE_RESULT',
    'order_equipment_main_test':'ORDER_EQUIPMENT_RESULT',

    'source_inventory_sort_main_test':'SOURCE_INVENTORY_SORT_MAIN_RESULT',

}.items():
    try:
        args=['--retry-pack','--native-retry','--quick'] if name.startswith('card_gacha') else None
        results[name]=test("base",name,marker,args)
    except Exception:
        traceback.print_exc()
        results[name]=False
print('PLAY final',results,flush=True)
assert all(results.values())
