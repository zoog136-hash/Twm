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
            print('PLAY',tag,name,line[:1070],flush=True)
    print('PLAY result',tag,name,good,ok,flush=True)
    return good and ok


pinned['trial']='7596d46fca3f72bbf2b8c21830f8f8e9b36d30e4'
case='card_gacha_pack_flip_test'
out=[]
for key in ('trial','base'):
    stage(key)
    out.append(test(key,case,'CARD_GACHA_FLIP_RESULT',[]))
for key in ('base','trial'):
    src=(stages[key]/('tests/'+case+'.gd')).read_text()
    src=src.replace('\tawait skill_pack_from_bag(world)','\tfor rng_seed: int in [1783,1784,1785,1786,1787,1788]:\n\t\tCASH.rng.seed=rng_seed\n\t\tawait skill_pack_from_bag(world)')
    src=src.replace('\t\tcheck(painted,',r'''		var counts:Array=[]
		for tick: int in [0,30,60]:
			if tick>0:await frames(tick)
			var all_count:=0
			var matching:=0
			var visible_count:=0
			for sprite:Sprite2D in face.find_children("*","Sprite2D",true,false):
				if sprite.texture==null:continue
				all_count+=1
				var measured:Image=sprite.texture.get_image()
				if measured!=null and measured.get_size()==expected.get_size() and measured.get_data()==expected.get_data():
					matching+=1
					if sprite.is_visible_in_tree():visible_count+=1
			counts.append([all_count,matching,visible_count])
		print("PLAY_VISIBLE ",award.spell_class_id," ",painted," ",counts)
		check(painted,''')
    assert 'PLAY_VISIBLE' in src and '1788' in src
    (stages[key]/'tests/probe_paid_face.gd').write_text(src)
    out.append(test(key,"probe_paid_face",'CARD_GACHA_FLIP_RESULT',[]))
print("PAIR_JOB comparison",out,flush=True)
assert all(out)
