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
'''+s[s.index('\tworld.queue_free()',s.index('func run()')):]+'\n'+"const UB=preload(\"res://scripts/resources/current523_buff_data.gd\")\n\nfunc read_links(kind:String,id:int,rows:Array) -> void:\n\tfor b:Dictionary in rows:\n\t\tvar t:String=str(b.type.get(\"Name\",\"\"))\n\t\tvar v:int=int(b.bonus.get(\"Value\",0))\n\t\tvar bid:int=int(b.bonus.get(\"ID\",0))\n\t\tvar link:int=int(b.link.get(\"ID\",0))\n\t\tvar meta:Array=[b.link.get(\"MinSpellLevel\",0),b.link.get(\"CharacterLevel\",0),b.link.get(\"CharacterClass\",0),b.bonus.get(\"BonusApplicationTypeID\",0),b.bonus.get(\"BonusApplicationTargetID\",0)]\n\t\tprint(\"PLAY_EFFECT \",kind,id,\" \",link,\" \",bid,\" \",t,\" \",b.unit.get(\"Name\",\"\"),\" \",v,\" \",meta)\n\t\tif kind==\"S\" and t==\"BuffClassID\":\n\t\t\tvar buff:Dictionary=UB.describe(v)\n\t\t\tvar summary:Dictionary={}\n\t\t\tfor field:String in buff.lifecycle:\n\t\t\t\tif buff.lifecycle[field]:summary[field]=true\n\t\t\tprint(\"PLAY_BUFF \",v,\" \",buff.conditions,\" erase \",summary,\" \",buff.group.get(\"Name\",\"\"),\" \",buff.group.keys())\n\t\t\tread_links(\"B\",v,buff.bonuses)\n\t\tif t==\"StatusEffectID\":\n\t\t\tvar attr:Array=SOURCE_ROWS.related(\"StatusEffectAttr\",\"StatusEffectID\",v)\n\t\t\tfor a:Dictionary in attr:\n\t\t\t\tvar keys:Dictionary={}\n\t\t\t\tfor k:String in a:\n\t\t\t\t\tif (a[k] is float or a[k] is int or a[k] is bool) and a[k]:keys[k]=a[k]\n\t\t\t\tprint(\"PLAY_STATUS \",v,\" \",keys)\n\nfunc probe() -> void:\n\tSOURCE_ROWS.table_metadata(\"BuffClass\")\n\tfor id:int in [70211,70311,70681]:\n\t\tvar buff:Dictionary=UB.describe(id)\n\t\tvar info:Dictionary={}\n\t\tfor k:String in buff.buff_class:\n\t\t\tif (\"Overlap\" in k or \"Level\" in k or \"Buff\" in k or \"Stack\" in k or \"Effect\" in k) and (buff.buff_class[k] is float or buff.buff_class[k] is int or buff.buff_class[k] is bool):\n\t\t\t\tinfo[k]=buff.buff_class[k]\n\t\tprint(\"PLAY_CLASS \",id,\" \",info)\n\tfor path:String in SOURCE_ROWS._metadata:\n\t\tif not path.contains(\"Overlap\") and not path.contains(\"BuffStack\") and not path.contains(\"BuffLevel\") and not path.contains(\"BuffEffect\"):continue\n\t\tvar table:String=path.get_file().get_basename()\n\t\tvar size:int=SOURCE_ROWS.row_count(table)\n\t\tvar first:Dictionary=SOURCE_ROWS.row_at(table,0) if size>0 else {}\n\t\tprint(\"PLAY_TABLE \",table,\" \",size,\" \",first.keys())\n\t\tif size>20000:continue\n\t\tfor record:Dictionary in SOURCE_ROWS.rows(table):\n\t\t\tvar hit:bool=false\n\t\t\tvar fields:Dictionary={}\n\t\t\tfor c:String in record:\n\t\t\t\tvar v:Variant=record[c]\n\t\t\t\tif v is float or v is int:\n\t\t\t\t\tif int(v) in [70211,70311,70681,2441] and (\"Buff\" in c or \"Group\" in c):hit=true\n\t\t\t\t\tif int(v)>0:fields[c]=int(v)\n\t\t\tif not hit:continue\n\t\t\tprint(\"PLAY_BINDING \",table,\" \",fields)\n\t\t\tif fields.has(\"BonusID\"):\n\t\t\t\tvar bonus:Dictionary=SOURCE_ROWS.row(\"Bonus\",fields.BonusID)\n\t\t\t\tprint(\"PLAY_BONUS \",fields.BonusID,\" \",SOURCE_ROWS.row(\"BonusType\",int(bonus.get(\"BonusTypeID\",0))).get(\"Name\"),\" \",bonus.get(\"Value\"))\n\t\t\tif fields.has(\"BuffClassID\") and int(fields.BuffClassID) not in [70211,70311,70681]:\n\t\t\t\tread_links(\"B\",int(fields.BuffClassID),UB.describe(int(fields.BuffClassID)).bonuses)\n\tfor sid:int in [70301,70291]:\n\t\tread_links(\"S\",sid,SPELLS.describe(sid).bonuses)\n\tcheck(true,\"link inspection\")\n"
(stages['base']/'tests/u_links.gd').write_text(s)
assert test("base","u_links","MULTI_HIT_SKILLS523_RESULT",[])
