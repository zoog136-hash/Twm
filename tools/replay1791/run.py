import json, re, os, math, sys, subprocess, shutil, hashlib, statistics, tempfile
from pathlib import Path
from collections import defaultdict
here=Path(__file__).parent
base="989d2c24b3e6446cd35068492f03878f7e1acaf2"
refs={}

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
    p=subprocess.run([engine,'--headless','--path',root,*options],cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=680)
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
for path in changed:
    (root/path).parent.mkdir(exist_ok=True,parents=True)
    (root/path).write_bytes(git('show',refs['B']+':'+path))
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
action='tests/first_touch_pickup.gd'
shutil.copyfile(here/'attack.txt',root/action)
def play(name,extra):
    lines=launch(name,['--script','res://'+action,'--','--source523-pack='+str(pack),'--pack='+str(pack/'ui'),'--mode=direct','--phone=1','--land=4','--x=33267','--y=32414']+extra)
    v={'trace':defaultdict(list),'graphs':[]}
    for line in lines:
        if line.startswith('MEASURE '):
            marks=json.loads(line[8:])
            v['marks']=marks
            for i in range(0,len(marks),25): print('PLAY marks',name,json.dumps(marks[i:i+25],separators=(',',':')))
        if line.startswith('SLOW '):print('PLAY slow',name,line[5:][:1100])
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
            if line.startswith(("ACTION outcome ","ACTION elapsed ")):v[line.split()[1]]=json.loads(line.split(' ',2)[2])
        if line.startswith(('IDLE ','FRAMES ','FOLLOW ')):
            k,val=line.split(' ',1)
            v[k]=json.loads(val)
            print('PLAY',name,k,stats(v[k]))
    return v

patch("scripts/world.gd","var hit_chance: float = _normal_attack_hit_chance(target, attack_kind)","var hit_chance: float = _normal_attack_hit_chance(target, attack_kind)\n\tif has_meta(\"test_roll\"):rng.state=get_meta(\"test_roll\")")
patch("scripts/world.gd","var earned: Array[Dictionary] = LOOT_DROP.roll_detailed","if has_meta(\"test_roll\"):rng.seed=1791\n\tvar earned: Array[Dictionary] = LOOT_DROP.roll_detailed")

dp="scripts/loot/patch523_monster_drops.gd"
gp="scripts/resources/current523_gacha_craft_data.gd"
ip="scripts/maps/idle_drop_read.gd"
hp="scripts/boot/frame_hitch_log.gd"
patch(dp,'static var _warm_graph_ids: Dictionary = {}','''static var _warm_graph_ids: Dictionary = {}
static var probing:=false
static var marks: Array=[]
static var reading:=0
static var previous_end:=0
static var previous_item:=0
static var initial_resume: Dictionary={}
static func mark(label: String,npc: int,item_id: int,cost: int) -> void:
	if probing and marks.size()<320:marks.append([Engine.get_process_frames(),label,npc,item_id,cost])
''')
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
			elif Drops.GACHA_GRAPHS._pending.has("freeze"):phase="freeze"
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
for npc,phase,wait in [(359,"freeze",280),(359,"build",280),(359,"early",10),(362,"freeze",280),(361,"freeze",280),(359,"late",520)]:
    name=str(npc)+phase
    print("PLAY begin",name)
    try:v=play(name,["--idle="+str(wait),"--trigger="+phase,"--npc="+str(npc),"--seed=1791"])
    except Exception as exc:
        print("PLAY failed",name,exc)
        if npc==359:raise
