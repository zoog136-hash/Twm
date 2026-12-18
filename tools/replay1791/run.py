import json, re, os, math, sys, subprocess, shutil, hashlib, statistics, tempfile
from pathlib import Path
from collections import defaultdict
here=Path(__file__).parent
base="8c29037089f49c88b0eb6882759b8a7805379960"
refs={"B":"54922bb8aa755c35c32c85a73f2f56057418e3ce"}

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
        for s in errors[:12]+lines[-10:]:print('PLAY diagnostic',s[:350])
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
patch("scripts/maps/idle_drop_read.gd","var done := Drops.warm_item_step(item_id, budget_usec)","Drops.sample_times={}\n\t\tvar done := Drops.warm_item_step(item_id, budget_usec)\n\t\tvar spent:=Time.get_ticks_usec()-started\n\t\tprint(\"STEP \",JSON.stringify([spent,item_id,int(job.identity.source_npc_id),done,Drops.sample_times]))")
patch("scripts/loot/patch523_monster_drops.gd","static func warm_item_step(item_id: int, budget_usec: int) -> bool:","static var sample_times: Dictionary={}\nstatic func warm_item_step(item_id: int, budget_usec: int) -> bool:\n\tvar probe:=Time.get_ticks_usec()")
patch("scripts/loot/patch523_monster_drops.gd","if ids.is_empty():\n\t\t\twarm_item(item_id)","sample_times[\"discovery\"]=Time.get_ticks_usec()-probe\n\t\tif ids.is_empty():\n\t\t\twarm_item(item_id)")
patch("scripts/loot/patch523_monster_drops.gd","var entry: Array = _current_item_entry(item_id)\n\t# The entry's","var mark:=Time.get_ticks_usec()\n\tvar entry: Array = _current_item_entry(item_id)\n\tsample_times[\"entry\"]=Time.get_ticks_usec()-mark\n\tmark=Time.get_ticks_usec()\n\t# The entry's")
patch("scripts/loot/patch523_monster_drops.gd","entry[2][\"admission\"] = _current_host_condition_admission(entry[0])","entry[2][\"admission\"] = _current_host_condition_admission(entry[0])\n\t\tsample_times[\"admit\"]=Time.get_ticks_usec()-mark")
patch("scripts/loot/patch523_monster_drops.gd","var detail: Variant = reader.call(\"describe\",item_id,false)","var tick:=Time.get_ticks_usec()\n\tvar detail: Variant = reader.call(\"describe\",item_id,false)\n\tsample_times[\"describe\"]=Time.get_ticks_usec()-tick\n\tsample_times[\"units\"]=[]\n\tif detail is Dictionary:\n\t\tfor ref: Dictionary in detail.get(\"typed_references\",[]):sample_times.units.append(ref.get(\"unit\",\"\"))")
patch("tests/drop_idle_prewarm_main_test.gd","var reference: Dictionary = {}","print(\"PHASE reference\")\n\tvar reference: Dictionary = {}")
patch("tests/drop_idle_prewarm_main_test.gd","var builds_before: int = DROPS.membership_builds","print(\"PHASE forced\")\n\tvar builds_before: int = DROPS.membership_builds")
include("tests/benchmark_first_kill_drops.gd")
patch("tests/benchmark_first_kill_drops.gd","var idle_hitch: Dictionary = {}","print(\"PHASE field\")\n\tvar idle_hitch: Dictionary = {}")
cases=[('crossroads','tests/drop_idle_prewarm_main_test.gd',[]),('aden','tests/benchmark_first_kill_drops.gd',['--mode=direct','--land=4','--x=33267','--y=32414','--kinds=3','--idle=240','--phone=1']),('tower','tests/benchmark_first_kill_drops.gd',['--land=22792','--kinds=3','--idle=240','--phone=1'])]
failures=[]
for name,path,args in cases:
    include(path)
    print('PLAY start',name)
    try:
        lines=launch(name,['--script','res://'+path,'--','--source523-pack='+str(pack),'--pack='+str(pack/'ui')]+args)
    except Exception as e:
        failures.append(name)
        continue
    bucket='enter'
    obs=defaultdict(list)
    for line in lines:
        if line.startswith('STEP '):obs[bucket].append(json.loads(line[5:]))
        if line.startswith('PHASE '):bucket=line[6:]
        if line.startswith(('DROP_IDLE_PREWARM_RESULT','FIRST_KILL')):print('PLAY case',name,line[:590])
    for label,rows in obs.items():
        print('PLAY stage',name,label,stats([x[0] for x in rows]))
        print('PLAY sum us',name,label,{k:sum(r[-1].get(k,0) for r in rows) for k in ['entry','discovery','describe','admit']})
        for x in sorted(rows,key=lambda x:-x[0])[:9]:print('PLAY slow',name,label,x)
print('PLAY failed',failures)
assert not failures
