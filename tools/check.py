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

stage('base')
stage('ticket')
root=work/'ticket-ref'
feature="0313df63c8c5c32db5bd37d6e1b893a02cae097d"
subprocess.run(['git','fetch','--depth=1','--no-tags','origin',feature],cwd=root,check=True)
for path,sha in [["scripts/shop/market_removal_policy523.gd","b8a0178fa8845590fa5121e6fb498bf28ef951a8"],["tests/world_tree_craft_main_test.gd","117b56ddd728879c28d7c7532838fffe30c7df09"]]:
    member=subprocess.check_output(['git','show',feature+':'+path],cwd=root)
    assert hashlib.sha1(('blob '+str(len(member))+'\0').encode()+member).hexdigest()==sha
    (root/path).write_bytes(member)
    if path.startswith('tests/'):shutil.copyfile(root/path,stages['ticket']/path)
print('PAIR_JOB provisional program',pinned['ticket'],feature,subprocess.check_output(['git','diff','--name-only'],cwd=root,text=True).splitlines(),flush=True)
(root/replay.PRODUCER_IMPORT).write_text(ticket['producer_import'])
subprocess.run([str(engine),'--headless','--editor','--import','--path',str(root),'--quit'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True,timeout=900)
subprocess.run(['git','restore','--worktree','--',*['data/lineagem_base508/monster_full/monster_missing_members.'+ext+'.translation' for ext in ('bytes','name','crc32')]],cwd=root,check=True)
clean=work/'clean'
prep.stage_selection(pack,clean)
(clean/'startup_bakes').rename(work/'input-seed-backup')
assert prep.installed_selection(pack)==prep.installed_selection(clean)
out=work/'bundle'
result=subprocess.run([sys.executable,'tools/boot/prepare_private_startup.py','--godot',str(engine),'--source523-pack',str(clean),'--output',str(out),'--compact'],cwd=root,capture_output=True,text=True,timeout=3600)
if result.returncode:
    print('PLAY private error',result.stderr[-800:].replace('\n',' '),flush=True)
    sys.exit(1)
summary=json.loads((out/'verification.json').read_bytes())
print('PAIR_JOB built',summary["files"],summary["archive_bytes"],summary["verification"],flush=True)
import zipfile
from build_startup_bakes import REQUIRED
def entries(directory):
    result={}
    for f in sorted(directory.glob("twilight523-startup-*.zip")):
        print("PAIR_JOB private bundle",f.stat().st_size,hashlib.sha256(f.read_bytes()).hexdigest(),flush=True)
        with zipfile.ZipFile(f) as archive:
            result.update(json.loads(archive.read('startup_bakes.json'))['files'])
    return result
oldfiles=entries(temp/'archive')
fresh=entries(out)
print('PAIR_JOB files',len(oldfiles),len(fresh), 'removed',len(set(oldfiles)-set(fresh)), 'added',len(set(fresh)-set(oldfiles)),flush=True)
for field in ['key','sha256']:
    changed=[name for name in sorted(fresh) if fresh[name][field]!=oldfiles.get(name,{}).get(field)]
    print("PAIR_JOB changed",field,len(changed),sorted(set(changed)&REQUIRED),sorted(set(changed)-REQUIRED)[:28],flush=True)
candidate=out/'twilight-private-android.pck'
new= startup_ota.read_pack(candidate)
previous=startup_ota.read_pack(plain)
print("PAIR_JOB pin comparison",previous.members.get(prep.SEED_MEMBER)==new.members.get(prep.SEED_MEMBER),previous.metadata.get(startup_ota.PIN)==new.metadata.get(startup_ota.PIN),flush=True)
assert json.loads((out/'source523_seed.json').read_bytes())['source']==pins['source']
print('PAIR_JOB new approval needed',json.loads((out/'source523_seed.json').read_bytes())['archives']!=pins['archives'],flush=True)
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
with zipfile.ZipFile(support,'w') as artwork:
    for sub in ('assets','.godot/imported'):
        for src in (base/sub).rglob('*'):
            if src.is_file() and src.suffix not in ('.gd','.gdc','.json'):
                artwork.write(src,src.relative_to(base).as_posix())
    assert 'assets/maps/aden/ground.gdshader' in artwork.namelist()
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


normal=work/'installed'
prep.stage_selection(clean,normal)
env=os.environ.copy()
env0=dict(env,XDG_DATA_HOME=str(work/'prepare'),TWILIGHT_ENTRY_RESULT=str(work/'report.json'),TWILIGHT_PREPARED_ARCHIVES=json.dumps([str(f) for f in out.glob("twilight523-startup-*.zip")]),TWILIGHT_PREPARED_SOURCE_KEY=pins['source'])
prep.run_game(engine,candidate,root/'tools/boot/verify_private_startup_install.gd',normal,work,env0,600)
pack=normal
print('PAIR_JOB second-install',len(json.loads((work/'report.json').read_bytes())['models']),flush=True)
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


same=work/'ticket-test'
first=exercise('ticket',candidate,'craft_twice',same)
second=first and exercise('ticket',candidate,'use_crafted_boxes',same)
c=launch('candidate-1',candidate)
d=launch('candidate-2',candidate)
for name in sorted(REQUIRED):
    print('PAIR_JOB revalidated',name,c[1].get(name),d[1].get(name),[fresh[name]['key'],fresh[name]['sha256']]==c[2].get(name),flush=True)

assert first and second and all(c[1].get(n,[None])[0]=='hit' and d[1].get(n,[None])[0]=='hit' and c[2].get(n)==[fresh[n]['key'],fresh[n]['sha256']] for n in REQUIRED)
