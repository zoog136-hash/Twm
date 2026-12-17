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


pinned["trial"]="c55ecccb362cd559cacb3b1524207765c2f286ca"
ok=[]
for key in ['base','trial']:
    stage(key)
    raw=(work/(key+'-ref')/'tests/hunt_adena523_main_test.gd').read_text()
    raw=raw.replace('\twith_adena.dead = true',"\t# Compare actual positive and zero original adena channels using the\n\t# registered Main drop owner before committing the benchmark kill.\n\tw.set_process(false)\n\tw.field_population.set_process(false)\n\tw.rng.seed=761\n\tw._hunt_diamond_rng.seed=123\n\tvar before58:Array=[w.rng.state,w._hunt_diamond_rng.state]\n\tvar pop:Node=w.field_population\n\tpop._idle_drop_queue.clear()\n\tHUNT.DROPS._current_documents.clear()\n\tHUNT.DROPS._roll_memo.clear()\n\tHUNT.DROPS._definition_lru.clear()\n\tHUNT.DROPS._definition_ids.clear()\n\tSOURCE.release_caches()\n\tfor m58:TwilightMonster in [with_adena,without_adena]:\n\t\tif m58!=null:pop.IDLE_DROPS.append_kind(pop._idle_drop_queue,m58.loot_source_identity)\n\tvar steps:=0\n\twhile not pop._idle_drop_queue.is_empty() and steps<10000:\n\t\tpop._idle_prewarm_step()\n\t\tsteps+=1\n\tcheck(steps>0 and pop._idle_drop_queue.is_empty(),\"idle drain\")\n\tcheck(before58==[w.rng.state,w._hunt_diamond_rng.state],\"idle preserves both RNG\")\n\tvar previous58:Array=w.ground_loot.records.keys()\n"+'\twith_adena.dead = true').replace('\tevidence["paid"]',"\tvar gains:Array=[]\n\tvar diamonds58:=0\n\tfor rid: Variant in w.ground_loot.records:\n\t\tif previous58.has(rid):continue\n\t\tvar rec58:Dictionary=w.ground_loot.records[rid]\n\t\tif rec58.item_name==\"다이아\":diamonds58+=int(rec58.quantity)\n\t\tgains.append([rec58.item_name,rec58.quantity])\n\tprint(\"PLAY_GAIN \",with_adena.source_m_npc_id,\" \",w.gold-before,\" \",diamonds58,\" \",gains.size(),\" \",JSON.stringify([gains,str(w.rng.state),str(w._hunt_diamond_rng.state)]).sha256_text().left(24))\n\tcheck(diamonds58>=1 and diamonds58<=10,\"one real wallet award\")\n\tvar after58:int=w._hunt_diamond_rng.state\n"+'\tevidence["paid"]').replace('\t\tcheck(int(w.gold) == before,','\t\tcheck(w._hunt_diamond_rng.state==after58,"unpaid actor gives no new wallet reward")\n\t\tcheck(int(w.gold) == before,')
    (stages[key]/'tests/reward58.gd').write_text(raw)
    ok.append(test(key,'reward58','HUNT_ADENA523_RESULT',[]))
print("PAIR_JOB",ok)
assert all(ok)
