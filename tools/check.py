import subprocess, os, sys, json, hashlib, traceback, shutil
from pathlib import Path
from replay_523 import stage, engine, stages, work, temp, pack, pinned, launch, cli
pinned['base']='c46609c25d2e10c61136b9cf9cafe8d14863b4b1'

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


stage("base")
case="card_gacha_fusion_shortcut_main_test"
def supply(name):
    path=stages["base"]/("tests/"+name+".gd")
    if not path.is_file():shutil.copyfile(work/"base-ref"/("tests/"+name+".gd"),path)
    return path
supply("card_gacha_pack_flip_test")
result=[]
supply("multi_hit_skills523_main_test")
result.append(test("base","urakan523_main_test","URAKAN_RESULT",[]))
result.append(test("base","multi_hit_skills523_main_test","MULTI_HIT_SKILLS523_RESULT",[]))
result.append(test("base","frame_hitch_draw_phases_test","FRAME_HITCH_DRAW_PHASES_RESULT",[]))
result.append(test("base","original_ui_stage_scene_reads_test","ORIGINAL_UI_STAGE_SCENE_READS_RESULT",[]))
result.append(test("base",case,"GACHA_SHORTCUT_RESULT",["--retry-pack","--native-retry","--quick"]))
result.append(test("base","card_gacha_pack_flip_test","CARD_GACHA_FLIP_RESULT",[]))
result.append(test("base","source523_ticket_hud_publish_test","SOURCE523_TICKET_HUD_PUBLISH_RESULT",[]))
result.append(test("base",case,"GACHA_SHORTCUT_RESULT",["--retry-pack","--native-retry","--quick","--block-retry"],"writing"))
print("PAIR_JOB RESULTS",result,flush=True)


path=supply("card_gacha_pack_flip_test")
src=path.read_text()
assert 'root.push_input(event,true)' in src
src=src.replace('root.push_input(event,true)','root.push_input(event,true)\n'+"\tconst Mark60=preload(\"res://scripts/boot/frame_hitch_log.gd\")\n\tvar local60:Dictionary={}\n\tfor ky60:String in Mark60._counters:\n\t\tif ky60.begins_with(\"ui.trace.\"):\n\t\t\tlocal60[ky60]=Mark60._counters[ky60]\n\t\t\tif \".card_gacha.retry.duration_us\" in ky60:retry60+=1\n\t\t\tif \".card_gacha.open.duration_us\" in ky60:opened60+=1\n\tif not local60.is_empty():print(\"PLAY_TOUCH \",Mark60._last_frame,\" \",JSON.stringify(local60))")
path.write_text(src+'\nvar retry60:=0\nvar opened60:=0\n')
path=supply(case)
path.write_text(path.read_text().replace('\tworld.queue_free()', '''	check(retry60>=2 and opened60>=1,"actual action and window markers")
	const T60=preload("res://scripts/boot/frame_hitch_log.gd")
	var n60:=0
	for event60:Dictionary in T60.summary().worst:
		if str(event60.get("counters",{})).contains("ui.trace."):
			print("PLAY_CAPTURE ",event60.frame," ",event60.ms," ",event60.diagnostics.next_scene_dispatch.status," ",str(event60.get("counters",{})).contains(".retry."))
			n60+=1
	check(n60>0,"per-frame metadata retained")
	world.queue_free()'''))
ok=test("base",case,"GACHA_SHORTCUT_RESULT",["--retry-pack","--native-retry","--quick","--only=변신"],"timed")
assert ok

assert all(result)
