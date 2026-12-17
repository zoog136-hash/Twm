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


pinned['after']='ed2e493eee9b23c7c44c43d554762e5a1907d279'
for key in ['base','after']:stage(key)
case="urakan523_main_test"
prior={}
source=(work/"after-ref"/"tests"/(case+".gd")).read_text()
for key in ['base','after']:
    parent='tests/multi_hit_skills523_main_test.gd'
    if not (stages[key]/parent).is_file():shutil.copyfile(work/(key+'-ref')/parent,stages[key]/parent)
    if key=='base':
        s=source.split('\tvar plate = service._urakan')[0]
    else:s=source
    world_file=stages[key]/"scripts/world.gd"
    prior[key]=world_file.read_bytes()
    original=world_file.read_text()
    for handler in ['_update_hud','_publish_timed_buff_hud']:
        signature='func '+handler+'() -> void:\n'
        assert original.count(signature)==1
        original=original.replace(signature,signature+'\tif has_meta("replay_count"): set_meta("calls'+handler+'",int(get_meta("calls'+handler+'",0))+1)\n')
    world_file.write_text(original)
    s=s.replace('world.rng.seed = 5','world.set_meta("replay_count",true)\n\tworld.rng.seed = 5').replace('metrics.mp = world.mp','metrics.mp = world.mp\n\tmetrics.hud = [world.get_meta("calls_update_hud",0),world.get_meta("calls_publish_timed_buff_hud",0)]')
    s=s.replace('metrics.tick_us = pulse_times','metrics.tick_us = pulse_times\n\tmetrics.hud_after = [world.get_meta("calls_update_hud",0),world.get_meta("calls_publish_timed_buff_hud",0)]')
    diag=s.replace('var budget: Dictionary', 'print("PLAY_DIRECT ",projected.get("source_direct523",{}).get("spell_id")," learned ",service.catalog.owned(service.catalog.record_for(prerequisite))," cost ",projected.get("items"))\n\tvar budget: Dictionary').replace('metrics.mp = world.mp','metrics.mp = world.mp\n\tprint("PLAY_INPUT ",uses," ",world.hud.message_label.text," ",metrics)')
    (stages[key]/'tests/urakan_trace.gd').write_text(diag)
    path=stages[key]/'tests/urakan_trace.gd'
    path.write_text(path.read_text().replace('var before: Array = service.targets(area,null)','print("PLAY_SIGHT ",world.player.global_position," ",mobs.map(func(t:TwilightMonster)->bool:return world._has_line_of_sight_world(world.player.global_position,t.global_position)), " ",mobs.map(func(t:TwilightMonster)->Vector2:return t.global_position))\n\tvar before: Array = service.targets(area,null)'))
results=[]
for tag in ['base','after']:
    results.append(test(tag,"urakan_trace","URAKAN_RESULT",[]))
for key in ['base','after']:
    original=work/(key+'-ref')/"scripts/world.gd"
    dst=stages[key]/"scripts/world.gd"
    dst.write_bytes(prior[key])
    assert dst.read_bytes()==original.read_bytes()
results.append(test("after",case,"URAKAN_RESULT",[]))

results.append(test("after","multi_hit_skills523_main_test","MULTI_HIT_SKILLS523_RESULT",[]))
assert all(results)
