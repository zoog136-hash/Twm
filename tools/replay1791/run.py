import json, re, os, math, sys, subprocess, shutil, hashlib, statistics, tempfile
from pathlib import Path
from collections import defaultdict
here=Path(__file__).parent
base="989d2c24b3e6446cd35068492f03878f7e1acaf2"
refs={'B':'7ae8dfd7526408caeab3e132f4dfdb72cbde8931','C':'7d6496620f7c92d0cfe7243fd43bddabcaae256d'}

tmp=Path(os.environ['RUNNER_TEMP'])
work=Path(tempfile.mkdtemp(dir=tmp))
engine=tmp/'Godot_v4.7.2-stable_linux.x86_64'
pack=tmp/'source523'
root=work/'game'
def git(*args):
    return subprocess.check_output(['git',*args])
assert git('rev-parse','HEAD').decode().strip()==base
print('PLAY environment',base,os.environ['GITHUB_RUN_ID'],os.environ['RUNNER_OS'],os.environ['RUNNER_ARCH'],subprocess.check_output([engine,'--version'],text=True).strip())
def launch(name,options):
    profile=work/name
    assert not profile.exists()
    env=dict(os.environ,XDG_DATA_HOME=str(profile/'data'),XDG_CONFIG_HOME=str(profile/'config'),XDG_CACHE_HOME=str(profile/'cache'))
    try:
        p=subprocess.run([engine,'--headless','--path',root,*options],cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=320)
    except subprocess.TimeoutExpired as exc:
        for s in (exc.stdout or b"").decode(errors="replace").splitlines()[-24:]:print("PLAY diagnostic timeout",name,s[:175])
        raise
    lines=p.stdout.splitlines()
    errors=[s for s in lines if 'SCRIPT ERROR' in s or 'Parse Error' in s or s.startswith('ERROR:')]
    if p.returncode or errors:
        print('PLAY errors',name,p.returncode,len(errors))
        for s in errors[:12]+[l for l in lines if l.startswith('ACTION ')]+lines[-10:]:print('PLAY diagnostic',s[:350])
    assert p.returncode==0 and not errors,name
    return lines
subprocess.run(['python3','tools/ci_core.py','--stage',root,'--prepare-only','--godot',engine,'--logs',work/'logs'],check=True)
launch('import',['--editor','--import','--quit'])
changed=set()
for tag,sha in refs.items():
    if sha!=base:
        subprocess.run(['git','fetch','--depth=1','--no-tags','--filter=blob:none','origin',sha],check=True)
        diff=git('diff','--name-only',base,sha).decode().splitlines()
        print('PLAY revision',tag,sha,diff)
        assert all(p.endswith('.gd') and p.startswith(('scripts/','tests/')) for p in diff)
        changed.update(diff)
