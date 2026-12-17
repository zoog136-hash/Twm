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


pinned["trial"]="b1d084aedf3944037bc7b2179fec0a58b9d53a64"
stage("base")
case="card_gacha_fusion_shortcut_main_test"
raw=(work/'base-ref'/('tests/'+case+'.gd')).read_text()
raw=raw[:raw.index('\tvar only:=')] + "\tconst D86=preload(\"res://scripts/loot/patch523_monster_drops.gd\")\n\tvar list86:Array=[]\n\tfor x: Dictionary in world.catalog_db[\"아이템\"].duplicate():\n\t\tvar name86:String=str(x.get(\"name\",\"\"))\n\t\tif not \"최상급\" in name86 or not (\"뽑\" in name86 or \"팩\" in name86):continue\n\t\tvar id:int=int(x.get(\"source_item_class_id\",0))\n\t\tvar kind:=str(CASH.definition(id).get(\"kind\",\"other\"))\n\t\tprint(\"PLAY_CATALOG \",id,\" \",x.get(\"source\"),\" \",kind,\" \",CASH.label(id))\n\t\tif kind==\"gotcha\" and (\"팩\" in name86 or \"팩\" in CASH.label(id)) and x.get(\"source\")==\"lineagem_patch523\":list86.append(id)\n\tvar part:int=int(OS.get_cmdline_user_args()[-1])\n\tprint(\"PLAY_LIST \",list86)\n\tfor id:int in list86.slice(part*10,part*10+10):\n\t\tif id in [133593,133603,181043,181063,200448,302121]:continue\n\t\tvar key:=str(D86.definition_id(str(id)).get(\"native_record\",{}).get(\"name\",\"\"))\n\t\tif not check(not key.is_empty() and issue(world,id,3),\"supply \"+str(id)):continue\n\t\tvar tickets:Variant=world.source_shop.inventory_tickets\n\t\tvar ticket:Dictionary=tickets.document.tickets.get(str(id),{})\n\t\tif not check(ticket.has(\"grants\"),\"ticket membership \"+str(id)):continue\n\t\tvar cat:String=tickets._candidates(ticket.grants,false).get(\"category\",\"\")\n\t\tif not check(not cat.is_empty(),\"resolved deck \"+str(id)):continue\n\t\tawait exercise(world,key,cat)\n\t\tprint(\"PLAY_TAP \",id,\" \",cat,\" \",world.inventory.get(key,0),\" \",failures.size(),\" \",world.hud.message_label.text.left(70))\n\t\tworld.hud._close_workspace()\n\t\tawait frames()\n" +raw[raw.index('\tworld.queue_free()'):]
(stages['base']/'tests/packs.gd').write_text(raw)
ok=[]
for part in range(5):
    ok.append(test("base","packs","GACHA_SHORTCUT_RESULT",['--retry-pack','--native-retry','--quick',str(part)],'gacha'+str(part)))
    if part==0:raw=raw.replace('print("PLAY_CATALOG ','print("CACHED_CATALOG ')
    (stages['base']/'tests/packs.gd').write_text(raw)
print("PAIR_JOB",ok)
assert all(ok)