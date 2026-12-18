import subprocess, os, sys, json, hashlib, traceback, shutil
from pathlib import Path
from replay_523 import stage, engine, stages, work, temp, pack, pinned, launch, cli
pinned['base']='1c6c6a145a978a125175c719764498d87d1a77f8'

def test(tag,case,marker,args=None,alias=None):
    root=stages[tag]
    name=alias or case
    if args is None:args=json.loads(Path('tools/ci_source523_pack_checks.json').read_bytes())['checks'].get(case,{}).get('args',[])
    path=root/'tests'/(case+'.gd')
    if not path.exists():shutil.copyfile(work/(tag+'-ref')/'tests'/(case+'.gd'),path)
    from re import findall
    scanned={path}
    todo=[path]
    while todo:
        f=todo.pop()
        for rel in findall(r'res://(tests/[A-Za-z_0-9/]+\.gd)',f.read_text()):
            other=root/rel
            src=work/(tag+'-ref')/rel
            if src.is_file() and other not in scanned:
                other.parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(src,other)
                scanned.add(other)
                todo.append(other)
    try:ok,lines=launch(name,root,cli(case)+args,work/('session-'+tag+'-'+name))
    except subprocess.TimeoutExpired as err:
        print("PLAY timeout",name,flush=True)
        ok=False
        lines=(err.output or b'').decode('utf-8','ignore').splitlines()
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



pinned['trial']='1c6c6a145a978a125175c719764498d87d1a77f8'
stage('trial')
root=stages['trial']

def patch(p,old,new):
    path=root/p
    data=path.read_text()
    assert data.count(old)==1,(p,old)
    path.write_text(data.replace(old,new))

source=work/'trial-ref'
sys.path.insert(0,str(source/'tools/boot'))
import prepare_private_startup as prep
opts=work/'options.json'
opts.write_text(json.dumps(prep.make_options(pack)))
inv="scripts/ui/renewal_inventory.gd"
hud="scripts/ui/renewal_hud.gd"
for path,needle,detail in [
 (inv,'func note_bag_acquisition(item_name: String, source_class: int) -> void:\n','"GRANT ",source_class," seeded ",_inventory_notice_seeded'),
 (inv,'func reset_new_items_notice() -> void:\n','"RESTORE ",inventory.size()'),
 (hud,'func _received_items(receipts: Array[Dictionary]) -> void:\n','"DELIVERY ",receipts.size()," mounted ",is_instance_valid(original_main_ui_controller)'),
 ('scripts/world.gd','func _finish_boot_loading() -> void:\n','"READY ",inventory.size()')]:
    patch(path,needle,needle+'\tprint("PLAY_",'+detail+'," frame ",Engine.get_process_frames())\n')
needle='\t_inventory_notice_seeded = true'
patch(inv,needle,'\tif not _inventory_notice_seeded: print("PLAY_SEED ",inventory.size()," ",instances.size()," frame ",Engine.get_process_frames())\n'+needle)
patch(hud,'\toriginal_main_ui_controller=candidate','\toriginal_main_ui_controller=candidate\n\tprint("PLAY_MOUNT ",Engine.get_process_frames())')
script=(source/'tools/boot/benchmark_full_startup.gd').read_text()
hook='\tphases.main_ready_us=Time.get_ticks_usec()-started'
script=script.replace(hook,hook+"""
	var grades := {}
	for entity: Dictionary in world.item_instances.values():
		var source_id: int=int(entity.get("record",{}).get("source_item_class_id",0))
		var grade: int=int(load("res://scripts/resources/current523_definition_rows.gd").row("ItemClass",source_id).get("GradeID",0))
		grades[grade]=grades.get(grade,0)+1
	print("PLAY_ENTER ",Engine.get_process_frames()," owner ",is_instance_valid(world.hud.original_main_ui_controller)," chat ",world.hud.system_loot.size()," grades ",grades)
""")
script=script.replace('\n\t_write()\n\nfunc _probe_movement','\n\tprint("PLAY_END ",world.hud.system_loot.size()," pending ",world.hud._notice_fifo.size()," frame ",Engine.get_process_frames())\n\t_write()\n\nfunc _probe_movement')
(root/'tests/session.gd').write_text(script)
for mode in ['first','next']:
    os.environ.update(TWILIGHT_ENTRY_OPTIONS=str(opts),TWILIGHT_ENTRY_RESULT=str(work/(mode+'.json')),TWILIGHT_FULLSTARTUP_CONDITION=mode,TWILIGHT_FULLSTARTUP_MOVEMENT_PROBE='1',TWILIGHT_FULLSTARTUP_BAG_PROBE='1')
    ok,lines=launch(mode,root,cli("session"),work/'same')
    for line in lines:
        if line.startswith(('PLAY_','FULLSTARTUP','SCRIPT ERROR','ERROR:')): print('PLAY',mode,line[:300])
    assert ok and json.loads((work/(mode+'.json')).read_text())['ok']
