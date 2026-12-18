import subprocess, os, sys, json, hashlib, traceback, shutil
from pathlib import Path
from replay_523 import stage, engine, stages, work, temp, pack, pinned, launch, cli
pinned['base']='b1d084aedf3944037bc7b2179fec0a58b9d53a64'

def test(tag,case,marker,args=None,alias=None):
    root=stages[tag]
    name=alias or case
    if args is None:args=json.loads(Path('tools/ci_source523_pack_checks.json').read_bytes())['checks'].get(case,{}).get('args',[])
    path=root/'tests'/(case+'.gd')
    if not path.exists():shutil.copyfile(work/(tag+'-ref')/'tests'/(case+'.gd'),path)
    from re import findall
    scanned={path}
    todo=[path]
    while todo:
        f=todo.pop()
        for rel in findall(r'res://(tests/[A-Za-z_0-9/]+\.gd)',f.read_text()):
            other=root/rel
            src=work/(tag+'-ref')/rel
            if src.is_file() and other not in scanned:
                other.parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(src,other)
                scanned.add(other)
                todo.append(other)
    try:ok,lines=launch(name,root,cli(case)+args,work/('session-'+tag+'-'+name))
    except subprocess.TimeoutExpired as err:
        print("PLAY timeout",name,flush=True)
        ok=False
        lines=(err.output or b'').decode('utf-8','ignore').splitlines()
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



pinned['trial']='12f094106d6cc85b58e875a88e55fe8a52f992ca'
stage('trial')
root=stages['trial']
ok=[test('trial','system_loot_box_main_test','BAG_BOX_QUANTITY_RESULT',['--require-box-ui'],'box')]
(root/'tests/award_from_native_craft.gd').write_text("extends \"res://tests/system_loot_chat_main_test.gd\"\n\nfunc exercise_chat(w: Node) -> void:\n\tconst Wallet := preload(\"res://scripts/loot/patch523_item_inventory.gd\")\n\tconst RECIPE := \"patch523:258482\"\n\tvar wallet: String=Wallet.coin_wallet(3252)\n\tw.level=90\n\tw.gold=2000000000\n\tw.inventory[wallet]=3000000\n\tcheck(w._save_game(true)==OK,\"wallet\")\n\tw._refresh_inventory_hud(true)\n\tawait frames()\n\tfor id in [370562,181043,181063,2351,629,320802,323843,274]:\n\t\tprint(\"PLAY_GRADE \",id,\" \",SOURCE.row(\"ItemClass\",id).get(\"GradeID\"))\n\tif not check(w._craft_quote(RECIPE,1).get(\"ok\",false),\"wallet quote\"):return\n\tif not check(w.hud._open_original_production(),\"original recipe\"):return\n\tawait frames()\n\tvar ctrl: Node=w.hud.original_main_ui_controller\n\tvar window: RefCounted=ctrl.production_window()\n\tif not check(window.select_recipe(RECIPE).get(\"ok\",false) and window.selected()==RECIPE,\"recipe\"):return\n\tawait frames()\n\tif not check(await tap_button(\"_craft_requested\",window),\"craft tap\"):return\n\tif not check(await tap_button(\"_accept\"),\"confirm\"):return\n\tawait frames(12)\n\tprint(\"PLAY_CRAFT \",w.hud.system_loot,\" \",w.inventory.get(wallet,0),\" \",w.crafting_log.size())\n\tcheck(int(w.inventory.get(wallet,0))==0,\"coin spent\")\n\tfor uid in w.item_instances:\n\t\tif \"네메시스\" in w.item_instances[uid].name:print(\"PLAY_RECORD \",w.item_instances[uid].get(\"record\",{}).get(\"source_item_class_id\"),\" \",w.item_instances[uid].name)\n\tcheck(w.hud.system_loot.size()==1 and w.hud.system_loot[0].id==370562,\"one receipt\")\n\nfunc tap(at: Vector2) -> void:\n\tfor pressed: bool in [true,false]:\n\t\tvar event:=InputEventScreenTouch.new()\n\t\tevent.index=0;event.position=at;event.pressed=pressed\n\t\troot.push_input(event,true)\n\t\tawait process_frame\n\tawait frames(4)\n\n## The visible original button whose activation calls `method` (on `owner`).\nfunc button_for(node: Node, method: String, owner: Object=null) -> Node:\n\tif node is CanvasItem and not (node as CanvasItem).is_visible_in_tree():return null\n\tvar activation: Variant=node.get(\"_activation\")\n\tif activation is Callable and (activation as Callable).is_valid() and (activation as Callable).get_method()==method and (owner==null or (activation as Callable).get_object()==owner):\n\t\tvar area: Variant=node.get(\"_input_area\")\n\t\tif area is Control and is_instance_valid(area):return node\n\tfor child: Node in node.get_children():\n\t\tvar found: Node=button_for(child,method,owner)\n\t\tif found!=null:return found\n\treturn null\n\nfunc tap_button(method: String, owner: Object=null) -> bool:\n\tvar button: Node=button_for(root,method,owner)\n\tif button==null:return false\n\tvar area: Control=button.get(\"_input_area\")\n\tawait tap(area.get_global_transform_with_canvas()*(area.size*0.5))\n\treturn true\n\n")
ok.append(test('trial','award_from_native_craft','PLAY_SYSTEM_RESULT',[],'craft'))
assert all(ok)
