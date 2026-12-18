import subprocess, os, sys, json, hashlib, traceback, shutil
from pathlib import Path
from replay_523 import stage, engine, stages, work, temp, pack, pinned, launch, cli
pinned['base']='1c6c6a145a978a125175c719764498d87d1a77f8'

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



pinned['trial']='86bc8d1df2646c167c9247dbe293b614b237d114'
stage('trial')
root=stages['trial']

def patch(p,old,new):
    path=root/p
    data=path.read_text()
    assert data.count(old)==1,(p,old)
    path.write_text(data.replace(old,new))

import time
source=work/'trial-ref'
sys.path.insert(0,str(source/'tools/boot'))
import prepare_private_startup as prep
opts=work/'options.json'
opts.write_text(json.dumps(prep.make_options(pack)))
script=(source/'tools/boot/benchmark_full_startup.gd').read_text()
needle='\n\t_write()\n\nfunc _probe_movement'
assert script.count(needle)==1
script=script.replace(needle,'\n\tprint("PLAY_SNAPSHOT",true)\n\tawait _field_check(world)'+needle)
script+='\n'+"func _field_check(world:Node)->void:\n\tvar pop:Node=world.field_population\n\tvar Hitch:Script=load(\"res://scripts/boot/frame_hitch_log.gd\")\n\tvar def:Script=load(\"res://scripts/resources/current523_definition_rows.gd\")\n\tvar drops:Script=load(\"res://scripts/loot/patch523_monster_drops.gd\")\n\tHitch.enabled=true\n\tprint(\"PLAY_BOOT \",Engine.get_meta(\"rel\",{}),\" memory=\",OS.get_static_memory_usage(),\" peak=\",OS.get_static_memory_peak_usage())\n\tprint(\"PLAY_BEFORE \",world.active_map_id,\" prewarm=\",pop.last_drop_prewarm,\" def=\",def.relation_disk_reads)\n\tseed(1789)\n\tworld.rng.seed=1789\n\tvar before:=Time.get_ticks_usec()\n\tvar entry:Dictionary=world.content523_enter_land(4,[33265,32412,33269,32416],world.ITEM523_TELEPORT_WAIVE)\n\tprint(\"PLAY_TRAVEL \",Time.get_ticks_usec()-before,\" \",entry,\" prewarm=\",pop.last_drop_prewarm)\n\tif not _check(entry.ok,\"natural_travel\"):return\n\tvar intervals:Array=[]\n\tvar chosen:Node=null\n\tvar eligible:Dictionary={}\n\tfor i in 200:\n\t\tvar mark:=Time.get_ticks_usec()\n\t\tawait process_frame\n\t\tintervals.append(Time.get_ticks_usec()-mark)\n\t\tif i<85:continue\n\t\tfor slot:Dictionary in pop.slots:\n\t\t\tvar m:Variant=slot.get(\"monster\")\n\t\t\tif not is_instance_valid(m) or m.dead or not m.visible:continue\n\t\t\tvar id:int=int(m.loot_source_identity.get(\"source_npc_id\",-1))\n\t\t\teligible[id]=true\n\t\t\tif id==356:\n\t\t\t\tchosen=m\n\t\t\t\tbreak\n\t\tif chosen!=null:break\n\tprint(\"PLAY_FIELD \",eligible.keys(),\" counts=\",pop.slots.size(),\" idle=\",Engine.get_meta(\"warm\",[]).size(),\" hp=\",world.hp)\n\tif not _check(chosen!=null,\"real target 356\"):return\n\tvar old:Array=[world.gold,world.level,world.experience]\n\tvar previous:Array=world.ground_loot.records.keys()\n\tworld.rng.seed=1117\n\tworld._hunt_diamond_rng.seed=479\n\tseed(1789)\n\tvar known:bool=drops.membership_cached(356)\n\tHitch._details.clear()\n\tvar t:=Time.get_ticks_usec()\n\tchosen.take_damage(int(chosen.hp)+1)\n\tvar spent:=Time.get_ticks_usec()-t\n\tvar parts:Dictionary={}\n\tfor part:String in Hitch._details:\n\t\tif part.begins_with(\"kill.\") or part.begins_with(\"drop.\"):parts[part]=Hitch._details[part][0]\n\tvar goods:Array=[]\n\tfor rid:Variant in world.ground_loot.records:\n\t\tif previous.has(rid):continue\n\t\tvar row:Dictionary=world.ground_loot.records[rid]\n\t\tgoods.append([row.item_name,row.quantity])\n\tvar result:Array=[goods,str(world.rng.state),str(world._hunt_diamond_rng.state),world.gold-old[0],world.level-old[1],world.experience-old[2]]\n\tvar hash9:=JSON.stringify(result).sha256_text().left(24)\n\tawait process_frame\n\tvar wall:=Time.get_ticks_usec()-t\n\tintervals.append(wall)\n\tprint(\"PLAY_KILL \",known,\" \",spent,\" \",wall,\" \",result[3],\" \",result[4],\" \",result[5],\" \",goods,\" \",hash9)\n\tprint(\"PLAY_KILL_PARTS \",JSON.stringify(parts))\n\tfor i in 125:\n\t\tvar mark:=Time.get_ticks_usec()\n\t\tawait process_frame\n\t\tintervals.append(Time.get_ticks_usec()-mark)\n\tvar costs:Array=Engine.get_meta(\"warm\",[])\n\tvar first:int=costs.front() if not costs.is_empty() else -1\n\tcosts.sort()\n\tintervals.sort()\n\tprint(\"PLAY_NATURAL \",JSON.stringify({\"n\":intervals.size(),\"gt16\":intervals.filter(func(x):return x>16000).size(),\"gt50\":intervals.filter(func(x):return x>50000).size(),\"p95\":intervals[ceili(intervals.size()*0.95)-1],\"max\":intervals[-1],\"calls\":costs.size(),\"first\":first,\"max_describe\":costs.back() if not costs.is_empty() else -1,\"reads\":def.relation_disk_reads,\"memory\":OS.get_static_memory_usage(),\"peak\":OS.get_static_memory_peak_usage()}))\n"
(root/'tests/field_start.gd').write_text(script)
core='scripts/world.gd'
after=(root/core).read_text()
before=Path(core).read_text()
assert before.replace('preload("res://scripts/resources/current523_definition_rows.gd").release_caches()','preload("res://scripts/resources/current523_field_release.gd").release()')==after
patch('scripts/maps/idle_drop_read.gd','\t\tHitch.detail("drop.idle_describe", started)','\t\tif Engine.has_meta("warm"):Engine.get_meta("warm").append(Time.get_ticks_usec()-started)\n\t\tHitch.detail("drop.idle_describe", started)')
def sample(proc):
    info={}
    try:
        for line in Path('/proc/'+str(proc.pid)+'/status').read_text().splitlines():
            if line.startswith(('VmRSS:','VmSwap:','VmHWM:')):info[line.split(':')[0]]=int(line.split()[1])
        for line in Path('/proc/meminfo').read_text().splitlines():
            if line.startswith(('SwapTotal:','MemAvailable:')):info[line.split(':')[0]]=int(line.split()[1])
    except (OSError,ValueError):pass
    return info