def set_candidate(tag):
    for path in changed:
        if path.startswith("scripts/"):
            (root/path).write_bytes(git("show",(base if tag=="A" else refs["B"])+":"+path))
    (root/"scripts/ai_users/ai_user_source_body.gd").write_bytes(git("show",base+":scripts/ai_users/ai_user_source_body.gd"))
    instrument_drops()
    patch(gp,'static var _pending: Dictionary = {}','''static var _pending: Dictionary = {}
static var observed_join:=0
static var parked: Array=[]
static var saturated:=false

static func occupy_slot(index: int) -> void:
	var t:=Time.get_ticks_usec()
	OS.delay_msec(1050)
	print("OBS PARK ",index," ",t," ",Time.get_ticks_usec())

static func park_once() -> void:
	if not saturated or not parked.is_empty():return
	for n: int in 2:parked.append(WorkerThreadPool.add_task(occupy_slot.bind(n),true,"measure busy worker"))
''')
    patch(gp,'if not _pending.has("freeze"): _pending["freeze"] = [[_pending.result, 0]]','if not _pending.has("freeze"):\n\t\tpark_once()\n\t\t_pending["freeze"] = [[_pending.result, 0]]')
    patch(gp,'var builder: Dictionary = _builder(gacha_craft_id)','var fresh_begin:=Time.get_ticks_usec()\n\tvar builder: Dictionary = _builder(gacha_craft_id)')
    patch(gp,'return _keep(builder).duplicate(false)','''var built:=Time.get_ticks_usec()
	var kept:=_keep(builder).duplicate(false)
	print("OBS SOURCE ",Engine.get_process_frames()," ",gacha_craft_id," ",fresh_begin," ",built-fresh_begin," ",Time.get_ticks_usec()-built)
	return kept''')
    patch(dp,'var detail: Variant = reader.call("describe",item_id,false)','''var prior_join:=GACHA_GRAPHS.observed_join
	var detail: Variant = reader.call("describe",item_id,false)
	if item_id==754:
		var total:=Time.get_ticks_usec()-read_start
		var join:=GACHA_GRAPHS.observed_join-prior_join
		print("OBS READ ",Engine.get_process_frames()," ",item_id," ",read_start," ",total," ",join," ",total-join)''')
    if tag=='B':
        patch(gp,'var task := WorkerThreadPool.add_task','print("OBS SUBMIT ",Engine.get_process_frames()," ",id," ",Time.get_ticks_usec())\n\tvar task := WorkerThreadPool.add_task')
        patch(gp,'\t_freeze(graph)\n\tanswers.append(inspect.call(graph))','''	var work_start:=Time.get_ticks_usec()
	_freeze(graph)
	var frozen:=Time.get_ticks_usec()
	answers.append(inspect.call(graph))
	print("OBS WORK ",work_start," ",frozen-work_start," ",Time.get_ticks_usec()-frozen)''')
        patch(gp,'if WorkerThreadPool.wait_for_task_completion(job.task) != OK or answers.size() != 1: return','''var ready:=WorkerThreadPool.is_task_completed(job.task)
	var wait_from:=Time.get_ticks_usec()
	var success:=WorkerThreadPool.wait_for_task_completion(job.task)
	var waited:=Time.get_ticks_usec()-wait_from
	observed_join+=waited
	print("OBS JOIN ",Engine.get_process_frames()," ",job.id," ",wait_from," ",waited," ",ready)
	if success!=OK or answers.size()!=1:return''')
    if tag!='B':patch(gp,'static var _pending: Dictionary = {}','static var _pending: Dictionary = {}\nstatic var _finishing: Dictionary = {}')
    else:
        patch(gp,'var canonical := _keep(job.builder)','var canonical := _keep(job.builder)\n\tprint("HANDOFF ",Engine.get_process_frames()," ",job.id," ",answers[0].missing.size()," ",answers[0].exclusions.size())')
    if tag=='C':
        patch(gp,'if not _pending.has("freeze"): _pending["freeze"] = {}','if not _pending.has("freeze"):\n\t\t\tpark_once()\n\t\t\t_pending["freeze"] = {}')
        patch(gp,'while not build_step(gacha_craft_id, 0x7fffffff): pass','''var asked:=Time.get_ticks_usec()
		var in_walk:=_pending.has("freeze")
		var source_done: bool=_pending.finished
		while not build_step(gacha_craft_id, 0x7fffffff): pass
		print("OBS RESUME ",Engine.get_process_frames()," ",gacha_craft_id," ",in_walk," ",source_done," ",Time.get_ticks_usec()-asked)''')
        patch(gp,'if _pending.has("book_step"):','if budget_usec==0x7fffffff:print("OBS SOURCE_REST ",Engine.get_process_frames()," ",gacha_craft_id," ",Time.get_ticks_usec()-started)\n\tif _pending.has("book_step"):')
    patch("scripts/ai_users/ai_user_source_body.gd","var configured: bool = preview.configure","var body_begin:=Time.get_ticks_usec()\n\tvar configured: bool = preview.configure")
    patch("scripts/ai_users/ai_user_source_body.gd","input_wait = []","print(\"BODY \",JSON.stringify([Engine.get_process_frames(),Time.get_ticks_usec()-body_begin,configured,preview.source_selection_status.get(\"sprite_id\",-1),preview.source_selection_status.get(\"role_actions\",{})]))\n\tinput_wait = []")
def patch(path,old,new,all_matches=False):
    p=root/path
    s=p.read_text()
    assert s.count(old)==1 or (all_matches and old in s), (old,s.count(old))
    p.write_text(s.replace(old,new))
