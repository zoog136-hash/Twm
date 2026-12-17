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


stage('base')
p=Path('tests/multi_hit_skills523_main_test.gd')
s=p.read_text()
s=s[:s.index('\tawait audit_child_hits()',s.index('func run()'))]+'''	var installed:bool=true
	await probe()
'''+s[s.index('\tworld.queue_free()',s.index('func run()')):]+'\n'+"const UB=preload(\"res://scripts/resources/current523_buff_data.gd\")\n\nfunc read_links(kind:String,id:int,rows:Array) -> void:\n\tfor b:Dictionary in rows:\n\t\tvar t:String=str(b.type.get(\"Name\",\"\"))\n\t\tvar v:int=int(b.bonus.get(\"Value\",0))\n\t\tvar bid:int=int(b.bonus.get(\"ID\",0))\n\t\tvar link:int=int(b.link.get(\"ID\",0))\n\t\tvar meta:Array=[b.link.get(\"MinSpellLevel\",0),b.link.get(\"CharacterLevel\",0),b.link.get(\"CharacterClass\",0),b.bonus.get(\"BonusApplicationTypeID\",0),b.bonus.get(\"BonusApplicationTargetID\",0)]\n\t\tprint(\"PLAY_EFFECT \",kind,id,\" \",link,\" \",bid,\" \",t,\" \",b.unit.get(\"Name\",\"\"),\" \",v,\" \",meta)\n\t\tif kind==\"S\" and t==\"BuffClassID\":\n\t\t\tvar buff:Dictionary=UB.describe(v)\n\t\t\tvar summary:Dictionary={}\n\t\t\tfor field:String in buff.lifecycle:\n\t\t\t\tif buff.lifecycle[field]:summary[field]=true\n\t\t\tprint(\"PLAY_BUFF \",v,\" \",buff.conditions,\" erase \",summary,\" \",buff.group.get(\"Name\",\"\"),\" \",buff.group.keys())\n\t\t\tread_links(\"B\",v,buff.bonuses)\n\t\tif t==\"StatusEffectID\":\n\t\t\tvar attr:Array=SOURCE_ROWS.related(\"StatusEffectAttr\",\"StatusEffectID\",v)\n\t\t\tfor a:Dictionary in attr:\n\t\t\t\tvar keys:Dictionary={}\n\t\t\t\tfor k:String in a:\n\t\t\t\t\tif (a[k] is float or a[k] is int or a[k] is bool) and a[k]:keys[k]=a[k]\n\t\t\t\tprint(\"PLAY_STATUS \",v,\" \",keys)\n\nfunc probe() -> void:\n\tfor id:int in [70091,107823,107843,107203]:\n\t\tvar s:Dictionary=SPELLS.describe(id)\n\t\tvar row:Dictionary=s.spell_class\n\t\tvar status:Dictionary={}\n\t\tfor k:String in row:\n\t\t\tif (row[k] is float or row[k] is int or row[k] is bool) and row[k] and (k.contains(\"Target\") or k.contains(\"Prob\") or k.contains(\"Buff\") or k.contains(\"Area\") or k.contains(\"Hit\") or k.contains(\"Time\") or k.contains(\"Duration\") or k.contains(\"Stack\")):status[k]=row[k]\n\t\tprint(\"PLAY_SPELL \",id,\" \",status)\n\t\tread_links(\"S\",id,s.bonuses)\n\tvar service=world.original_skills\n\tvar record:Dictionary=service.catalog.record_for(\"lmref_7960b239328179c9\")\n\tvar resolved:Dictionary=service.catalog.resolve(record).duplicate(true)\n\tvar area:Dictionary=resolved.get(\"approx_pc_area_after_buff\",{})\n\tprint(\"PLAY_AREA \",area.get(\"limit\"),\" \",area.get(\"radius\"))\n\tfor part: Dictionary in area.get(\"nodes\",[]):print(\"PLAY_NODE \",part.get(\"spell_id\"),\" \",part.get(\"effect\"),\" \",part.keys())\n\tcheck(not area.is_empty(),\"existing four\")\n\tawait audit_pc_area()\n"
(stages['base']/'tests/u_links.gd').write_text(s)
assert test("base","u_links","MULTI_HIT_SKILLS523_RESULT",[])
