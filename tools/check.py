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


def probe_idle(project,forced):
    gp=project/"scripts/loot/patch523_monster_drops.gd"
    d=gp.read_text()
    a=d.index("static func warm_item_step(")
    d=d[:a]+'''static var stats50:Dictionary={}
static var on50:=false
static var peak50:Array=[]
static var count50:=0
static var total50:=0
static var singles50:=0
static func record50(k:String,t:int) -> void:
	if on50:stats50[k]=int(stats50.get(k,0))+Time.get_ticks_usec()-t
static func took50(item_id:int,t:int,done:bool) -> void:
	on50=false
	var elapsed:=Time.get_ticks_usec()-t
	count50+=1
	total50+=elapsed
	if done:singles50+=1
	if peak50.size()<15 or elapsed>int(peak50[-1][0]):
		peak50.append([elapsed,item_id,done,stats50])
		peak50.sort_custom(func(x,y):return x[0]>y[0])
		if peak50.size()>15:peak50.pop_back()
static func report50() -> void:
	print("PLAY_IDLE ",count50," ",total50," ",singles50)
	for v: Array in peak50:print("PLAY_PEAK ",JSON.stringify(v))

'''+d[a:]
    for name,args in [('warm_item_step','item_id,budget_usec'),('_current_raw_definition','reference,native_only'),('_current_host_condition_admission','detail'),('_describe_item','item_id,native_only'),('_current_item_entry','item_id'),('graph_evidence_step','gacha_craft_id,budget_usec')]:
        start=d.index('static func '+name+'(')
        sig=d[start:d.index('\n',start)]
        suffix=sig.split('-> ')[-1][:-1]
        startop=('on50=true\n\tstats50={}\n\t' if name=='warm_item_step' else '')
        endop=('took50(item_id,clock50,res50)' if name=='warm_item_step' else 'record50("'+name+'",clock50)')
        mid='\n\t'+startop+'var clock50:=Time.get_ticks_usec()\n\tvar res50:'+suffix+'=_probe'+name+'('+args+')\n\t'+endop+'\n\treturn res50\n\n'
        d=d.replace(sig,sig+mid+sig.replace('func '+name,'func _probe'+name))
    d=d.replace('var ids: Array = reader.call("gacha_craft_ids",','var clock51:=Time.get_ticks_usec()\n\t\tvar ids: Array = reader.call("gacha_craft_ids",').replace('if ids.is_empty():\n\t\t\twarm_item','record50("discover",clock51)\n\t\tif ids.is_empty():\n\t\t\twarm_item')
    gp.write_text(d)
    rp=project/"scripts/resources/current523_definition_rows.gd"
    r=rp.read_text()
    for name,args in [('_store','table'),('related','table,foreign_key,id'),('row','table,id'),('_column_data','store,position')]:
        start=r.index('static func '+name+'(')
        sig=r[start:r.index('\n',start)]
        suffix=sig.split('-> ')[-1][:-1]
        key='table' if name!='_column_data' else 'str(store.get("name","column"))'
        mid='\n\tvar clock55:=Time.get_ticks_usec() if measure55 else 0\n\tvar res55:'+suffix+'=_probe55'+name+'('+args+')\n\tif measure55:\n\t\tvar us55:=Time.get_ticks_usec()-clock55\n\t\tif us55>=1000: print("PLAY_LINK ", "'+name+' ", '+key+'," ",us55)\n\treturn res55\n\n'
        r=r.replace(sig,sig+mid+sig.replace('func '+name,'func _probe55'+name))
    rp.write_text(r+'\nstatic var measure55:=false\n')
    field=project/"scripts/maps/field_population.gd"
    f=field.read_text()
    if forced:f=f.replace('if FRAME_HITCH.now() - started >= DROP_PREWARM_LOADING_USEC:','if FRAME_HITCH.now() - started >= 0:')
    field.write_text(f)
    text=Path('tests/field_hotspot_landing_main_test.gd').read_text()
    body='''	const D=preload("res://scripts/loot/patch523_monster_drops.gd")
	var p50:Node=world.field_population
	print("PLAY_LIVE_QUEUE ",p50._idle_drop_queue.size()," ",p50._preadmit_records.size())
	D._current_documents.clear()
	D._roll_memo.clear()
	D._definition_lru.clear()
	D._definition_ids.clear()
	p50._idle_drop_queue.clear()
	p50._idle_ground_queue.clear()
	p50._idle_ground_seen.clear()
	var cat50=world.patch523_npc_spells.catalog
	var visited50: Dictionary={}
	for spot50: Vector2 in [world.player.global_position,field.coordinates.to_world(Vector2(33267,32414)),field.coordinates.to_world(Vector2(33440,32789))]:
		p50._preadmit_active_kinds(spot50)
		for nm50: String in p50._preadmit_records:
			if visited50.has(nm50):continue
			visited50[nm50]=true
			p50._queue_idle_drop(p50._preadmit_records[nm50],{},cat50)
	check(p50._idle_drop_queue.size()>0,"actual queued items")
	print("PLAY_RECORDED ",visited50.size())
	const R=preload("res://scripts/resources/current523_definition_rows.gd")
	print("PLAY_RELEASE ",R.release_caches())
	R.measure55=true
	var spans:Array=[]
	print("PLAY_ENTER ",p50.last_drop_prewarm," ",p50._idle_drop_queue.size())
	var state50:int=world.rng.state
	while not p50._idle_drop_queue.is_empty() and spans.size()<30000:
		var instant:=Time.get_ticks_usec()
		p50._idle_prewarm_step()
		spans.append(Time.get_ticks_usec()-instant)
		if spans.size()%50==0:await process_frame
	spans.sort()
	print("PLAY_STEPS ",spans.size()," ",spans.slice(-10)," ",world.rng.state==state50)
	R.measure55=false
	D.report50()
'''
    text=text.replace('\tvar holds: Array=[]',body+'\tvar holds: Array=[]')
    (project/'tests/replay50.gd').write_text(text)
stage("base")
probe_idle(stages['base'],True)
ok=test('base','replay50','HUNT_LIVE_RESULT',['--live-hunt'])
assert ok
