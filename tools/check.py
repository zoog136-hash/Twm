import subprocess, os, sys, json, hashlib, traceback, shutil
from pathlib import Path
from replay_523 import stage, engine, stages, work, temp, pack, pinned, launch, cli
pinned['base']='b1d084aedf3944037bc7b2179fec0a58b9d53a64'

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



pinned['before']='45634a7639d3c73abcea4bb9a49dc2b0d307f8a8'
pinned['after']='12f094106d6cc85b58e875a88e55fe8a52f992ca'
ok=[]
for tag in ['after','before']:
    stage(tag)
    root=stages[tag]
    (root/'tests/award_timing.gd').write_text("extends \"res://tests/item_stacking523_test.gd\"\n\nfunc frames(n: int=4) -> void:\n\tfor i in n: await process_frame\n\nfunc supply(w: Node,id:int,qty:int=1) -> bool:\n\treturn INVENTORY.commit(w,[{\"item_class_id\":id,\"amount\":qty,\"bless_raw\":1,\"enchant\":0}],{\"kind\":\"twilight_debug_catalog\",\"initial_level_origin\":\"twilight_debug_default_zero\"})\n\nfunc run()->void:\n\tif not check(not FileAccess.file_exists(\"user://twilight_v20_save.json\"),\"isolated profile\"):\n\t\tquit(1)\n\t\treturn\n\troot.size=Vector2i(2048,919)\n\tvar w: Node=load(\"res://Main.tscn\").instantiate()\n\troot.add_child(w)\n\tcurrent_scene=w\n\tw.set_process(false)\n\tw.save_timer=-100000\n\tcheck(QA.enter_game(w),\"entry\")\n\tw.field_population.set_process(false)\n\tw.player.set_physics_process(false)\n\tw._clear_monsters()\n\tw._clear_drops()\n\tawait frames(60)\n\tfor i in 22:\n\t\tvar start_us: int = Time.get_ticks_usec()\n\t\tvar ok := supply(w,274 if i%2==0 else 262)\n\t\tvar elapsed := Time.get_ticks_usec()-start_us\n\t\tawait process_frame\n\t\tvar first := Time.get_ticks_usec()-start_us\n\t\tawait process_frame\n\t\tvar second := Time.get_ticks_usec()-start_us-first\n\t\tprint(\"PLAY_COST \",i,\" \",ok,\" \",elapsed,\" \",first,\" \",second)\n\t\tcheck(ok,\"committed\")\n\t\tawait frames(3)\n\tcheck(slots(w,274)==[11] and slots(w,262)==[11],\"identical carried amounts\")\n\tw.queue_free()\n\tawait frames()\n\tprint(\"PLAY_SYSTEM_RESULT \",JSON.stringify({\"checks\":checks,\"failures\":failures}))\n\tquit(0 if failures.is_empty() else 1)\n")
    ok.append(test(tag,'award_timing','PLAY_SYSTEM_RESULT',[],'cost-'+tag))
assert all(ok)
