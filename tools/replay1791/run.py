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
        if line.startswith(('IDLE ','FRAMES ')):
            k,val=line.split(' ',1)
            v[k]=json.loads(val)
            print('PLAY',name,k,stats(v[k]))
    return v

patch("scripts/maps/idle_drop_read.gd","var done := Drops.warm_item_step(item_id, budget_usec)","var phase: String=Drops.probe_phase(item_id)\n\t\tvar tick:=Time.get_ticks_usec()\n\t\tvar done := Drops.warm_item_step(item_id, budget_usec)\n\t\tif Drops.probing:print(\"TRACE \",JSON.stringify([item_id,phase,Time.get_ticks_usec()-tick,done]))")
patch("scripts/loot/patch523_monster_drops.gd","static func warm_item_step(item_id: int, budget_usec: int) -> bool:","static var probing:=false\nstatic func probe_phase(item_id: int) -> String:\n\tif not _warm_graph_ids.has(item_id):return \"read\"\n\tvar id: int=int(_warm_graph_ids[item_id][0])\n\tif GACHA_GRAPHS.cached_graph(id)!=null:return \"evidence\"\n\tif GACHA_GRAPHS._pending.has(\"freeze\"):return \"freeze\"\n\treturn \"construct\"\nstatic func warm_item_step(item_id: int, budget_usec: int) -> bool:")
patch("scripts/loot/patch523_monster_drops.gd","var detail: Variant = reader.call(\"describe\",item_id,false)","var detail: Variant = reader.call(\"describe\",item_id,false)\n\tif probing and item_id in [754,455,6161]:print(\"GRAPH \",item_id,\" \",detail.get(\"ok\",false),\" \",detail.get(\"typed_references\",[]).size())")
patch("scripts/world.gd","var hit_chance: float = _normal_attack_hit_chance(target, attack_kind)","var hit_chance: float = _normal_attack_hit_chance(target, attack_kind)\n\tif has_meta(\"test_roll\"):rng.state=get_meta(\"test_roll\")")
patch("scripts/world.gd","var earned: Array[Dictionary] = LOOT_DROP.roll_detailed","if has_meta(\"test_roll\"):rng.seed=1791\n\tvar earned: Array[Dictionary] = LOOT_DROP.roll_detailed")
graphpath="scripts/resources/current523_gacha_craft_data.gd"
patch("scripts/resources/current523_gacha_craft_data.gd","var cached: Variant = cached_graph(gacha_craft_id)","var probe_start:=Time.get_ticks_usec()\n\tvar state_before:=_pending.has(\"freeze\")\n\tvar cached: Variant = cached_graph(gacha_craft_id)")
patch("scripts/resources/current523_gacha_craft_data.gd","return _keep(builder).duplicate(false)","var output: Dictionary=_keep(builder).duplicate(false)\n\tprint(\"CLAIM \",JSON.stringify([gacha_craft_id,state_before,Time.get_ticks_usec()-probe_start]))\n\treturn output")
vanilla=(root/graphpath).read_text()
cases={}
for i,tag in enumerate("BAAB"):
    (root/graphpath).write_text(vanilla)
    if tag=='B':
        patch("scripts/resources/current523_gacha_craft_data.gd","var builder: Dictionary = _builder(gacha_craft_id)","var builder: Dictionary\n\t# A player can earn the book before its idle graph has finished.\n\t# Continue the exact, private builder for this archive and ID. Partial\n\t# freezes are post-order, so _keep safely skips completed subtrees.\n\tif not _pending.is_empty() and int(_pending.id)==gacha_craft_id and not str(_pending.key).is_empty() and str(_pending.key)==SOURCE.verified_key():\n\t\tbuilder=_pending\n\t\t_pending={}\n\telse:\n\t\tbuilder=_builder(gacha_craft_id)")
        patch("scripts/resources/current523_gacha_craft_data.gd","if not _pending.has(\"freeze\"): _pending[\"freeze\"] = [[_pending.result, 0]]","# Keep one values array per active dictionary. Rebuilding it for\n\t# every field made a wide ItemClass row quadratic to freeze.\n\tif not _pending.has(\"freeze\"): _pending[\"freeze\"] = [[_pending.result, 0, _pending.result.values()]]")
        patch("scripts/resources/current523_gacha_craft_data.gd","var values: Array = container.values() if container is Dictionary else container","var values: Array = frame[2]")
        patch("scripts/resources/current523_gacha_craft_data.gd","stack.append([child, 0])","stack.append([child, 0, child.values() if child is Dictionary else child])")
    name=tag+str(i)
    print("PLAY begin",name)
    try:v=play(name,["--idle=280","--npc=359","--seed=1791"])
    except Exception as exc:
        print("PLAY skip",name,exc)
        continue
    for phase,values in v['trace'].items():print("PLAY cost",name,phase,stats(values),round(sum(values)/1000,3))
    print("PLAY checked",name,v['graphs'],v['outcome'])
    cases[name]=v
for tag in "AB":
    group=[v for name,v in cases.items() if name[0]==tag]
    if not group:continue
    for k in ['FRAMES','IDLE']:print("PLAY report",tag,k,stats([x for v in group for x in v[k]]))
    for i,k in enumerate(['entry','kill','grant','save','whole']):print('PLAY report',tag,k,stats([v['elapsed'][i] for v in group]))
    for k in ['freeze','construct','evidence','all','455','754','work','ready','slices']:
        values=[x for v in group for x in v['trace'][k]]
        if values:print('PLAY report',tag,k,stats(values),round(sum(values)/2000,2))
print('PLAY equivalent',len({str(v['outcome']) for v in cases.values()}),len({str(sorted(v['graphs'])) for v in cases.values()}))

assert len(cases)==4 and len({str(v['outcome']) for v in cases.values()})==1
