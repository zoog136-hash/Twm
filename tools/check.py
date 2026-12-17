import subprocess, os, sys, json, hashlib, traceback, shutil
from pathlib import Path
from replay_523 import stage, engine, stages, work, temp, pack, pinned, launch, cli
pinned['base']='778d0369ef36cea22129429c117dacc3117c1a4d'
pinned['ticket']='1f526ee113e8fbe00e1b57638c13bfacce83eeb0'
pinned['body']='a7d67fe16a6359ecf9ec496020e91649c5650254'
sys.path[:0] = [str(Path('tools/boot').resolve()),str(Path('tools/android').resolve())]
import startup_ota, prepare_private_startup as prep, published_startup as pub, replay_published_startup as replay
plain=work/'published.pck'
apk=temp/'1781.apk'
subprocess.run(['unzip','-q',apk,'assets/*','-d',work],check=True)
subprocess.run([engine,'--headless','--path','.', '--script','tools/android/pack_shell.gd','--',work/'assets',plain],check=True)
ticket=replay.ticket_from(Path.cwd())
pins=ticket['pin']
assert pins['release_tag']=='startup-523.1779'
raw=pub.read_apk_receipt(apk,'519526cd5124aa478f801a19457681cdcf2f66f8085278df1de0431ba1e94ce0',startup_ota.read_pack(plain))
assert json.loads(raw)==pins and set(pub.selection_bindings(pack).values())=={pins['source']}
installer=work/'verify_choice.gd'
script=Path('tools/boot/verify_private_startup_install.gd').read_text()
installer.write_text(script.replace('STARTUP.select(pack.root, "", source)','STARTUP.select(pack.root, "", source, true)').replace('STARTUP._prepared_files.keys()','STARTUP._installed_reuse.keys()'))
env=os.environ.copy()
launch_opts=dict(env,XDG_DATA_HOME=str(work/'verify'),TWILIGHT_ENTRY_RESULT=str(work/'installed.json'),TWILIGHT_PREPARED_ARCHIVES=json.dumps([str(temp/'archive/twilight523-startup-01.zip')]),TWILIGHT_PREPARED_SOURCE_KEY=pins['source'])
prep.run_game(engine,plain,installer,pack,work,launch_opts,600)
assert len(json.loads((work/'installed.json').read_text())['models'])==445
print("PLAY installer verified 445",flush=True)
def test(tag,case,marker,args=None,alias=None):
    root=stages[tag]
    name=alias or case
    if args is None:args=json.loads(Path('tools/ci_source523_pack_checks.json').read_bytes())['checks'].get(case,{}).get('args',[])
    path=root/'tests'/(case+'.gd')
    if not path.exists():shutil.copyfile(work/(tag+'-ref')/'tests'/(case+'.gd'),path)
    ok,lines=launch(name,root,cli(case)+args,work/('session-'+tag+'-'+name))
    good=False
    for line in lines:
        if line.startswith(marker) and 'skip_reason' not in line:
            good=True
        if line.startswith((marker,'AUTO_ROUTE_BENCH ','PLAY_','BODY_','SCENE_','ERROR:','SCRIPT ERROR')) or '_FAIL' in line:
            print('PLAY',tag,name,line[:950],flush=True)
    print('PLAY result',tag,name,good,ok,flush=True)
    return good and ok

