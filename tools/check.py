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
s=p.read_text().replace('QA.enter_game(world, "요정")','QA.enter_game(world, "뇌신")')
s=s[:s.index('\tawait audit_child_hits()',s.index('func run()'))]+'''	var installed:bool=true
	await probe()
'''+s[s.index('\tworld.queue_free()',s.index('func run()')):]+'\n'+"const UB=preload(\"res://scripts/resources/current523_buff_data.gd\")\n\nfunc read_links(kind:String,id:int,rows:Array) -> void:\n\tfor b:Dictionary in rows:\n\t\tvar t:String=str(b.type.get(\"Name\",\"\"))\n\t\tvar v:int=int(b.bonus.get(\"Value\",0))\n\t\tvar bid:int=int(b.bonus.get(\"ID\",0))\n\t\tvar link:int=int(b.link.get(\"ID\",0))\n\t\tvar meta:Array=[b.link.get(\"MinSpellLevel\",0),b.link.get(\"CharacterLevel\",0),b.link.get(\"CharacterClass\",0),b.bonus.get(\"BonusApplicationTypeID\",0),b.bonus.get(\"BonusApplicationTargetID\",0)]\n\t\tprint(\"PLAY_EFFECT \",kind,id,\" \",link,\" \",bid,\" \",t,\" \",b.unit.get(\"Name\",\"\"),\" \",v,\" \",meta)\n\t\tif kind==\"S\" and t==\"BuffClassID\":\n\t\t\tvar buff:Dictionary=UB.describe(v)\n\t\t\tvar summary:Dictionary={}\n\t\t\tfor field:String in buff.lifecycle:\n\t\t\t\tif buff.lifecycle[field]:summary[field]=true\n\t\t\tprint(\"PLAY_BUFF \",v,\" \",buff.conditions,\" erase \",summary,\" \",buff.group.get(\"Name\",\"\"),\" \",buff.group.keys())\n\t\t\tread_links(\"B\",v,buff.bonuses)\n\t\tif t==\"StatusEffectID\":\n\t\t\tvar attr:Array=SOURCE_ROWS.related(\"StatusEffectAttr\",\"StatusEffectID\",v)\n\t\t\tfor a:Dictionary in attr:\n\t\t\t\tvar keys:Dictionary={}\n\t\t\t\tfor k:String in a:\n\t\t\t\t\tif (a[k] is float or a[k] is int or a[k] is bool) and a[k]:keys[k]=a[k]\n\t\t\t\tprint(\"PLAY_STATUS \",v,\" \",keys)\n\nconst BONUSES:=preload(\"res://scripts/resources/current523_bonus_data.gd\")\nfunc probe() -> void:\n\tfor entry:Dictionary in SOURCE_ROWS.related(\"BuffStack\",\"BuffClassID\",70211):\n\t\tfor link:Dictionary in SOURCE_ROWS.related(\"BuffStackBonus\",\"BuffStackID\",int(entry.ID)):\n\t\t\tvar d:Dictionary=BONUSES.describe(int(link.BonusID))\n\t\t\tprint(\"PLAY_MARK \",int(entry.StackCount),\" \",entry.isAdditionalStack,\" \",link.ID,\" \",link.BonusID,\" \",d.type.Name,\" \",d.unit.Name,\" \",d.bonus.Value,\" \",d.bonus.BonusApplicationTypeID,\" \",d.bonus.BonusApplicationTargetID)\n\tvar service=world.original_skills\n\tfor sid:int in [70371,70291]:\n\t\tvar key:String=service.catalog.source523.record_for_spell(sid)\n\t\tif key.is_empty():continue\n\t\tservice.catalog.learned[key]=1\n\t\tservice.catalog.revision+=1\n\t\tvar item:Dictionary=service.catalog.resolve(service.catalog.record_for(key))\n\t\tprint(\"PLAY_MARK passive \",sid,\" \",key,\" \",item.name,\" \",item.get(\"mode\"),\" \",item.get(\"power\"),\" \",item.get(\"stacks\"))\n\tfor id:int in [107843,70491,70081]:\n\t\tvar s:Dictionary=SPELLS.describe(id)\n\t\tvar visuals:Dictionary={}\n\t\tfor k:String in s.spell_class:\n\t\t\tif \"SpriteID\" in k and s.spell_class[k]:visuals[k]=s.spell_class[k]\n\t\tprint(\"PLAY_MARK visuals \",id,\" \",visuals)\n\tcheck(true,\"mark links\")\n"
(stages['base']/'tests/u_links.gd').write_text(s)
assert test("base","u_links","MULTI_HIT_SKILLS523_RESULT",[])
