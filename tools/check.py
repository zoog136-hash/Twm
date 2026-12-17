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
'''+s[s.index('\tworld.queue_free()',s.index('func run()')):]+'\n'+"const UB=preload(\"res://scripts/resources/current523_buff_data.gd\")\n\nfunc read_links(kind:String,id:int,rows:Array) -> void:\n\tfor b:Dictionary in rows:\n\t\tvar t:String=str(b.type.get(\"Name\",\"\"))\n\t\tvar v:int=int(b.bonus.get(\"Value\",0))\n\t\tvar bid:int=int(b.bonus.get(\"ID\",0))\n\t\tvar link:int=int(b.link.get(\"ID\",0))\n\t\tvar meta:Array=[b.link.get(\"MinSpellLevel\",0),b.link.get(\"CharacterLevel\",0),b.link.get(\"CharacterClass\",0),b.bonus.get(\"BonusApplicationTypeID\",0),b.bonus.get(\"BonusApplicationTargetID\",0)]\n\t\tprint(\"PLAY_EFFECT \",kind,id,\" \",link,\" \",bid,\" \",t,\" \",b.unit.get(\"Name\",\"\"),\" \",v,\" \",meta)\n\t\tif kind==\"S\" and t==\"BuffClassID\":\n\t\t\tvar buff:Dictionary=UB.describe(v)\n\t\t\tvar summary:Dictionary={}\n\t\t\tfor field:String in buff.lifecycle:\n\t\t\t\tif buff.lifecycle[field]:summary[field]=true\n\t\t\tprint(\"PLAY_BUFF \",v,\" \",buff.conditions,\" erase \",summary,\" \",buff.group.get(\"Name\",\"\"),\" \",buff.group.get(\"IsAllowOverlap\"),\" \",buff.group.get(\"IsAllowPriority\"))\n\t\t\tread_links(\"B\",v,buff.bonuses)\n\t\tif t==\"StatusEffectID\":\n\t\t\tvar attr:Array=SOURCE_ROWS.related(\"StatusEffectAttr\",\"StatusEffectID\",v)\n\t\t\tfor a:Dictionary in attr:\n\t\t\t\tvar keys:Dictionary={}\n\t\t\t\tfor k:String in a:\n\t\t\t\t\tif (a[k] is float or a[k] is int or a[k] is bool) and a[k]:keys[k]=a[k]\n\t\t\t\tprint(\"PLAY_STATUS \",v,\" \",keys)\n\nfunc probe() -> void:\n\tfor id:int in [70081,70371,107193,107753,107803,107823,107843]:\n\t\tvar s:Dictionary=SPELLS.describe(id)\n\t\tvar row:Dictionary=s.spell_class\n\t\tvar status:Dictionary={}\n\t\tfor k:String in row:\n\t\t\tif (row[k] is float or row[k] is int or row[k] is bool) and row[k] and (k.contains(\"Target\") or k.contains(\"Prob\") or k.contains(\"Buff\") or k.contains(\"Area\") or k.contains(\"Hit\") or k.contains(\"Time\") or k.contains(\"Duration\") or k.contains(\"Stack\")):status[k]=row[k]\n\t\tprint(\"PLAY_SPELL \",id,\" \",status)\n\t\tread_links(\"S\",id,s.bonuses)\n\tvar service=world.original_skills\n\tvar record:Dictionary=service.catalog.record_for(\"lmref_7960b239328179c9\")\n\tvar resolved:Dictionary=service.catalog.resolve(record).duplicate(true)\n\tvar area:Dictionary=resolved.get(\"approx_pc_area_after_buff\",{})\n\tprint(\"PLAY_AREA \",area.get(\"limit\"),\" \",area.get(\"radius\"))\n\tfor part: Dictionary in area.get(\"nodes\",[]):print(\"PLAY_NODE \",part.get(\"spell_id\"),\" \",part.get(\"effect\"),\" \",part.keys())\n\tcheck(not area.is_empty(),\"existing four\")\n\tfor sid:int in [70091,70371,70081,107823,107843]:\n\t\tvar key:String=service.catalog.source523.record_for_spell(sid)\n\t\tprint(\"PLAY_REQ \",sid,\" \",key,\" \",service.catalog.record_for(key).get(\"name\",\"\") if key!=\"\" else \"-\")\n\tprint(\"PLAY_FLAGS \",resolved.get(\"mode\"),\" \",resolved.get(\"activation\"),\" \",resolved.get(\"mp\"),\" \",resolved.get(\"material\"),\" \",resolved.get(\"source_spell_id\"),\" \",resolved.get(\"duration\"))\n\tservice.catalog.learned[str(record.id)]=1\n\tservice.catalog.revision+=1\n\tworld._rebuild_skill_record_index()\n\tworld.mp=1000\n\tworld.hp=2000\n\tprint(\"PLAY_SITE \",_field(world),\" \",service.ready(record,true),\" \",world.hud.message_label.text,\" cost \",service.cost_reason(resolved))\n\tworld._on_quickslot_assignment_requested(0,\"skill\",str(record.name))\n\tvar samples:Array=[]\n\tfor n:int in 6:samples.append(spawn(100000000,Vector2(42+n*7,0)))\n\tworld.rng.seed=5\n\tvar start:int=Time.get_ticks_usec()\n\tworld._on_quickslot_pressed(0)\n\tvar release:int=Time.get_ticks_usec()-start\n\tfor frame:int in 8:await process_frame\n\tprint(\"PLAY_CAST \",release,\" \",world.mp,\" \",world.hud.message_label.text,\" \",samples.map(func(t:TwilightMonster)->int:return t.damage_hit_count),\" \",world.rng.state)\n\t\nfunc _field(w: Node) -> bool:\n\tvar by_rect: Dictionary = {}\n\tfor slot: Dictionary in w.field_population.slots:\n\t\tvar region: Dictionary = slot.region\n\t\tif not region.get(\"source_rect\") is Rect2i or str(region.get(\"mode\",\"\")) == \"boss\": continue\n\t\tvar rect: Rect2i = region.source_rect\n\t\tif rect.get_area() > 6000: continue\n\t\tby_rect[rect] = int(by_rect.get(rect,0)) + 1\n\tvar busiest: Rect2i\n\tfor rect: Rect2i in by_rect:\n\t\tif int(by_rect[rect]) > int(by_rect.get(busiest,0)): busiest = rect\n\tvar cell: Vector2i = busiest.get_center() - w.field_map.coordinates.origin\n\tfor r: int in range(0, 12):\n\t\tfor dx: int in range(-r, r + 1):\n\t\t\tfor dy: int in [-r, r]:\n\t\t\t\tvar p: Vector2 = w.field_map.cell_to_world(cell + Vector2i(dx, dy))\n\t\t\t\tif w.field_map.walkable(p) and w.field_map.point_clear(p, 4.0) and not w.field_map.is_safe(p):\n\t\t\t\t\tw.player.global_position = p; w.player.clear_click_path(); w.combat_generation += 1\n\t\t\t\t\treturn true\n\treturn false\n\n\n"
(stages['base']/'tests/u_links.gd').write_text(s)
assert test("base","u_links","MULTI_HIT_SKILLS523_RESULT",[])
