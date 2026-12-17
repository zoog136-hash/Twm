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


pinned['after']='c75a3a0d0906fed9cef82873dbbad47406480377'
for key in ['base','after']:stage(key)

case="multi_hit_skills523_main_test"
assert (work/("base-ref/tests/"+case+".gd")).read_bytes()==(work/("after-ref/tests/"+case+".gd")).read_bytes()
results=[]
for key in ['after','base']:
    results.append(test(key,case,"MULTI_HIT_SKILLS523_RESULT",[]))
for key in ['base','after']:
    src=(stages[key]/'tests'/(case+'.gd')).read_text()
    src=src.replace('var owner: String = "multi_hit_probe"','world.rng.seed = 1783\n\tvar owner: String = "multi_hit_probe"').replace('var nodes_before: int = nodes()\n\tvar memory_before: int = OS.get_static_memory_usage()\n\tservice.approx_cast_child(owner,','var extras: Dictionary={}\n\tnode_added.connect(func(n:Node)->void: extras[str(n.name)]=[n.get_class(),str(n.get_parent().name),str(n.get_script().resource_path if n.get_script()!=null else "")])\n\tvar nodes_before: int = nodes()\n\tvar memory_before: int = OS.get_static_memory_usage()\n\tservice.approx_cast_child(owner,').replace('var nodes_cast: int = nodes()','var nodes_cast: int = nodes()\n\tprint("PLAY_NODE_DELTA ",nodes_cast-nodes_before," ",extras)')
    assert 'PLAY_NODE_DELTA' in src
    (stages[key]/'tests/multi_fixed.gd').write_text(src)
    results.append(test(key,"multi_fixed","MULTI_HIT_SKILLS523_RESULT",[]))
    trace=src.replace('world.rng.seed = 1783','world.rng.seed = 1783').replace('var before_hits: int = target.damage_hit_count','''var log67:Array=[]
	var added67:=func(n:Node)->void:log67.append([str(n.name),str(n.get_parent().name),n.get_class(),str(n.get_script().resource_path if n.get_script()!=null else "")])
	node_added.connect(added67)
	for i67:int in 80:
		world.rng.seed=i67+1
		log67.clear()
		var size67:=nodes()
		service.approx_cast_child("probe67", {"effect":"damage","base":40,"number":2,"sides":6,"attack_type":"magic","hits":4}, target)
		if nodes()>size67:
			print("PLAY_REPRO ",i67+1," ",nodes()-size67," ",log67.slice(0,6))
			break
	node_added.disconnect(added67)
	world.queue_free()
	await process_frame
	print("TRACE_NODE_RESULT")
	quit()
	return
	var before_hits: int = target.damage_hit_count''')
    trace=trace.replace("await audit_child_hits()","await audit_child_hits()\n\treturn")
    (stages[key]/'tests/multi_origin.gd').write_text(trace)
    results.append(test(key,"multi_origin","TRACE_NODE_RESULT",[]))
print("PAIR_JOB full checks",results,flush=True)
assert all(results)
