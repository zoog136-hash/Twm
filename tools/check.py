import subprocess, os, sys, json, hashlib, traceback, shutil
from pathlib import Path
from replay_523 import stage, engine, stages, work, temp, pack, pinned, launch, cli
pinned['base']='778d0369ef36cea22129429c117dacc3117c1a4d'
pinned['ticket']='54653270c78ccc4db6743318b27374eab44fdeee'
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

stage('body')
target=test('body','target_body_main_test','BODY_TARGET_RESULT')
stage('base')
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
stage('ticket')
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

# An external SceneTree loader mounts only temporary tests and the same base
# art. The game's scripts, data, autoloads, build info and pins come from PCK.
import re
def test_overlay(tag):
    tests=stages[tag]/'tests'
    local=work/(tag+'-tests.zip')
    case=(tests/'world_tree_craft_main_test.gd').read_text()
    grant = "_seed(TICKET,expected.size()) and _stock(TICKET)==expected.size()"
    assert case.count(grant) == 1 and case.count("await _one_craft(recipe)") == 1
    case=case.replace(grant, grant.replace("expected.size()", "2*expected.size()"))
    case=case.replace("await _one_craft(recipe)", "await _one_craft(recipe)\n\t\tif not failures.is_empty():return\n\t\tawait _one_craft(recipe)")
    modules={"craft_twice.gd":case,"use_crafted_boxes.gd":Path('.validation/tools/validation/use_crafted_boxes.gd').read_text()}
    with zipfile.ZipFile(local,'w') as out:
        emitted=set()
        while modules:
            name,source=modules.popitem()
            if name in emitted:continue
            assert re.fullmatch(r'[A-Za-z_0-9/]+\.gd',name)
            out.writestr('tests/'+name,source)
            emitted.add(name)
            for path in re.findall(r'res://tests/([A-Za-z_0-9/]+\.gd)',source):
                if (tests/path).is_file() and path not in emitted:
                    modules[path]=(tests/path).read_text()
    return local

def exercise(tag,runtime,case,user):
    settings=dict(env,XDG_DATA_HOME=str(user/'data'),XDG_CACHE_HOME=str(user/'cache'),XDG_CONFIG_HOME=str(user/'cfg'),
                  TWILIGHT_BAKE_DISK_REQUIRED='1')
    loader=work/('play_'+case+'.gd')
    loader.write_text(f'''extends SceneTree
func _initialize() -> void:
	if not ProjectSettings.load_resource_pack("{support}",false) or not ProjectSettings.load_resource_pack("{test_overlay(tag)}",false):
		quit(4)
		return
	var scenario: Script=load("res://tests/{case}.gd")
	if scenario==null or not scenario.can_instantiate():
		quit(5)
		return
	call_deferred("set_script",scenario)
	call_deferred("run")
''')
    p=subprocess.run([str(engine),'--headless','--main-pack',str(runtime),'--script',str(loader),
                      '--',f'--source523-pack={pack}',f'--pack={pack}/ui','--require-ticket-ui'],
                      cwd=work,env=settings,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=630)
    seen=False
    marker="WORLD_TREE_CRAFT_RESULT " if case=='craft_twice' else "BRIDGE_RESULT "
    lines=p.stdout.splitlines()
    for s in lines:
        if s.startswith(marker):seen=True
        if s.startswith(('BRIDGE_','WORLD_TREE_CRAFT_RESULT ','SHOP_LIST_BENCH ')) or '_FAIL' in s or 'SCRIPT ERROR' in s or 'Parse Error' in s:
            print('PAIR_JOB',tag,case,s[:290],flush=True)
    print('PAIR_JOB touch result',tag,case,p.returncode,seen,flush=True)
    return seen and not p.returncode and not any('SCRIPT ERROR' in s or 'Parse Error' in s for s in lines)

cross=work/'preexisting'
first=exercise('base',plain,'craft_twice',cross)
second=first and exercise('ticket',candidate,'use_crafted_boxes',cross)
same=work/'candidate_only'
third=exercise('ticket',candidate,'craft_twice',same)
fourth=third and exercise('ticket',candidate,'use_crafted_boxes',same)
print('PAIR_JOB all touches',first,second,third,fourth,flush=True)
assert all(x[0]['craft']['tickets']==2 for x in [a,b,c,d])
# Compare the complete original outputs while accounting for the narrow
# addition to the registry. A whole-model digest mismatch remains visible.
assert a[0]['craft']['sha']==b[0]['craft']['sha']
assert c[0]['craft']['sha']==d[0]['craft']['sha']
before=b[0]['models']['sections']
after=c[0]['models']['sections']
changed=sorted(k for k in before.keys()|after.keys() if before.get(k)!=after.get(k))
removed=set(b[3])-set(c[3])
added=set(c[3])-set(b[3])
mutated={k for k,v in b[3].items() if k in c[3] and c[3][k]!=v}
print('PAIR_JOB sections',sorted(before),'changed',changed, 'catalog',len(b[3]),len(c[3]),'removed',len(removed),'mutated',len(mutated),'new',len(added),sorted(added)[:18],flush=True)
assert not removed and not mutated
assert a[3]==b[3] and c[3]==d[3]
assert all(before[k]==after[k] for k in ('recipes','enchantment','equipment_runtime','raw_recipes','source_archive_sha256'))
assert b[2]['equipment_rules_runtime'][1]==c[2]['equipment_rules_runtime'][1]
assert all(all(x[0]['models'][k]==b[0]['models'][k] for k in ('ids','recipes','evidence')) for x in [a,c,d])
assert all(d[1].get(name,[None])[0]=='hit' for name in REQUIRED)
assert c[2]==d[2] and len(c[2])==9
assert first and second and third and fourth

assert target