stage("base")
stage("ticket")
ok=test("ticket","target_body_main_test","BODY_TARGET_RESULT",[])
for tag in ["base","ticket","ticket","base"]:
    p=stages[tag]/"tests"/"uncap.gd"
    alias="second" if p.exists() else "first"
    p.write_text("extends \"res://tests/hud_pickup_nearby_test.gd\"\nconst MONEY=preload(\"res://scripts/loot/currency_drops.gd\")\nvar wallet: Dictionary\nvar w: Node\nfunc stats(values: Array) -> Dictionary:\n\tvar a:=values.duplicate()\n\ta.sort()\n\treturn {\"n\":a.size(),\"p50\":a[a.size()/2],\"p95\":a[ceili(a.size()*0.95)-1],\"max\":a[-1],\"gt16\":a.filter(func(v):return v>16000).size(),\"gt50\":a.filter(func(v):return v>50000).size()}\n\nfunc drop(at: Vector2,count: int,batch: String) -> Button:\n\treturn w.ground_loot.spawn(MONEY.DIAMOND,at,count,batch,{\"item_record\":wallet})\n\nfunc run() -> void:\n\tEngine.max_fps=0\n\troot.size=Vector2i(1600,900)\n\tw=load(\"res://Main.tscn\").instantiate()\n\troot.add_child(w)\n\tcurrent_scene=w\n\tw.set_process(false)\n\tw.save_timer=-100000\n\tcheck(QA.enter_game(w),\"Main\")\n\tawait QA.wait_for_aden_source(self,w)\n\tcheck(w.current523_aden_source_active(),\"original Aden\")\n\tw.player.set_auto_enabled(false)\n\tw.player.set_physics_process(false)\n\tw.field_population.set_process(false)\n\tw._clear_monsters()\n\tw._clear_drops()\n\tawait frames(40)\n\tvar main_limit:int=Engine.max_fps\n\tEngine.max_fps=0\n\tawait frames(15)\n\tprint(\"PLAY_PACING \",main_limit,\" \",Engine.max_fps,\" \",OS.low_processor_usage_mode)\n\tvar control:=pickup_control(w.hud)\n\tif not check(is_instance_valid(control) and control.is_visible_in_tree(),\"original HUD pickup\"):quit(1);return\n\twallet=MONEY.wallet_record(MONEY.DIAMOND)\n\twallet[\"hunt_reward\"]=true\n\tvar origin: Vector2=w.player.global_position\n\tvar before: int=int(w.inventory.get(MONEY.DIAMOND,0))\n\tvar earned:=0\n\tvar geometry: Array=[]\n\tfor target: int in [0,384]:\n\t\tvar fill_start:=Time.get_ticks_usec()\n\t\tfor point: int in 4096:\n\t\t\tif w.ground_loot.views.size()>=target:break\n\t\t\tvar pos: Vector2=origin+Vector2.from_angle(point*2.39996)*(650+point*0.6)\n\t\t\tif not w._is_walkable_world(pos):continue\n\t\t\tvar v:=drop(pos,1,\"previous\")\n\t\t\tif is_instance_valid(v):\n\t\t\t\tvar on_ground: Vector2=v.get_meta(\"world_position\")\n\t\t\t\tif on_ground.distance_to(origin)<510:\n\t\t\t\t\tw.ground_loot._remove(v.get_meta(\"id\"))\n\t\t\t\t\tcontinue\n\t\t\t\tgeometry.append([on_ground.x,on_ground.y,v.get(\"name_lift\")])\n\t\tprint(\"PLAY_FILL \",target,\" \",w.ground_loot.views.size(),\" \",Time.get_ticks_usec()-fill_start,\" \",JSON.stringify(geometry).sha256_text())\n\t\tcheck(w.ground_loot.views.size()==target,\"spread floor\")\n\t\tawait frames(10)\n\t\tfor mode: String in [\"touch\",\"auto\"]:\n\t\t\tw.player.auto_enabled=mode==\"auto\"\n\t\t\tvar data={\"put\":[],\"action\":[],\"frame\":[],\"after\":[],\"scan\":[]}\n\t\t\tvar n:=4 if mode==\"touch\" else 1\n\t\t\tvar first: Array=[]\n\t\t\tfor i: int in 55:\n\t\t\t\tvar batch: String=w.ground_loot.begin_hunt_batch()\n\t\t\t\tawait process_frame\n\t\t\t\tvar start:=Time.get_ticks_usec()\n\t\t\t\tfor j: int in n:\n\t\t\t\t\tvar view:=drop(origin,j+1,batch)\n\t\t\t\t\tif not check(is_instance_valid(view),\"drop\"):quit(1);return\n\t\t\t\t\tview.set(\"visible_since\",Time.get_ticks_msec()-1000)\n\t\t\t\tvar placed:=Time.get_ticks_usec()\n\t\t\t\tif mode==\"touch\":\n\t\t\t\t\tfor pressed: bool in [true,false]:\n\t\t\t\t\t\tvar event:=InputEventScreenTouch.new()\n\t\t\t\t\t\tevent.index=0\n\t\t\t\t\t\tevent.position=center(control)\n\t\t\t\t\t\tevent.pressed=pressed\n\t\t\t\t\t\troot.push_input(event,true)\n\t\t\t\telse:\n\t\t\t\t\tw._run_auto_ground_pickup()\n\t\t\t\tvar acted:=Time.get_ticks_usec()\n\t\t\t\tawait process_frame\n\t\t\t\tvar end:=Time.get_ticks_usec()\n\t\t\t\tawait process_frame\n\t\t\t\tvar after:=Time.get_ticks_usec()\n\t\t\t\tearned+=n*(n+1)/2\n\t\t\t\tif not check(int(w.inventory.get(MONEY.DIAMOND,0))==before+earned and w.ground_loot.views.size()==target,\"exact payout \"+mode+\" at %d balance %d expected %d remaining %d\" % [i,int(w.inventory.get(MONEY.DIAMOND,0)),before+earned,w.ground_loot.views.size()]):\n\t\t\t\t\tquit(1);return\n\t\t\t\tvar scan:=Time.get_ticks_usec()\n\t\t\t\tvar order: Array=w.loot_pickup._ranked_candidates(true,8)\n\t\t\t\tvar scanned:=Time.get_ticks_usec()-scan\n\t\t\t\tcheck(order.is_empty(),\"far outside reach\")\n\t\t\t\tif i<5:\n\t\t\t\t\tfirst.append(end-start)\n\t\t\t\t\tcontinue\n\t\t\t\tdata.put.append(placed-start)\n\t\t\t\tdata.action.append(acted-placed)\n\t\t\t\tdata.frame.append(end-start)\n\t\t\t\tdata.after.append(after-end)\n\t\t\t\tdata.scan.append(scanned)\n\t\t\tfor k in data:data[k]=stats(data[k])\n\t\t\tprint(\"PLAY_METRICS \",target,\" \",mode,\" \",JSON.stringify(data),\" warm \",first)\n\tw.player.auto_enabled=false\n\tcheck(w._save_game_durable(true)==OK,\"save\")\n\tw._load_game(true)\n\tcheck(int(w.inventory.get(MONEY.DIAMOND,0))==before+earned,\"wallet reload\")\n\tcheck(w.ground_loot.records.size()==384,\"floor reload\")\n\tprint(\"PLAY_DONE \",Engine.max_fps,\" cap \",checks,\" \",failures,\" earned \",earned)\n\tw.queue_free()\n\tawait process_frame\n\tquit(0 if failures.is_empty() else 1)\n")
    ok=test(tag,"uncap","PLAY_DONE",[],alias) and ok
