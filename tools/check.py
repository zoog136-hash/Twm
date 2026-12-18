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



pinned['trial']='3a8b3d69f26a2e33091371a7f7d6252a7b7caf0d'
stage('trial')
root=stages['trial']
import zipfile,collections
desc=json.loads((pack/'source523_pack.json').read_bytes())
with zipfile.ZipFile(pack/desc["tables"]["path"]) as z:
    read=lambda n:json.loads(z.read("content/"+n+".json"))['rows']
    items={r['ID']:r for r in read("ItemClass")}
    entities=collections.defaultdict(list)
    for r in read("LuckyBagEntityView"):entities[r["LuckyBagClassID"]].append(r)
    typ=next(r['ID'] for r in read("BonusType") if r['Name']=="LuckyBagClassID")
    bonus={r["ID"]:r['Value'] for r in read("Bonus") if r.get("BonusTypeID")==typ}
    candidates=[]
    for r in read("ItemBonus"):
        k=r.get("ItemClassID")
        v=entities.get(bonus.get(r["BonusID"]),[])
        if k not in items or items[k].get("TestItem",True) or items[k].get('MaxStackAmount',0)<3 or len(v)!=1:continue
        reward=v[0]['ItemClassID']
        if items.get(reward,{}).get("GradeID") not in (4,5,32,52) or v[0].get("Probability")!=10000000:continue
        candidates.append([k,reward])
    print("PLAY inputs",len(candidates),candidates[:6])
(root/'tests/box_system_trial.gd').write_text("extends \"res://tests/bag_box_quantity_main_test.gd\"\nfunc installed() -> void:\n\tworld.field_population.set_process(false)\n\tworld.player.set_physics_process(false)\n\tworld._clear_monsters()\n\tworld.level=90\n\tDROP.rotate_ended_dates=true\n\tfor pair: Array in INPUTS:\n\t\tvar id:=int(pair[0])\n\t\tvar reward:=int(pair[1])\n\t\tvar rec:Dictionary=world.source_item_definition(id).get(\"native_record\",{})\n\t\tif rec.is_empty(): continue\n\t\tvar spec: Dictionary=BATCH.NATIVE_FIELDS.field_view(rec,\"source_use_spec\",{})\n\t\tif spec.get(\"kind\")!=\"guaranteed_bag\" or not spec.get(\"blocked_reasons\",[]).is_empty() or BATCH._special(spec): continue\n\t\tif world.source_item_definition(reward).get(\"native_record\",{}).is_empty():continue\n\t\tif not INV.commit(world,[{\"item_class_id\":id,\"amount\":3,\"bless_raw\":1,\"enchant\":0}],{\"kind\":\"twilight_debug_catalog\",\"initial_level_origin\":\"twilight_debug_default_zero\"}):continue\n\t\tprint(\"PLAY_CHOSEN \",id,\" \",reward)\n\t\tif not await open_bag_button():return\n\t\tfor frame in 5:await process_frame\n\t\tvar n: int=world.hud.system_loot.size()\n\t\tfor button: String in [\"Btn_Cancel\",\"Btn_Select\"]:\n\t\t\tawait _bag_action(id)\n\t\t\tvar popup: RefCounted=_controller().drop_confirm_popup()\n\t\t\tif not ck(popup!=null and popup.is_open(),\"real keypad\"):return\n\t\t\tawait key(popup,\"Btn_No_2\")\n\t\t\tawait key(popup,button)\n\t\t\tfor frame in 5:await process_frame\n\t\t\tprint(\"PLAY_AWARD \",button,\" \",_amount(id),\" \",_amount(reward),\" \",world.hud.system_loot,\" \",world.hud.message_label.text.left(82))\n\t\t\tif button==\"Btn_Cancel\":ck(_amount(id)==3 and _amount(reward)==0 and n==world.hud.system_loot.size(),\"cancel unchanged\")\n\t\tif not ck(_amount(id)==1 and _amount(reward)>0 and n+1==world.hud.system_loot.size(),\"committed once\"):return\n\t\tvar loot:Dictionary=world.hud.system_loot.back()\n\t\tck(loot.id==reward and loot.amount==_amount(reward),\"correct amount\")\n\t\treload_inventory()\n\t\tfor frame in 5:await process_frame\n\t\tck(_amount(id)==1 and _amount(reward)==loot.amount and world.hud.system_loot.is_empty(),\"reload\")\n\t\tcompleted_choices=true\n\t\tcompleted_normal=true\n\t\treturn\n".replace("INPUTS",json.dumps(candidates[:90])))
assert test('trial','box_system_trial','BAG_BOX_QUANTITY_RESULT',['--require-box-ui'],'box')
