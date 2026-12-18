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



import re,zipfile
ui=json.loads((pack/'ui'/'original_ui.json').read_bytes())
print("PLAY UI schema",list(ui.keys())[:40])
for k in ('scenes','layout_sources','files'):
    names=[x for x in ui.get(k,{}) if re.search('chat|systemmessage|notice|obtain|itemget|itemgain|getitem|announce|acquire',x,re.I)]
    for n in range(0,len(names),16):print('PLAY',k,n,names[n:n+16])
for key in ['UI/FloatingUi/Chat_All.csb','UI/SystemMessageScene.csb']:
    for kind in ('scenes','layout_sources','files'):
        item=ui.get(kind,{}).get(key,{})
        print("PLAY schema",key,kind,list(item)[:20] if type(item)==dict else type(item).__name__)
        def dig(o):
            if type(o)==dict:
                if type(o.get('name'))==str and ('Tab' in o['name'] or 'System' in o['name'] or key.startswith("UI/SystemMessage") or 'Chat' in o['name']):
                    print("PLAY node",str(o.get("name"))[:80],o.get('offset'),{k:o[k] for k in ['text','visible','x','y','position','project','tag'] if k in o and len(str(o[k]))<110})
                for x in o.values():dig(x)
            if type(o)==list:
                for x in o:dig(x)
        dig(item)
desc=json.loads((pack/'source523_pack.json').read_bytes())
with zipfile.ZipFile(pack/desc["tables"]["path"]) as z:
    print("PLAY tables",[(x.filename,x.file_size) for x in z.infolist() if re.search("UITextData_Korean|Message.*Korean|ChatType|ChatChannel|SystemMessage",x.filename)][:12])
del ui
pinned['trial']='45634a7639d3c73abcea4bb9a49dc2b0d307f8a8'
stage('trial')
root=stages['trial']
(root/'tests'/'slots_probe.gd').write_text("extends \"res://tests/shop_bag_openings_main_test.gd\"\nfunc slots()->int:\n\treturn world.hud.lineage_inventory_ui._project_entries(world.inventory,world.item_instances,world.ui_preferences.get(\"item_locks\",{}),{},{}).size()\n\nfunc installed()->void:\n\tworld.field_population.set_process(false)\n\tworld.player.set_physics_process(false)\n\tworld._clear_monsters()\n\tworld.level=90\n\tworld.gold=100000000\n\tfor id in [181043,181083,629,320802,2361,323353,323843,346903,2351,361142,323853]:\n\t\tvar row:Dictionary=SRC.row(\"ItemClass\",id)\n\t\tprint(\"PLAY_ITEM \",id,\" cap=\",row.get(\"MaxStackAmount\"),\" grade=\",row.get(\"GradeID\"),\" cat=\",row.get(\"CategoryID\"))\n\tif not _issue(SELECT_BOX,3) or not _issue(CHOICE_ID,1):return\n\tif not await open_bag_button():return\n\tvar before:int=slots()\n\tvar initial:int=SLOTS._slot_capacity_memo\n\tfor slack:int in [0,1]:\n\t\tSLOTS._slot_capacity_memo=before+slack\n\t\tawait _bag_action(SELECT_BOX)\n\t\tvar chooser:RefCounted=_model()\n\t\tif not ck(chooser!=null and chooser.is_open(),\"picker\"):return\n\t\tfor row:Dictionary in chooser._rows:\n\t\t\tif int(row.item_class_id)==CHOICE_ID:\n\t\t\t\tif not _pick(int(row.entity_id)):return\n\t\tawait _press(\"Btn_OK\")\n\t\tfor j in 4:await process_frame\n\t\tvar popup:RefCounted=_controller().drop_confirm_popup()\n\t\tif not ck(popup!=null and popup.is_open(),\"real keypad\"):return\n\t\tawait key(popup,\"Btn_No_2\")\n\t\tawait key(popup,\"Btn_Select\")\n\t\tfor j in 3:await process_frame\n\t\tprint(\"PLAY_COUNT slack=\",slack,\" before=\",before,\" slots=\",slots(),\" boxes=\",_amount(SELECT_BOX),\" rewards=\",_amount(CHOICE_ID),\" msg=\",world.hud.message_label.text.left(75))\n\t\tif _amount(SELECT_BOX)==1:break\n\tSLOTS._slot_capacity_memo=initial\n\treload_inventory()\n\tck(_amount(CHOICE_ID)==3 and _amount(SELECT_BOX)==1,\"actual result\")\n\tcompleted_normal=true\n\tcompleted_choices=true\n")
assert test('trial','slots_probe','BAG_BOX_QUANTITY_RESULT',['--require-box-ui'],'slots')