shop='tests/merchant_cart_weight_main_test.gd'
cards='tests/card_gacha_fusion_shortcut_main_test.gd'
def include(test):
    p=root/test
    p.parent.mkdir(exist_ok=True,parents=True)
    if p.is_file():return
    shutil.copyfile(test,p)
    for rel in re.findall(r'res://(tests/[A-Za-z_0-9/]+\.gd)',p.read_text()):
        if Path(rel).is_file():include(rel)
def stats(values):
    v=sorted(values)
    return [len(v),round(statistics.mean(v)/1000,2),round(statistics.median(v)/1000,2),round(v[math.ceil(len(v)*.95)-1]/1000,2),round(max(v)/1000,2),sum(x>16000 for x in v),sum(x>50000 for x in v)]

include("tests/qa_class_selection.gd")
if os.environ['TRIAL']=='audit':
    for path in changed:
        (root/path).parent.mkdir(exist_ok=True,parents=True)
        (root/path).write_bytes(git("show",refs["B"]+":"+path))
    for index,test in enumerate(["tests/gacha_craft_graph_cache_test.gd","tests/drop_idle_prewarm_main_test.gd"]):
        include(test)
        lines=launch('owner'+str(index),['--script','res://'+test,'--','--source523-pack='+str(pack),'--pack='+str(pack/'ui')])
        outputs=[line for line in lines if line.startswith(('GACHA_CRAFT_GRAPH_CACHE_RESULT ','DROP_IDLE_PREWARM_RESULT '))]
        print('PLAY owner',test,str(outputs)[:1500])
        assert outputs and 'not installed' not in outputs[0] and '"failures":[]' in outputs[0].replace(' ','')

action='tests/first_touch_pickup.gd'
shutil.copyfile(here/'attack.txt',root/action)
def play(name,extra):
    lines=launch(name,['--script','res://'+action,'--','--source523-pack='+str(pack),'--pack='+str(pack/'ui'),'--mode=direct','--phone=1','--land=4','--x=33267','--y=32414']+extra)
    v={'trace':defaultdict(list),'graphs':[]}
    for line in lines:
        if line.startswith("OBS "):print('PLAY obs',name,line[4:])
        if line.startswith('HANDOFF '):print('PLAY handoff',name,line[8:])
        if line.startswith('BODY '):
            body=json.loads(line[5:])
            assert body[2] and body[3]>0
            v.setdefault('bodies',[]).append(body)
            print('PLAY body',name,line[5:])
        if line.startswith('MEASURE '):
            marks=json.loads(line[8:])
            v['marks']=marks
            for i in range(0,len(marks),25): print('PLAY marks',name,json.dumps(marks[i:i+25],separators=(',',':')))
        if line.startswith('SLOW '):print('PLAY slow',name,line[5:][:2050])
        if line.startswith('CLAIM '):
            claim=json.loads(line[6:])
            if claim[0]==1:print('PLAY claim',name,claim)
        if line.startswith('COMPLETE '):
            cost,ticks,sig=json.loads(line[9:])
            print('PLAY complete',name,cost,len(ticks),sum(ticks),sig)
            v['trace']['work'].append(cost)
            v['trace']['ready'].append(sum(ticks))
            v['trace']['slices'].extend(ticks)
        if line.startswith('TRACE '):
            item,phase,cost,done=json.loads(line[6:])
            v['trace'][phase].append(cost)
            v['trace']['all'].append(cost)
            if item in [455,754,6161]:v['trace'][str(item)].append(cost)
        if line.startswith('GRAPH '):v['graphs'].append(line)
        if line.startswith("ACTION "):
            print("PLAY",name,line[:820])
            if line.startswith(("ACTION outcome ","ACTION elapsed ","ACTION floor ","ACTION definitions ","ACTION cachekey ","ACTION encoding ","ACTION itemcheck ")):v[line.split()[1]]=json.loads(line.split(' ',2)[2])
        if line.startswith(('IDLE ','FRAMES ','FOLLOW ')):
            k,val=line.split(' ',1)
            v[k]=json.loads(val)
            print('PLAY',name,k,stats(v[k]))
            print("PLAY series",name,k,','.join(map(str,v[k])))
    return v

