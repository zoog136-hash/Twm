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
for key in ['base','after']:
    p=stages[key]/'scripts/skills/skill_service.gd'
    orig=p.read_text()
    src=orig.replace('\t\t\t\tvar power: int = int(child.get("base",0))','\t\t\t\tvar before68:int=world.rng.state\n\t\t\t\tvar nodes68:int=int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT))\n\t\t\t\tvar power: int = int(child.get("base",0))',1)
    start=src.index('func approx_cast_child(')
    assert src.index('var before68:')>start
    src=src[:start]+src[start:].replace('\t\t\t\tdeal_damage(hit_skill, target)','\t\t\t\tdeal_damage(hit_skill, target)\n\t\t\t\tprint("PLAY_ROLL ",target.damage_hit_count," ",before68," ",world.rng.state," ",world.last_monster_hit_feedback.get("critical")," ",world.last_monster_hit_feedback.get("critical_original")," ",int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT))-nodes68)',1)
    p.write_text(src)
    raw=(work/(key+"-ref")/"tests"/(case+".gd")).read_text()
    raw=raw[:raw.index("func audit_child_hits()")]+"func audit_child_hits() -> void:\n\tvar service = world.original_skills\n\tvar owner: String = \"multi_hit_probe\"\n\tvar target: TwilightMonster = spawn(1000000000)\n\tvar crit_warm:bool = \"--critical-warmup\" in OS.get_cmdline_user_args()\n\tvar rate:float = world._critical_chance(world._player_critical_rate(\"magic\"),target.critical_resistance)\n\tcheck(rate>0,\"real magical critical chance\")\n\tvar normal:int=0\n\tvar warm:int=0\n\tvar four:int=0\n\tvar sample:=RandomNumberGenerator.new()\n\tfor k:int in range(1,5001):\n\t\tsample.seed=k\n\t\tif sample.randf() < rate:\n\t\t\tif warm==0:warm=k\n\t\telif normal==0:normal=k\n\t\tsample.seed=k\n\t\tsample.randi_range(1,6)\n\t\tsample.randi_range(1,6)\n\t\tif sample.randf()<rate and four==0:four=k\n\t\tif warm>0 and normal>0 and four>0:break\n\tprint(\"PLAY_SEEDS \",rate,\" \",normal,\" \",warm,\" \",four,\" \",crit_warm)\n\tvar log68:Array=[]\n\tvar observer:=func(n:Node)->void:\n\t\tlog68.append([target.damage_hit_count,n.get_class(),str(n.get_path()),str(n.owner.get_path()) if n.owner!=null else \"\"])\n\tnode_added.connect(observer)\n\tvar single:Dictionary={\"effect\":\"damage\",\"base\":1,\"number\":0,\"sides\":1,\"attack_type\":\"magic\"}\n\tvar quad:Dictionary={\"effect\":\"damage\",\"base\":40,\"number\":2,\"sides\":6,\"attack_type\":\"magic\",\"hits\":4}\n\tworld.rng.seed = warm if crit_warm else normal\n\tservice.approx_cast_child(\"multi_hit_warmup\",single,target)\n\tprint(\"PLAY_PRE \",world.last_monster_hit_feedback,\" \",nodes(),\" \",log68.size())\n\tfor l:Variant in log68.slice(0,7):print(\"PLAY_NEW warm \",l)\n\tawait process_frame\n\tfor z:int in 3:\n\t\tlog68.clear()\n\t\tworld.rng.seed=four\n\t\tvar pre:=nodes()\n\t\tvar hits:int=target.damage_hit_count\n\t\tvar serial:int=world.combat_vfx.emitted\n\t\tservice.approx_cast_child(owner,quad,target)\n\t\tprint(\"PLAY_QUAD \",z,\" \",nodes()-pre,\" \",target.damage_hit_count-hits,\" \",numbers_since(serial).size(),\" \",log68.size(),\" \",world.rng.state)\n\t\tfor l:Variant in log68.slice(0,7):print(\"PLAY_NEW \",z,\" \",l)\n\t\tcheck(target.damage_hit_count-hits==4,\"four actual hits\")\n\t\tawait process_frame\n\tnode_added.disconnect(observer)\n\tprint(\"TRACE_NODE_RESULT \",failures)\n\tworld.queue_free()\n\tawait process_frame\n\tquit(0 if failures.is_empty() else 1)\n\n"+raw[raw.index("func chain_nodes("):]
    raw=raw.replace('await audit_child_hits()','await audit_child_hits()\n\treturn')
    (stages[key]/'tests/child_trace.gd').write_text(raw)
    for alias,args in [('plain',[]),('crit',['--critical-warmup'])]:
        results.append(test(key,'child_trace','TRACE_NODE_RESULT',args,alias))
    p.write_text(orig)
    assert p.read_bytes()==(work/(key+'-ref')/'scripts/skills/skill_service.gd').read_bytes()
print('PAIR_JOB',results)
assert all(results)
