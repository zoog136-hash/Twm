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
raw=raw[:raw.index('\tvar only:=')] + "\tvar allp:Dictionary={}\n\tvar bagsav:Dictionary=world.inventory\n\tvar instsav:Dictionary=world.item_instances\n\tfor id:int in [132693,132703,132823,133573,133583,133593,133603,141183,141193,141853,142303,142313,143873,143883,149741,149751,151513,153793,153803,154674,155103,155113,155553,160033,160043,160583,160593,162282,162292,163414,163424,166994,167004,167014,167024,167034,167044,167454,167993,168034,168272,168282,168484,171514,171524,171534,171544,172063,172133,172963,172973,172983,172993,173384,173394,173404,173414,173444,173494,175722,175732,175742,175752,175762,175772,175782,176832,178463,178473,178483,178493,179414,179424,179434,179444,179771,179781,179791,179801,179841,179851,179861,179871,179881,179891,179901,180693,180703,180713,180723,181043,181053,181063,181073,181603,181613,181623,181633,182933,182943,182953,182963,183042,183052,183062,183072,183821,183831,183841,183851,184512,184522,184532,186631,186641,186651,186661,186922,186932,186942,186952,191064,191074,191084,191094,191808,191818,192131,192504,192514,192634,193093,193103,193223,194194,194204,194214,194224,194563,194573,195832,196138,196681,196691,198514,199213,199832,199842,200438,200448,200498,200608,200914,202142,203681,203691,204378,204648,206411,208422,208442,210873,210883,212441,212451,220081,220091,221853,221863,223862,223872,227668,227678,229162,229172,233198,233208,236233,236514,236848,236858,237491,237501,239951,243518,246363,246373,250682,250692,251072,251082,251592,251622,251672,251712,254952,256754,259948,259958,266698,266708,267612,267622,268602,268612,268858,268868,272983,273013,273043,273053,273073,273561,277352,277362,278342,278344,278352,281221,281251,281261,281371,281381,281983,281993,282493,282503,286804,288162,288172,288612,288622,289054,289064,289144,289154,292732,292742,293811,294648,294658,294668,294678,295234,295244,295254,295264,295274,295284,295294,295394,295404,295424,295434,295921,295931,295941,295951,299742,299752,299762,299772,300491,300501,300941,300951,301522,301532,301542,301552,302121,302131,302141,302151,302651,304578,304588,304598,304608,304618,304628,305431,305441,305871,305881,308021,308031,308071,308081,309834,309844,309854,309864,310604,312924,312934,312944,312954,312964,312974,312984,312994,313084,313094,313134,313174,313184,313194,314163,315003,315013,315023,315033,315043,315053,315801,315811,316241,316251,318561,318571,318581,318591,320214,320583,320593,321042,321052,322328,322338,322348,322358,322368,322378,324553,325192,325202,325212,325222,325432,325442,325563,325643,325762,325772,325782,325792,325802,325812,326723,326733,326743,328384,328394,328404,328414,328424,328434,329078,329088,329108,329118,329128,329138,329158,329168,329178,329188,332044,332054,332064,332074,332284,332294,332851,333601,333611,333621,334302,334311,335162,335222,337332,338813,338823,338833,340354,341194,341254,343414,343424,343654,344094,344104,344114,346551,346561,346571,346581,346591,346601,346611,346621,346641,346651,346661,346958,346968,346978,348878,348888,349098,349188,349208,350994,351671,351681,351691,351834,351894,357972,358353,358363,358573,358812,358872,359163,359173,359183,361062,361072,361082,361092,361102,361112,361122,361132,361152,361162,361172,361302,361372,361382,361392,364594,365884,365894,365904,367152,367162,367362,368072,368912,368972,369492,374614]:\n\t\tvar verdict:=\"supply\"\n\t\tif issue(world,id,3):\n\t\t\tfor uid:String in world.item_instances:\n\t\t\t\tif instsav.has(uid):continue\n\t\t\t\tvar key:=str(world.item_instances[uid].get(\"name\",\"\"))\n\t\t\t\tvar q:Dictionary=world.source_shop.inventory_tickets._quote(key,{},false,false,uid)\n\t\t\t\tverdict=\"pass\" if q.get(\"ok\",false) else str(q.get(\"message\",q.get(\"error\",\"reject\"))).left(50)\n\t\t\t\tbreak\n\t\tworld.inventory=bagsav\n\t\tworld.item_instances=instsav\n\t\tallp.get_or_add(verdict,[]).append(id)\n\tfor k:String in allp:\n\t\tfor j:int in range(0,allp[k].size(),80):print(\"PLAY_QUOTES \",k,\" \",allp[k].slice(j,j+80))\n\tvar probes:Dictionary={\"133593\":\"변신\",\"133603\":\"마법인형\",\"181043\":\"변신\",\"181063\":\"마법인형\",\"200448\":\"마법인형\",\"302121\":\"성물\",\"361152\":\"변신\",\"361162\":\"마법인형\",\"361172\":\"성물\"}\n\tfor rawid:String in probes:\n\t\tvar id:=int(rawid)\n\t\tvar before:Dictionary=world.item_instances\n\t\tif not issue(world,id,3):\n\t\t\tprint(\"PLAY_SUPPLY_FAILED \",id)\n\t\t\tcontinue\n\t\tfor uid:String in world.item_instances:\n\t\t\tif before.has(uid):continue\n\t\t\tvar key:=str(world.item_instances[uid].get(\"name\",\"\"))\n\t\t\tprint(\"PLAY_PROBE \",id,\" \",key)\n\t\t\tif not key.is_empty():\n\t\t\t\tawait exercise(world,key,probes[rawid])\n\t\t\t\tprint(\"PLAY_END \",id,\" \",world.inventory.get(key,0),\" \",failures.size(),\" \",world.hud.message_label.text.left(96))\n\t\t\t\tworld.hud._close_workspace()\n\t\t\t\tawait frames()\n\t\t\tbreak\n" +raw[raw.index('\tworld.queue_free()'):]
(stages['base']/'tests/packs81.gd').write_text(raw)
ok=test("base","packs81","GACHA_SHORTCUT_RESULT",['--retry-pack','--native-retry','--quick'])
print("PAIR_JOB",ok)
assert ok