for name,marker in [("ground_pickup_shortlist_test","GROUND_PICKUP_SHORTLIST_RESULT"),("original_ui_stage_scene_reads_test","ORIGINAL_UI_STAGE_SCENE_READS_RESULT"),("source_ui_timeline_selection_test","SOURCE_UI_TIMELINE_SELECTION_RESULT")]:
    ok=test("ticket",name,marker,[]) and ok
ok=test("ticket","card_gacha_fusion_shortcut_main_test","GACHA_SHORTCUT_RESULT",["--retry-pack","--native-retry","--quick"]) and ok
print("PLAY merged",ok,flush=True)
def play(tag,runtime,script,profile,extra=()):
    settings = dict(env, XDG_DATA_HOME=str(profile/'data'),XDG_CACHE_HOME=str(profile/'cache'),
                    XDG_CONFIG_HOME=str(profile/'cfg'), TWILIGHT_BAKE_DISK_REQUIRED='1')
    p = subprocess.run([str(engine),'--headless','--main-pack',str(runtime),'--script',str(script.resolve()),
                        '--',f'--source523-pack={pack}',*extra],env=settings,cwd=work,text=True,
                        stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=660)
    lines = p.stdout.splitlines()
    errors = [s[:180] for s in lines if 'SCRIPT ERROR' in s or 'Parse Error' in s]
    for line in lines:
        if line.startswith('PAIR_JOB '):
            print(tag,line,flush=True)
    if errors or p.returncode or not any('"scope":"craft"' in l for l in lines):
        print('PAIR_JOB runner diagnostics', [s[:130] for s in lines if s.startswith('ERROR:')][:5],flush=True)
        print(tag,'exit',p.returncode,errors[:8],flush=True)
        raise ValueError('private replay failed')
    return [json.loads(x[9:]) for x in lines if x.startswith('PAIR_JOB {')]



