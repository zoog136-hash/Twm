import subprocess, os, sys, json, hashlib, traceback, shutil
from pathlib import Path
from replay_523 import stage, engine, stages, work, temp, pack, pinned, launch, cli
pinned['base']='5be8ecf3832270adfdb0e6a0aadf63e779842061'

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
case="card_gacha_fusion_shortcut_main_test"
def supply(name):
    path=stages["base"]/("tests/"+name+".gd")
    if not path.is_file():shutil.copyfile(work/"base-ref"/("tests/"+name+".gd"),path)
    return path
supply("card_gacha_pack_flip_test")
result=[]
result.append(test("base",case,"GACHA_SHORTCUT_RESULT",["--retry-pack","--native-retry","--quick"]))
result.append(test("base","card_gacha_pack_flip_test","CARD_GACHA_FLIP_RESULT",[]))
result.append(test("base","source523_ticket_hud_publish_test","SOURCE523_TICKET_HUD_PUBLISH_RESULT",[]))
result.append(test("base",case,"GACHA_SHORTCUT_RESULT",["--retry-pack","--native-retry","--quick","--block-retry"],"writing"))
print("PAIR_JOB RESULTS",result,flush=True)
assert all(result)