patch("scripts/world.gd","var hit_chance: float = _normal_attack_hit_chance(target, attack_kind)","var hit_chance: float = _normal_attack_hit_chance(target, attack_kind)\n\tif has_meta(\"test_roll\"):rng.state=get_meta(\"test_roll\")")
patch("scripts/world.gd","var earned: Array[Dictionary] = LOOT_DROP.roll_detailed","if has_meta(\"test_roll\"):rng.seed=1791\n\tvar earned: Array[Dictionary] = LOOT_DROP.roll_detailed")

dp="scripts/loot/patch523_monster_drops.gd"
gp="scripts/resources/current523_gacha_craft_data.gd"
ip="scripts/maps/idle_drop_read.gd"
hp="scripts/boot/frame_hitch_log.gd"
def instrument_drops():
    patch(dp,'static var _warm_graph_ids: Dictionary = {}','''static var _warm_graph_ids: Dictionary = {}
static var memo_writer: Dictionary={}
static var probing:=false
static var marks: Array=[]
static var reading:=0
static var previous_end:=0
static var previous_item:=0
static var initial_resume: Dictionary={}
static func mark(label: String,npc: int,item_id: int,cost: int) -> void:
	if probing and marks.size()<320:marks.append([Engine.get_process_frames(),label,npc,item_id,cost])
''')
    patch(dp,'if not memo.has("admission"): memo.admission = _current_host_condition_admission(detail)','if not memo.has("admission"):\n\t\tmemo.admission = _current_host_condition_admission(detail)\n\t\tmemo_writer[id]="bind"')
    patch(dp,'entry[2]["admission"] = _current_host_condition_admission(entry[0])','entry[2]["admission"] = _current_host_condition_admission(entry[0])\n\t\tmemo_writer[str(item_id)]="warm"')
    patch(dp,'var entry: Array = _current_item_entry(int(raw.ItemClassID))','''reading=npc_id
			var read_us:=Time.get_ticks_usec()
			var entry: Array = _current_item_entry(int(raw.ItemClassID))
			if probing and Time.get_ticks_usec()-read_us>400:mark("doc",npc_id,int(raw.ItemClassID),Time.get_ticks_usec()-read_us)''')
    patch(dp,'var detail: Variant = reader.call("describe",item_id,false)','''var read_start:=Time.get_ticks_usec()
	var detail: Variant = reader.call("describe",item_id,false)
	if probing and Time.get_ticks_usec()-read_start>300:mark("original",reading,item_id,Time.get_ticks_usec()-read_start)''')
patch(ip,'var done := Drops.warm_item_step(item_id, budget_usec)','''var npc:=int(job.identity.source_npc_id)
		Drops.reading=npc
		var phase: String="read"
		if Drops._warm_graph_ids.has(item_id):
			var graph: int=int(Drops._warm_graph_ids[item_id][0])
			if Drops.GACHA_GRAPHS.cached_graph(graph)!=null:phase="evidence"
			elif Drops.GACHA_GRAPHS._pending.has("freeze") or not Drops.GACHA_GRAPHS._finishing.is_empty():phase="freeze"
			else:phase="build"
		var key: String=str(npc)+"-"+str(item_id)+"-"+phase
		var first: bool=not Drops.initial_resume.has(key)
		var begin:=Time.get_ticks_usec()
		var done := Drops.warm_item_step(item_id, budget_usec)
		var end:=Time.get_ticks_usec()
		if Drops.probing:
			if phase!="read" and first and Drops.previous_item==item_id:Drops.mark(phase+"_gap",npc,item_id,begin-Drops.previous_end)
			if not done and first or end-begin>=3500 or phase!="read" and done:Drops.mark(phase,npc,item_id,end-begin)
			Drops.initial_resume[key]=true
			Drops.previous_end=end
			Drops.previous_item=item_id''')
patch(hp,"var elapsed: int = maxi(0, Time.get_ticks_usec() - started_usec)\n\tif not _details.has(operation)",'''var elapsed: int = maxi(0, Time.get_ticks_usec() - started_usec)
	if elapsed>10000 and _watching and _spans.size()<120:_spans.append([Engine.get_process_frames(),operation,elapsed])
	if not _details.has(operation)''')
