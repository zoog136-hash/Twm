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


pinned["trial"]="b1d084aedf3944037bc7b2179fec0a58b9d53a64"
stage("base")
case="card_gacha_fusion_shortcut_main_test"
raw=(work/'base-ref'/('tests/'+case+'.gd')).read_text()
raw=raw[:raw.index('\tvar only:=')] + "\tconst DB=preload(\"res://scripts/resources/current523_definition_rows.gd\")\n\tconst ALIASES=preload(\"res://scripts/loot/item_period_aliases523.gd\")\n\tvar grouped:Dictionary={}\n\tvar specdoc:Dictionary=world.source_shop.inventory_tickets.document\n\tvar category_by_id:Dictionary={}\n\tfor idx:int in DB.row_count(\"ItemClass\"):\n\t\tvar item:Dictionary=DB.row_at(\"ItemClass\",idx)\n\t\tvar id:=int(item.ID)\n\t\tvar label:=str(item.Name)\n\t\tvar visible:=str(DB.row(\"DescData_Korean\",int(item.DescID)).get(\"Description\",\"\"))\n\t\tif not (\"최상급\" in label or \"최상급\" in visible) or not (\"뽑\" in label or \"뽑\" in visible or \"팩\" in visible):continue\n\t\tvar category:=str(DB.row(\"ItemCategory\",int(item.CategoryID)).get(\"Name\",\"\"))\n\t\tvar kind:=str(CASH.definition(id).get(\"kind\",\"missing\"))\n\t\tvar k:=category+\"/\"+kind\n\t\tif item.TestItem:k+=\"/test\"\n\t\tgrouped.get_or_add(\"all \"+k,[]).append(id)\n\t\tif category!=\"LinMarketProduct\" or item.TestItem:continue\n\t\tvar grant:Dictionary=SUPPLY.stage(world,[{\"item_class_id\":id,\"amount\":3,\"bless_raw\":1,\"enchant\":0}],{\"kind\":\"isolated_fixture\"})\n\t\tvar verdict:=str(grant.get(\"error\",\"stage\"))\n\t\tvar cash:=CASH.box_record(world,id)\n\t\tvar canonical:=int(ALIASES.canonical(id))\n\t\tvar detail:Dictionary=specdoc.tickets.get(str(id),{})\n\t\tvar mp:int=int(detail.get(\"market_id\",0))\n\t\tif grant.ok:\n\t\t\tvar saved:Dictionary=world.inventory\n\t\t\tvar inst:Dictionary=world.item_instances\n\t\t\tworld.inventory=grant.overrides.inventory\n\t\t\tworld.item_instances=grant.overrides.item_instances\n\t\t\tfor uid:String in world.item_instances:\n\t\t\t\tif inst.has(uid):continue\n\t\t\t\tvar namekey:String=world.item_instances[uid].name\n\t\t\t\tvar quote:Dictionary=world.source_shop.inventory_tickets._quote(namekey,{},false,false,uid)\n\t\t\t\tverdict=str(quote.get(\"reason\",\"ok\"))\n\t\t\t\tif not quote.ok:\n\t\t\t\t\tvar sale:Dictionary=DB.row(\"MarketPurchase_Korean\",mp)\n\t\t\t\t\tprint(\"PLAY_BLOCK \",id,\" \",visible,\" \",mp,\" \",sale.get(\"EffectiveFromId\"),\" \",sale.get(\"EffectiveToId\"),\" \",verdict)\n\t\t\t\tbreak\n\t\t\tworld.inventory=saved\n\t\t\tworld.item_instances=inst\n\t\tif not cash.is_empty():verdict+=\" cash\"\n\t\tif canonical!=id:verdict+=\" alias\"\n\t\tgrouped.get_or_add(verdict,[]).append(id)\n\t\tif id in [361152,361162,361172,278342,278352,181043,200448,302121]:print(\"PLAY_KEY \",id,\" \",visible,\" \",canonical,\" \",cash.get(\"name\"),\" \",verdict)\n\tfor x:Dictionary in world.catalog_db[\"아이템\"]:\n\t\tvar namekey:String=str(x.get(\"name\",\"\"))\n\t\tif not \"최상급\" in namekey or not (\"뽑\" in namekey or \"팩\" in namekey):continue\n\t\tvar id:int=int(x.get(\"source_item_class_id\",0))\n\t\tgrouped.get_or_add(\"local \"+str(x.get(\"source\"))+\" \"+str(CASH.definition(id).get(\"kind\"))+\" \"+str(x.get(\"source_automation_catalog_only\",false)),[]).append(id)\n\tfor k:String in grouped:\n\t\tfor j:int in range(0,grouped[k].size(),80):print(\"PLAY_Q \",k,\" \",grouped[k].slice(j,j+80))\n\tfor id:int in [278342,278352]:\n\t\tif not issue(world,id,3):continue\n\t\tvar key:=str(preload(\"res://scripts/loot/patch523_monster_drops.gd\").definition_id(str(id)).get(\"native_record\",{}).get(\"name\",\"\"))\n\t\tif key.is_empty():continue\n\t\tawait exercise(world,key,\"변신\" if id==278342 else \"마법인형\")\n\t\tprint(\"PLAY_END \",id,\" \",world.inventory.get(key,0),\" \",failures.size(),\" \",world.hud.message_label.text.left(96))\n\t\tworld.hud._close_workspace()\n\t\tawait frames()\n" +raw[raw.index('\tworld.queue_free()'):]
(stages['base']/'tests/packs85.gd').write_text(raw)
ok=test("base","packs85","GACHA_SHORTCUT_RESULT",['--retry-pack','--native-retry','--quick'])
print("PAIR_JOB",ok)
assert ok