ok=[]
for label,code,phase in [('base',before,'first'),('trial',after,'first'),('trial',after,'next'),('base',before,'next')]:
    script_text=code.replace('func _release_idle_original_models() -> void:\n','''func _release_idle_original_models() -> void:
	const View = preload("res://scripts/resources/current523_definition_rows.gd")
	var incoming := View._relations.keys()
	Engine.set_meta("warm",[])
	var instant := Time.get_ticks_usec()
''').replace('\t# The shop model stays loaded (source523_shop_runtime','''	var us:=Time.get_ticks_usec()-instant
	var kept: Dictionary={}
	for k:String in View._relations:
		if k.get_slice(":",0) in View.ENCOUNTER_RELATIONS:continue
		var r:Dictionary=View._relations[k]
		kept[k]=r.get("keys",[]).size()*8+(r.get("rows",[]).size()+r.get("starts",[]).size())*4
	Engine.set_meta("rel",{"count":int(Engine.get_meta("round",0))+1,"in":incoming.size(),"kept":kept,"us":us})
	Engine.set_meta("round",int(Engine.get_meta("round",0))+1)
	# The shop model stays loaded (source523_shop_runtime''')
    (root/core).write_text(script_text)
    folder=work/(label+'-'+phase)
    if phase=='next':
        shutil.copytree(work/'saved',folder)
    else:folder.mkdir()
    env=dict(os.environ,TWILIGHT_ENTRY_OPTIONS=str(opts),TWILIGHT_ENTRY_RESULT=str(folder/'result.json'),TWILIGHT_FULLSTARTUP_CONDITION=phase,TWILIGHT_FULLSTARTUP_MOVEMENT_PROBE='1',XDG_DATA_HOME=str(folder/'data'),XDG_CONFIG_HOME=str(folder/'config'),XDG_CACHE_HOME=str(folder/'cache'))
    log=folder/'trace.log'
    with log.open('w') as out:
        proc=subprocess.Popen([str(engine),'--headless','--path',str(root),*cli("field_start")],cwd=root,env=env,stdout=out,stderr=subprocess.STDOUT)
        samples=[]
        start=time.monotonic()
        while proc.poll() is None:
            if time.monotonic()-start>640:
                proc.kill()
                raise TimeoutError('field')
            m=sample(proc)
            if m.get('VmRSS',0)>0:samples.append(m)
            time.sleep(0.18)
    lines=log.read_text().splitlines()
    for line in lines:
        if line.startswith(('PLAY_','FULLSTARTUP','SCRIPT ERROR','ERROR:')):print('PLAY',label,phase,line[:780])
    if samples:
        print("PLAY",label,phase,'RSS_KiB peak rss_near_end maxswap swaptotal headroom',max(x.get("VmHWM",0) for x in samples),samples[-3 if len(samples)>3 else 0]['VmRSS'],max(x.get("VmSwap",0) for x in samples),samples[0].get("SwapTotal"),min(x.get("MemAvailable",999999999) for x in samples))
    if not any('PLAY_ENTER' in s or 'PLAY_BOOT ' in s for s in lines):raise RuntimeError('check startup errors')
    if label=='base' and phase=='first':
        shutil.copytree(folder,work/'saved')
    ok.append(proc.returncode==0 and any(s.startswith("PLAY_NATURAL ") for s in lines) and not any(s.startswith(('ERROR:','SCRIPT ERROR')) for s in lines))
print("PAIR_JOB",ok)
assert all(ok)