patch(hp,'static var _details: Dictionary = {}','static var _watching:=false\nstatic var _spans: Array=[]\nstatic var _details: Dictionary = {}')
patch(action,'previous=click','HITCH._watching=true\n\tprevious=click')
patch(action,'print("SLOW ",JSON.stringify(slow))','print("SLOW ",JSON.stringify([slow,HITCH._spans]))')

patch('scripts/world.gd','\trng.randomize()','\trng.seed=1794')
patch('scripts/ai_users/ai_user_service.gd','\tstate.ensure_roster(int(STATE.rule("population","roster_size",24)), player_level(), world.rng)','\tworld.rng.seed=1794\n\tstate.ensure_roster(int(STATE.rule("population","roster_size",24)), player_level(), world.rng)')
patch(action,'\troot.size = Vector2i(1280, 720)','\tseed(1794)\n\troot.size = Vector2i(1280, 720)')
patch(action,'\tDROPS.probing=true','\tworld.rng.seed=1794\n\tDROPS.probing=true')
trial=os.environ['TRIAL']
schedule=[('immediate',359,120,'ABCCBA')]
if trial in ['free','queued']:
    (root/'override.cfg').write_text('[threading]\nworker_pool/max_threads=2\nworker_pool/low_priority_thread_ratio=0.5\n')

cases={}
for phase,npc,wait,order in schedule:
    for i,tag in enumerate(order):
        set_candidate(tag)
        name=tag+str(i)+'_'+str(npc)+'_'+phase
        print("PLAY begin",name)
        v=play(name,["--idle="+str(wait),"--trigger="+("freeze" if phase in ("queued","free") else phase),"--park="+str(int(phase=="queued")),"--npc="+str(npc),"--seed=1791"])
        assert v['outcome']==[npc,1,1,293,{'다이아':7},True,0,True]
        assert v['floor']==[['다이아',7]]
        assert len(v['FOLLOW'])==240
        through_save=[]
        for usec in v['FRAMES']:
            if sum(through_save)>=v['elapsed'][3]: break
            through_save.append(usec)
        assert sum(through_save)>=v['elapsed'][3]
        v['TO_SAVE']=through_save
        v['POST_SAVE']=v['FRAMES'][len(through_save):]+v['FOLLOW']
        cases[name]=v
        v['roles']=[body[2:] for body in v['bodies']]
        print('PLAY ordered_roles',name,v['roles'])
        v['TOTAL']=[v['elapsed'][0]]+v['IDLE']+v['FRAMES']+v['FOLLOW']
        v['PIPE']=v['FRAMES']+v['FOLLOW']
    selected={n:v for n,v in cases.items() if n[2:]=='_'+str(npc)+'_'+phase}
    cache_digests={v['cachekey'][1] for v in selected.values()}
    print("PLAY cache comparison",phase,len(cache_digests),sorted(cache_digests))
    for v in selected.values():
        assert v['definitions'][-1]==[] and 'missing_roll' not in v['definitions']
        assert v['cachekey'][1]==v['encoding'][0]==v['encoding'][1]
        assert len(v['encoding'][2])==11 and all(entry[-1] and entry[1] in ('warm','bind') for entry in v['encoding'][2])
    for key in ['floor','outcome','definitions']:
        eq={str(v.get(key)) for v in selected.values()}
        print("PLAY equivalent",phase,npc,key,len(eq),list(eq)[:2])
        assert len(eq)==1 and 'None' not in eq
    for tag in 'ABC':
        group=[v for n,v in selected.items() if n[0]==tag]
        for k in ['TO_SAVE','POST_SAVE','FRAMES','FOLLOW','PIPE','IDLE','TOTAL']:
            print("PLAY compare",phase,npc,tag,k,stats([x for v in group for x in v[k]]))
        for j,k in enumerate(['entry','kill','grant','save','whole']):
            print("PLAY compare",phase,npc,tag,k,stats([v['elapsed'][j] for v in group]))
for tag in 'ABC':
    group=[v for n,v in cases.items() if n[0]==tag]
    for k in ['TO_SAVE','POST_SAVE','FRAMES','FOLLOW','PIPE','IDLE','TOTAL']:
        print("PLAY report",tag,k,stats([x for v in group for x in v[k]]))
    for j,k in enumerate(['entry','kill','grant','save','whole']):
        print("PLAY report",tag,k,stats([v['elapsed'][j] for v in group]))