# The OTA excludes assets/maps. Supply only the unchanged base art dependencies
# from the verified core tree and its imports. No script or table overlays.
import zipfile
base = stages['base']
support = work/'art.zip'
with zipfile.ZipFile(support,'w') as out:
    for sub in ('assets','.godot/imported'):
        for src in (base/sub).rglob('*'):
            if src.is_file() and src.suffix not in ('.gd','.gdc','.json'):
                out.write(src,src.relative_to(base).as_posix())
    assert 'assets/maps/aden/ground.gdshader' in out.namelist()
qa = Path('tests/qa_class_selection.gd').read_text().split('extends RefCounted',1)[1]
script = work/'ticket.gd'
body = Path('.validation/tools/validation/replay_ticket.gd').read_text()
body = body.replace('var installed: Dictionary=CACHE.STARTUP_BAKES._prepared_files','''var installed: Dictionary=CACHE.STARTUP_BAKES._prepared_files.duplicate()
	for k: String in CACHE.STARTUP_BAKES._installed_reuse:
		installed[k]=CACHE.STARTUP_BAKES._installed_reuse[k].entry''')
body = body.replace('if OS.get_cmdline_user_args().has("--audit-tables"):tables()',"""var evidence: Array=[]
	for cid: int in [251312,251322]:
		var recipe: Dictionary=r.recipe_evidence(cid)
		evidence.append(JSON.stringify(recipe,"",true,true).sha256_text())
	var names: Array=r.recipes.keys()
	names.sort()
	var source: Dictionary={}
	for model_id: String in installed:
		if model_id in ["native_item_templates","equipment_rules","equipment_rules_catalog_records","equipment_rules_runtime","source523_image_pack","card_slot_relic523_records","world_initial_item_weights","player_original_profiles523","quest_startup_rewards523"]:
			var row: Dictionary=installed[model_id].get("meta",{})
			source[model_id]=[row.get("key",""),row.get("sha256","")]
	var materialized: Dictionary=r.materialized_data()
	var sections: Dictionary={}
	var item_shas: Dictionary={}
	for part: String in materialized:
		if part=="items":
			for identity: Variant in materialized.items:
				var entry: Array=[materialized.items[identity],r.catalog_record_of(str(identity))]
				item_shas[str(identity)]=JSON.stringify(entry,"",true,true).sha256_text()
		else:sections[part]=JSON.stringify(materialized[part],"",true,true).sha256_text()
	var stamps:=FileAccess.open("user://model-check.json",FileAccess.WRITE)
	stamps.store_string(JSON.stringify(item_shas))
	stamps.close()
	print("PAIR_JOB ",JSON.stringify({"scope":"models","sections":sections,"seed":source,"recipes":names.size(),"ids":JSON.stringify(names).sha256_text(),"evidence":evidence}))""")
body = body.replace('var t:=Time.get_ticks_msec()', f'''if not ProjectSettings.load_resource_pack("{support}",false):
		quit(4)
		return
	var t:=Time.get_ticks_msec()''')
script.write_text(body.replace('const QA=preload("res://tests/qa_class_selection.gd")','').replace('QA.', '')+'\n'+qa)
profile = work/'compare'


