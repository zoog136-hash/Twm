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
raw=raw[:raw.index('\tvar only:=')] + "\tvar doc:Dictionary=world.source_shop.inventory_tickets.document\n\tvar orig:Dictionary={}\n\tvar byname:Dictionary={}\n\tvar pools:Dictionary={}\n\tconst ROW79=preload(\"res://scripts/resources/current523_definition_rows.gd\")\n\tfor index:int in ROW79.row_count(\"ItemClass\"):\n\t\tvar rec79:=ROW79.row_at(\"ItemClass\",index)\n\t\tvar name79:=str(rec79.get(\"Name\",\"\"))\n\t\tif not name79.contains(\"최상급\") or not (\"뽑\" in name79 or \"카드팩\" in name79):continue\n\t\tvar i79:=int(rec79.ID)\n\t\tvar cat:=str(ROW79.row(\"ItemCategory\",int(rec79.CategoryID)).get(\"Name\",\"\"))\n\t\tvar spec79:Dictionary=doc.tickets.get(str(i79),{})\n\t\tvar g79:Dictionary=CASH.definition(i79)\n\t\tvar kind79:=str(g79.get(\"kind\",doc.unsupported.get(str(i79),\"missing\") if spec79.is_empty() else \"ticket\"))\n\t\tif rec79.TestItem:kind79=\"test\"\n\t\tvar key79:=cat+\"/\"+kind79\n\t\tvar values: Array=orig.get_or_add(key79,[])\n\t\tvalues.append(i79)\n\t\tbyname.get_or_add(name79,[]).append(i79)\n\t\tif not spec79.is_empty():\n\t\t\tvar plan: Dictionary=world.source_shop.inventory_tickets._candidates(spec79.grants,false)\n\t\t\tvar kind:=str(plan.get(\"category\",plan.get(\"reason\",plan.get(\"message\",\"unknown\"))))\n\t\t\tpools.get_or_add(kind,[]).append(i79)\n\tprint(\"PLAY_ALL \",byname.size())\n\tfor k:String in orig:\n\t\tfor j:int in range(0,orig[k].size(),80):print(\"PLAY_IDS \",k,\" \",orig[k].slice(j,j+80))\n\tfor k:String in pools:\n\t\tfor j:int in range(0,pools[k].size(),80):print(\"PLAY_PLAN \",k,\" \",pools[k].slice(j,j+80))\n\tfor k:String in byname:\n\t\tif \"팩\" in k or k.begins_with(\"최상급\"):print(\"PLAY_FAMILY \",k,\" \",byname[k].slice(0,18))\n\tvar ledger79:Dictionary={}\n\tfor row:Dictionary in world.item_db:\n\t\tvar label79:=str(row.get(\"name\",\"\"))\n\t\tif \"최상급\" in label79 and (\"뽑\" in label79 or \"카드팩\" in label79):\n\t\t\tvar key79:=str(row.get(\"source\",\"\"))\n\t\t\tledger79.get_or_add(key79,[]).append(row.get(\"source_item_class_id\",-1))\n\tfor k:String in ledger79:print(\"PLAY_LOCAL \",k,\" \",ledger79[k].size(),\" \",ledger79[k].slice(0,80))\n" +raw[raw.index('\tworld.queue_free()'):]
(stages['base']/'tests/packs79.gd').write_text(raw)
ok=test("base","packs79","GACHA_SHORTCUT_RESULT",[])
print("PAIR_JOB",ok)
assert ok