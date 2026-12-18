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




def git(*args,cwd=None):
    return subprocess.check_output(['git',*args],text=True,cwd=cwd).strip()
base='45634a7639d3c73abcea4bb9a49dc2b0d307f8a8'
heads=['6d96b63514e5d08c971e22ec714709d2fc4ed03d','12f094106d6cc85b58e875a88e55fe8a52f992ca']
changes=[{"scripts/loot/box_open_quantity.gd":"49d32ce4033a926749d5da6fdcd01565a9b55219","scripts/loot/box_reward_slots.gd":"b3b4c0d018d5185d3a8a5b5d89ae6f1b9c1e7d4e","scripts/shop/shop_box_quantity.gd":"07f81354019509d6ae81f4e05b4483fd604647aa","tests/bag_box_quantity_main_test.gd":"815392d6463fcff24f6b8e358730dad057de25aa","tests/box_reward_slots_main_test.gd":"1dc4565d528b92e1e7a9b97fd59a37d4514a72ca","tests/shop_bag_openings_main_test.gd":"b621f6db581c2b7f53dab60e6d89b894bb914ea8"},{"scripts/ui/original_ui/source_main_combat_log.gd":"b1d92f54c9cf3f75c337ec848ca7437d173e7abb","scripts/ui/original_ui/source_main_hud.gd":"94a1ee71d995da75c6f89976bf08efecd3a24f66","scripts/ui/original_ui/source_main_quickslot_view.gd":"135e3aa8f3094cc5e1282b9f898f5201e4a03bd0","scripts/ui/renewal_hud.gd":"856ce8e186a88dfc018c8214231d8e53c69ad41e","scripts/ui/renewal_inventory.gd":"62ddf26332602f8b397489cf4a97a1557a9a5566","tests/inventory_acquisition_notice_identity_test.gd":"2a3c82c433c79749cc8ce5dc74dad6b0d48771a6","tests/system_loot_box_main_test.gd":"d6593de121fcd8eef205ce59f542fe46d991c1de","tests/system_loot_card_reveal_main_test.gd":"bcdbfec0d4da30e4371b0598798e53a0d5b2b61d","tests/system_loot_chat_main_test.gd":"f8ef8c3f483c3d297cc66af60707c0b87c306a24"}]
assert git('rev-parse','HEAD')==base
assert not set(changes[0]).intersection(changes[1])
src=work/'trial-ref'
git('worktree','add','--detach',str(src),base)
for sha, paths in zip(heads,changes):
    git('fetch','--no-tags','--depth=1','--filter=blob:none','origin',sha)
    assert set(git('diff','--name-only',base,sha).splitlines())==set(paths)
    git('checkout',sha,'--',*paths,cwd=src)
    for p,h in paths.items():
        assert git('hash-object',p,cwd=src)==h
assert set(git('diff','--cached','--name-only',base,cwd=src).splitlines())==set(changes[0])|set(changes[1])
print('PLAY INTEGRATED',base,heads,git('write-tree',cwd=src),flush=True)
root=work/'trial-stage'
subprocess.run(['python3','tools/ci_core.py','--stage',str(root),'--prepare-only','--godot',str(engine),'--logs',str(work/'trial-logs')],cwd=src,check=True)
stages['trial']=root
assert launch('trial',root,['--editor','--import','--quit'],work/'imports')[0]
for p,h in (changes[0]|changes[1]).items():
    if p.startswith('scripts/'): assert (root/p).read_bytes()==(src/p).read_bytes(),p
import zipfile,collections
desc=json.loads((pack/'source523_pack.json').read_bytes())
with zipfile.ZipFile(pack/desc["tables"]["path"]) as z:
    read=lambda n:json.loads(z.read("content/"+n+".json"))['rows']
    items={r['ID']:r for r in read("ItemClass")}
    entities=collections.defaultdict(list)
    for r in read("LuckyBagEntityView"):entities[r["LuckyBagClassID"]].append(r)
    typ={r['ID']:r['Name'] for r in read("BonusType")}
    bonus={r["ID"]:(typ.get(r['BonusTypeID']),r['Value']) for r in read("Bonus")}
    reward={r["ID"]:r for r in read("Reward")}
    options=collections.defaultdict(list)
    for r in read("SelectRewardEntity"):options[r["SelectRewardID"]].append(r)
    match=[]
    for r in read("ItemBonus"):
        box=r.get("ItemClassID")
        if box not in items or items[box].get("TestItem",True) or items[box].get('MaxStackAmount',0)<5:continue
        k,i=bonus.get(r["BonusID"],("",0))
        rows=[]
        if k=="LuckyBagClassID":
            v=entities.get(i,[])
            if len(v)==1 or (len(v)>1 and all(c["LuckyBagEntityTypeID"]==3 for c in v)):
                for idx,c in enumerate(v[:3]):
                    if c.get("ItemEnchant") in (0,None) and c.get("LimitClass")==10000:
                        rows.append([c["ItemClassID"],c["ItemAmount"],c["ItemBlessCodeID"],idx,len(v),k])
        elif k=="SelectRewardClassID":
            group=options.get(reward.get(i,{}).get('RewardClassID'),[])
            for idx,c in enumerate(group[:3]):
                info=reward.get(c["RewardID"],{})
                if info.get("RewardTypeID")==2 and not info.get("CharacterClassID"):
                    rows.append([info['RewardClassID'],info['Amount'],info.get('ItemBlessCodeID',1),idx,len(group),k])
        for key,amt,bless,idx,count,kind in rows:
            item=items.get(key,{})
            if item.get("TestItem",True) or item.get("GradeID") not in (4,5,32,52) or not amt or item.get("MaxStackAmount",0)<amt*4+1 or bless not in (1,2,3):continue
            match.append([box,key,amt,bless,idx,count,kind])
    match.sort(key=lambda x:(x[5]!=1,x[4],x[5],x[2],x[0]))
    print("PLAY eligible",len(match),match[:13],collections.Counter(x[-1] for x in match))
    candidates=[x[:4] for x in match]