from build_startup_bakes import REQUIRED
def launch(tag, runtime):
    found={row['scope']:row for row in play(tag,runtime,script,profile)}
    observed={}
    writes={}
    logs=list(profile.rglob("boot_progress.log"))
    assert len(logs)==1
    for line in logs[0].read_text().splitlines():
        values=dict(seg.split('=',1) for seg in line.split() if '=' in seg)
        name=values.get('stage')
        if name not in REQUIRED: continue
        if values.get('ev')=='cache':
            observed.setdefault(name,[values.get('result'),values.get('reason'),values.get('seed')])
        if values.get('ev')=='io' and values.get('op') in ('write','commit'):
            writes[name]=[values.get('op'),values.get('reason'),values.get('bytes')]
    print('PAIR_JOB timeline',tag,observed, 'rebuilt', writes,flush=True)
    models={}
    for name in sorted(REQUIRED):
        if name not in observed:
            print('PAIR_JOB not read',tag,name,flush=True)
        if observed.get(name,[None]*3)[2]=='true':
            models[name]=found['models']['seed'].get(name,[])
        else:
            meta=logs[0].parent/'current523_bake'/(name+'.json')
            if not meta.exists():continue
            raw=json.loads(meta.read_bytes())
            file=meta.parent/raw.get('file',name+'.bin')
            with file.open('rb') as stream:
                sha=hashlib.file_digest(stream,'sha256').hexdigest()
            assert raw['sha256']==sha
            models[name]=[raw['key'],sha]
        print('PAIR_JOB model',tag,name,models[name],flush=True)
    return found,observed,models,json.loads((logs[0].parent/"model-check.json").read_text())

old=startup_ota.read_pack(plain)
old_info=startup_ota.pack_build(old)
print('PAIR_JOB published',old_info,flush=True)
assert old_info['commit']==pinned['base'] and old_info['version_code']==1781
assert not startup_ota.is_plain_seed(old)
a=launch('1781-1',plain)
b=launch('1781-2',plain)
root = work/'ticket-ref'
(root/replay.PRODUCER_IMPORT).write_text(ticket['producer_import'])
# No proof or replacement receipt. Use the ordinary AndroidUpdatePack export.
candidate = work/'local-only.pck'
subprocess.run([str(engine),'--headless','--editor','--import','--path',str(root),'--quit'],
               stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True,timeout=900)
subprocess.run(['git','restore','--worktree','--',*['data/lineagem_base508/monster_full/monster_missing_members.'+ext+'.translation' for ext in ('bytes','name','crc32')]],cwd=root,check=True)
ver=subprocess.check_output([str(engine),'--version'],text=True).strip()
next_code=int(startup_ota.pack_build(startup_ota.read_pack(plain))['version_code'])+1
subprocess.run(['python3','tools/android/update_pack.py','build-info','--version-code',str(next_code),'--version-name',f'523.{next_code}','--commit',pinned['ticket'],'--godot-version',ver],cwd=root,check=True)
startup_ota.export_godot(root,str(engine),candidate,ordinary=True)
assert startup_ota.is_plain_seed(startup_ota.read_pack(candidate))
line=subprocess.check_output(['python3','tools/android/replay_published_startup.py','apk-line','--update',str(candidate)],cwd=root,text=True).strip()
print('PAIR_JOB apk-line',line,'combined',pinned['ticket'],flush=True)

new=startup_ota.read_pack(candidate)
new_info=startup_ota.pack_build(new)
assert line=='same' and new_info['commit']==pinned['ticket'] and old_info['compat_key']==new_info['compat_key']
assert old.metadata[startup_ota.PIN]==new.metadata[startup_ota.PIN]
print('PAIR_JOB ordinary',new_info, 'pck',hashlib.sha256(candidate.read_bytes()).hexdigest(),
      'pin',hashlib.sha256(new.metadata[startup_ota.PIN]).hexdigest(),flush=True)
c=launch('candidate-1',candidate)
d=launch('candidate-2',candidate)
for name in sorted(REQUIRED):
    print('PAIR_JOB delta',name,'same key/bytes',
          [x==y for x,y in zip(b[2].get(name,[]),c[2].get(name,[]))],
          'stable',c[2].get(name)==d[2].get(name),flush=True)

assert ok and len(c[2])==len(REQUIRED) and all(c[2].get(name)==d[2].get(name)==a[2].get(name) for name in REQUIRED)
