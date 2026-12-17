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


pinned['after']='e8aad3ec8deb2f18821efcf7589f3b55f9443e94'
for key in ['base','after']:stage(key)
case="urakan523_main_test"
source=(work/"after-ref"/"tests"/(case+".gd")).read_text()
extra="const AX=preload(\"res://scripts/resources/current523_buff_data.gd\")\n\nfunc read_links(kind:String,id:int,rows:Array) -> void:\n\tfor b:Dictionary in rows:\n\t\tvar t:String=str(b.type.get(\"Name\",\"\"))\n\t\tvar v:int=int(b.bonus.get(\"Value\",0))\n\t\tvar bid:int=int(b.bonus.get(\"ID\",0))\n\t\tvar link:int=int(b.link.get(\"ID\",0))\n\t\tvar meta:Array=[b.link.get(\"MinSpellLevel\",0),b.link.get(\"CharacterLevel\",0),b.link.get(\"CharacterClass\",0),b.bonus.get(\"BonusApplicationTypeID\",0),b.bonus.get(\"BonusApplicationTargetID\",0)]\n\t\tprint(\"PLAY_EFFECT \",kind,id,\" \",link,\" \",bid,\" \",t,\" \",b.unit.get(\"Name\",\"\"),\" \",v,\" \",meta)\n\t\tif kind==\"S\" and t==\"BuffClassID\":\n\t\t\tvar buff:Dictionary=AX.describe(v)\n\t\t\tvar summary:Dictionary={}\n\t\t\tfor field:String in buff.lifecycle:\n\t\t\t\tif buff.lifecycle[field]:summary[field]=true\n\t\t\tprint(\"PLAY_BUFF \",v,\" \",buff.conditions,\" erase \",summary,\" \",buff.group.get(\"Name\",\"\"),\" \",buff.group.keys())\n\t\t\tread_links(\"B\",v,buff.bonuses)\n\t\tif t==\"StatusEffectID\":\n\t\t\tvar attr:Array=SOURCE_ROWS.related(\"StatusEffectAttr\",\"StatusEffectID\",v)\n\t\t\tfor a:Dictionary in attr:\n\t\t\t\tvar keys:Dictionary={}\n\t\t\t\tfor k:String in a:\n\t\t\t\t\tif (a[k] is float or a[k] is int or a[k] is bool) and a[k]:keys[k]=a[k]\n\t\t\t\tprint(\"PLAY_STATUS \",v,\" \",keys)\n\n"
for key in ['base','after']:
    parent='tests/multi_hit_skills523_main_test.gd'
    if not (stages[key]/parent).is_file():shutil.copyfile(work/(key+'-ref')/parent,stages[key]/parent)
    if key=='base':
        s=source.split('\tvar plate = service._urakan')[0]+"""
	for spell: int in [70501,70491]:
		read_links("S",spell,SPELLS.describe(spell).bonuses)
"""+extra
    else:s=source
    diag=s.replace('var budget: Dictionary', 'print("PLAY_DIRECT ",projected.get("source_direct523",{}).get("spell_id")," learned ",service.catalog.owned(service.catalog.record_for(prerequisite))," cost ",projected.get("items"))\n\tvar budget: Dictionary').replace('metrics.mp = world.mp','metrics.mp = world.mp\n\tprint("PLAY_INPUT ",uses," ",world.hud.message_label.text," ",metrics)')
    (stages[key]/'tests/urakan_trace.gd').write_text(diag)
    path=stages[key]/'tests/urakan_trace.gd'
    path.write_text(path.read_text().replace('var before: Array = service.targets(area,null)','print("PLAY_SIGHT ",world.player.global_position," ",mobs.map(func(t:TwilightMonster)->bool:return world._has_line_of_sight_world(world.player.global_position,t.global_position)), " ",mobs.map(func(t:TwilightMonster)->Vector2:return t.global_position))\n\tvar before: Array = service.targets(area,null)'))
results=[]
for tag in ['base','after']:
    results.append(test(tag,"urakan_trace","URAKAN_RESULT",[]))
results.append(test("after",case,"URAKAN_RESULT",[]))

assert all(results)