(root/'tests/dual_1787_test.gd').write_text("extends \"res://tests/box_reward_slots_main_test.gd\"\n\nfunc wait_idle() -> void:\n\tfor i in 6: await process_frame\n\twhile world.hud._notice_left>0 or not world.hud._notice_fifo.is_empty():await process_frame\n\nfunc center_text() -> String:\n\tvar scene: Node2D=_controller()._loot_notice\n\tif not is_instance_valid(scene) or not scene.is_visible_in_tree():return \"\"\n\treturn str(scene.source_nodes[180].get_meta(\"source_text\").original_options.get(\"text\",\"\"))\n\nfunc open_taps(box: int, item: int, cancel: bool=false) -> bool:\n\tawait _bag_action(box)\n\tvar chooser: RefCounted=_model()\n\tif chooser!=null and chooser.is_open():\n\t\tvar target:=0\n\t\tfor row: Dictionary in chooser._rows:\n\t\t\tif int(row.item_class_id)==item:target=int(row.entity_id)\n\t\tif not ck(target>0,\"choice exact reward\") or not _pick(target):return false\n\t\tawait _press(\"Btn_OK\")\n\t\tfor i in 4:await process_frame\n\tvar popup: RefCounted=_controller().drop_confirm_popup()\n\tif not ck(popup!=null and popup.is_open(),\"original quantity \"+str(box)+\" \"+world.hud.message_label.text.left(70)):return false\n\tawait key(popup,\"Btn_No_2\")\n\tif not ck(popup.count()==2,\"quantity two\"):return false\n\tawait key(popup,\"Btn_Cancel\" if cancel else \"Btn_Select\")\n\tfor f in 6:await process_frame\n\treturn true\n\nfunc installed() -> void:\n\tworld.field_population.set_process(false)\n\tworld.player.set_physics_process(false)\n\tworld._clear_monsters()\n\tworld.level=90\n\tDROP.rotate_ended_dates=true\n\tif \"--short\" in OS.get_cmdline_user_args():\n\t\tawait denied_hero()\n\telse:\n\t\tawait joined_hero()\n\nfunc denied_hero() -> void:\n\tif not _issue(135653,3) or not await open_bag_button():return\n\tawait wait_idle()\n\tvar cap:int=SLOTS._slot_capacity_memo\n\tvar before:=_save_hash()\n\tvar state:int=world.rng.state\n\tfor why in [\"cancel\",\"short\",\"failed\"]:\n\t\tdenied.clear()\n\t\tSLOTS._slot_capacity_memo=slots()+1 if why==\"short\" else cap\n\t\tif why==\"failed\":world.equipment_collections.test_save_writer=save_denied\n\t\tvar ok:=await open_taps(135653,438,why==\"cancel\")\n\t\tworld.equipment_collections.test_save_writer=Callable()\n\t\tSLOTS._slot_capacity_memo=cap\n\t\tif not ok:return\n\t\tprint(\"PLAY_DENIED \",why,\" \",_amount(135653),\" \",_amount(438),\" \",world.hud.system_loot.size(),\" \",center_text(),\" \",denied.size(),\" \",world.hud.message_label.text.left(70))\n\t\tck((why==\"failed\")==(not denied.is_empty()),\"only failed save reached writer\")\n\t\tck(why!=\"short\" or world.hud.message_label.text.contains(\"공간 부족\"),\"blocked for capacity\")\n\t\tck(_amount(135653)==3 and _amount(438)==0 and before==_save_hash() and world.rng.state==state,\"retained\")\n\t\tck(center_text().is_empty() and world.hud.system_loot.is_empty() and world.hud._notice_fifo.is_empty(),\"no published loot\")\n\treload_inventory()\n\tawait wait_idle()\n\tck(_amount(135653)==3 and _amount(438)==0 and world.hud.system_loot.is_empty(),\"retained after restart\")\n\tcompleted_normal=true\n\tcompleted_choices=true\n\nfunc joined_hero() -> void:\n\tfor pair:Array in CANDIDATES:\n\t\tvar box:=int(pair[0])\n\t\tvar item:=int(pair[1])\n\t\tvar amount:=int(pair[2])\n\t\tvar rec: Dictionary=world.source_item_definition(box).get(\"native_record\",{})\n\t\tvar spec: Dictionary=BATCH.NATIVE_FIELDS.field_view(rec,\"source_use_spec\",{})\n\t\tif spec.get(\"kind\") not in [\"source_selectable_bag\",\"source_selectable_reward\",\"guaranteed_bag\",\"source_weighted_bag\"] or not spec.get(\"blocked_reasons\",[]).is_empty() or BATCH._special(spec):continue\n\t\tif world.source_item_definition(item).get(\"native_record\",{}).is_empty():continue\n\t\tvar eligible:=false\n\t\tfor row: Dictionary in spec.get(\"rewards\",[]):\n\t\t\tif row.get(\"item_class_id\")==item and row.get(\"amount\")==amount and row.get(\"class_ids\",[]).is_empty():eligible=true\n\t\tif not eligible:continue\n\t\tif not INV.commit(world,[{\"item_class_id\":box,\"amount\":5,\"bless_raw\":1,\"enchant\":0},{\"item_class_id\":item,\"amount\":1,\"bless_raw\":int(pair[3]),\"enchant\":0}],{\"kind\":\"twilight_debug_catalog\",\"initial_level_origin\":\"twilight_debug_default_zero\"}):continue\n\t\tprint(\"PLAY_PICK \",pair,\" \",spec.kind,\" \",spec.get(\"rewards\",[]).size())\n\t\tawait wait_idle()\n\t\treload_inventory()\n\t\tif not await open_bag_button():return\n\t\tawait wait_idle()\n\t\tvar owned:=_proof(item)\n\t\tif not ck(not owned.is_empty(),\"physical underlying stack\"):return\n\t\tvar cap:int=SLOTS._slot_capacity_memo\n\t\tvar full:=slots()\n\t\tfor attempt:int in [1,2]:\n\t\t\tSLOTS._slot_capacity_memo=full\n\t\t\tvar ok:=await open_taps(box,item)\n\t\t\tSLOTS._slot_capacity_memo=cap\n\t\t\tif not ok:return\n\t\t\tvar hud: Node=world.hud\n\t\t\tprint(\"PLAY_MERGE \",attempt,\" \",_amount(box),\" \",_amount(item),\" \",full,\" \",slots(),\" \",_proof(item).get(\"uid\")==owned.uid,\" \",hud.system_loot.size(),\" \",center_text(),\" \",hud.message_label.text.left(95))\n\t\t\tck(_amount(box)==5-2*attempt and _amount(item)==1+2*attempt*amount and slots()==full and _proof(item).get(\"uid\")==owned.uid,\"stack increased inside existing occupied slot\")\n\t\t\tif not ck(hud.system_loot.size()==attempt and hud.system_loot.back().id==item and hud.system_loot.back().amount==2*amount,\"one exact system receipt per batch\"):return\n\t\t\tck(hud.system_loot.back().text==center_text() and not center_text().is_empty() and hud._notice_fifo.is_empty(),\"centre text matches system once\")\n\t\t\tawait wait_idle()\n\t\t\tck(center_text().is_empty() and hud.system_loot.size()==attempt,\"expired once\")\n\t\tworld.hud._close_workspace()\n\t\tfor f in 5:await process_frame\n\t\tvar control: Control=_controller()._quickslot_view._chat_button\n\t\tif not ck(is_instance_valid(control),\"chat button\"):return\n\t\ttap(point(control))\n\t\tfor f in 6:await process_frame\n\t\tvar chat:RefCounted=_controller().feature_window(\"combat_log\")\n\t\tif not ck(chat.is_open() and chat.system_only,\"original system chat opens\"):return\n\t\tprint(\"PLAY_LINES \",chat.history.get_parsed_text().count(world.hud.system_loot.back().text))\n\t\tck(chat.history.get_parsed_text().count(world.hud.system_loot.back().text)==2,\"two grants on screen once each\")\n\t\tchat.close()\n\t\treload_inventory()\n\t\tawait wait_idle()\n\t\tck(_amount(box)==1 and _amount(item)==1+4*amount and center_text().is_empty() and world.hud.system_loot.is_empty(),\"no duplicate on load\")\n\t\tcompleted_normal=true\n\t\tcompleted_choices=true\n\t\treturn\n\tck(false,\"no valid original high-grade stack\")\n".replace('CANDIDATES',json.dumps(candidates[:440])))
ok=[test("trial","dual_1787_test","BAG_BOX_QUANTITY_RESULT",["--require-box-ui",*flags],mode) for mode,flags in [('merge',[]),('silent',['--short'])]]
assert all(ok)
