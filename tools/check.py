"""Reproduce only the release tool's signed, hash-only handoff, outside game checkout."""
from pathlib import Path
from collections import Counter
import json, os, sys, re, subprocess, zipfile
root=Path.cwd()
sys.path[:0]=[str(root/'tools/android'),str(root/'tools/boot')]
import published_startup as publish
import replay_published_startup as replay
import startup_ota as ota
import prepare_private_startup as prep
from build_startup_bakes import REQUIRED
tmp=Path(os.environ['RUNNER_TEMP'])
work=tmp/'proof'
work.mkdir()
source=tmp/'source523'
bundle=tmp/'archive'
pin=bundle/'source523_seed.json'
engine=str(tmp/'Godot_v4.7.2-stable_linux.x86_64')
version=subprocess.check_output([engine,'--version'],text=True).strip()
commit='8b3ceaecb535d5eaada752a67208c143daa26fe2'
assert subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()==commit
def note(*v):
    print('REVIEW',*v,flush=True)
def run(*args,**kw):
    subprocess.run(args,timeout=1800,check=True,**kw)
def stamp(code):
    p=root/'export_presets.cfg'
    text=re.sub(r'^version/code=.*$',f'version/code={code}',p.read_text(),flags=re.M)
    p.write_text(re.sub(r'^version/name=.*$',f'version/name="523.{code}"',text,flags=re.M))
    g=root/'project.godot'
    text=re.sub(r'^config/version=.*\n','',g.read_text(),flags=re.M)
    g.write_text(text.replace('[application]\n',f'[application]\nconfig/version="523.{code}"\n',1))
    run('python3','tools/android/update_pack.py','build-info','--version-code',str(code),'--version-name',f'523.{code}','--commit',commit,'--godot-version',version)
def shell(path):
    tools=Path(os.environ['ANDROID_HOME'])/'build-tools/36.0.0'
    cert=subprocess.check_output([tools/'apksigner','verify','--print-certs',path],text=True)
    digest=re.findall(r'Signer #\d+ certificate SHA-256 digest: ([0-9a-f]{64})',cert)
    assert len(digest)==1
    run(tools/'zipalign','-c','-P','16','4',path)
    dest=work/path.stem
    dest.mkdir()
    run('unzip','-q',path,'assets/*','-d',dest)
    runtime=dest/'shell.pck'
    run(engine,'--headless','--path',root,'--script','tools/android/pack_shell.gd','--',dest/'assets',runtime)
    receipt=publish.read_apk_receipt(path,ota.sha256(path),ota.read_pack(runtime))
    note('signed',path.name,ota.sha256(path),digest,ota.sha256(runtime))
    return runtime,digest,receipt
previous=tmp/'twilight-update-1787.pck'
feed=tmp/'update.json'
official=ota.official_identity(feed,previous)
assert official['commit']=='45634a7639d3c73abcea4bb9a49dc2b0d307f8a8' and official['version_code']==1787 and official['pck_sha256']=='9b7d5c2946c1e11279693fe24c7c57c2f97c0f8c9f1220b361d64ffd56ddf271'
pub=ota.read_pack(previous,capture=replay.capture)
src=json.loads(pin.read_bytes())['source']
assert set(publish.selection_bindings(source).values())=={src}
clean=work/'clean'
prep.stage_selection(source,clean)
(clean/'startup_bakes').rename(work/'prior-index')
assert prep.installed_selection(source)==prep.installed_selection(clean)
# Restore the exact importer input recorded by the checked public PCK.
(root/replay.PRODUCER_IMPORT).write_bytes(pub.metadata[replay.PRODUCER_IMPORT])
run(engine,'--headless','--editor','--path',root,'--import')
translations=['data/lineagem_base508/monster_full/monster_missing_members.'+ext+'.translation' for ext in ('bytes','name','crc32')]
run('git','restore','--worktree','--',*translations)
stamp(1787)
old,signer,oldpin=shell(tmp/'TWILIGHT.apk')
assert ota.pack_build(ota.read_pack(old))==ota.pack_build(pub) and json.loads(oldpin)==dict(json.loads(pin.read_bytes()),release_tag='startup-523.1779')
env=dict(os.environ)
# Use only the game's checked-in public playtest signing configuration.
for line in (root/'.github/workflows/twilight-android-playtest-apk.yml').read_text().splitlines():
    row=re.fullmatch(r'\s*echo "(GODOT_ANDROID_KEYSTORE_RELEASE_\w+)=(.*)" >> "\$GITHUB_ENV"',line)
    if row: env[row[1]]=row[2].replace('$GITHUB_WORKSPACE',str(root))
assert all(env.get('GODOT_ANDROID_KEYSTORE_RELEASE_'+field) for field in ['PATH','USER','PASSWORD'])
apk=work/'prepared.apk'
run(engine,'--headless','--path',root,'--export-release','Android',apk,env={**env,prep.SEED_ENV:str(pin)})
prepared,cert,embedded=shell(apk)
assert cert==signer and embedded==pin.read_bytes()
assert ota.pack_build(ota.read_pack(prepared))["compat_key"]==ota.pack_build(pub)["compat_key"]
# The existing tools/android/reseal.sh builds the proof against the clean
# prepared shell's own feed. The real shipping APK is used below for each OTA.
shell_feed=work/'prepared-feed.json'
run('python3','tools/android/update_pack.py','feed','--pack',prepared,'--base-url','https://example.invalid','--output',shell_feed)
stamp(1788)
candidate=work/'verified.pck'
status=work/'status.json'
run('python3','tools/android/published_startup.py','--godot',engine,'--root',root,'--prepared-apk',apk,
    '--prepared-apk-sha256',ota.sha256(apk),'--android-shell',prepared,'--previous-feed',shell_feed,
    '--previous-pack',prepared,'--archive-dir',bundle,'--release-tag','startup-523.1779',
    '--selection',src+'='+str(clean),'--output',candidate,'--status',status,'--timeout','1500')
result=json.loads(status.read_bytes())
note('verification',result)
assert result['status']=='included'
ticket=tmp/'public-ticket.json'
run('python3','tools/android/replay_published_startup.py','seal','--verified',candidate,'--status',status,'--output',ticket)
checked=json.loads(ticket.read_bytes())
replay.validate_ticket(checked)
assert replay.source_tree(root)==checked['source_tree_sha256']
assert checked['producer_import']==(root/replay.PRODUCER_IMPORT).read_text()
assert checked['pin']==dict(json.loads(pin.read_bytes()),release_tag='startup-523.1779')
rows=next(iter(checked['proof']['sources'][src].values()))
assert REQUIRED<=rows.keys() and len(rows)==445 and checked['pin']==json.loads(oldpin)
note('proof',len(rows),'keys',sum(v['key']==v['previous_key'] for v in rows.values()),'mandatory',len(REQUIRED),checked['runtime_sha256'])
# Prove chooser installation against the signed shipping APK as a mounted OTA.
# The published branch keeps accepted entries under _installed_reuse.
chooser=work/'verify_choice.gd'
installer=(root/'tools/boot/verify_private_startup_install.gd').read_text()
assert installer.count('STARTUP._prepared_files.keys()')==1
chooser.write_text(installer.replace('STARTUP._prepared_files.keys()','STARTUP._installed_reuse.keys()'))
pin1=checked['pin']['archives'][0]
digest=ota.sha256(candidate)
local_feed=work/'next.json'
record=ota.pack_build(ota.read_pack(candidate))
record.update(file=f"twilight-update-{record['version_code']}.pck",sha256=digest,size=candidate.stat().st_size,url='https://example.invalid/twilight-update.pck')
local_feed.write_bytes(ota.encode(record))
stock=(root/'tools/boot/benchmark_full_startup.gd').read_text()
needle='\n\t_write()\n\nfunc _probe_movement'
assert stock.count(needle)==1
extra="""
	var live_shop: Object = world.source_shop
	var view: Dictionary = {}
	for code: Variant in live_shop._bindings:
		var product: Dictionary = live_shop._bindings[code]
		var record: Dictionary = product.get("record",{})
		view[code]=[product.get("name",""),record.get("sourceId",""),record.get("grade",""),record.get("weight",-1),record.get("desc","")]
	var cash: Variant=load("res://scripts/shop/source523_cash_packages.gd")
	var cfg: Variant=load("res://scripts/boot/startup_bake_pack.gd")
	var observed: Dictionary={
		"equipment":world.patch523_equipment.digest,
		"weight_count":world.item_weight_index.size(),
		"weights":JSON.stringify(world.item_weight_index,"",true,true).sha256_text(),
		"bindings":JSON.stringify(view,"",false,true).sha256_text(),
		"count":view.size(),
		"boxes":JSON.stringify(cash._definitions,"",true,true).sha256_text(),
		"aden":world.current523_aden_source_active(),
		"save":ProjectSettings.globalize_path(world.save_path()),
		"inventory":world.inventory.size(),
		"pins":cfg.build_pins(expected_source).size(),
		"first_trial_archive_allowed":not cfg.installation_pin(expected_source,int(OS.get_environment("MEASURE_LENGTH")),OS.get_environment("MEASURE_HASH")).is_empty()
	}
	print("CHECK_PRODUCTS ",JSON.stringify(observed))"""
probe=work/'measure_public.gd'
probe.write_text(stock.replace(needle,extra+needle))


def profile_env(folder):
    (folder/'cache').mkdir(parents=True,exist_ok=True)
    return dict(os.environ,XDG_DATA_HOME=str(folder/'data'),XDG_CACHE_HOME=str(folder/'cache'),XDG_CONFIG_HOME=str(folder/'config'))
def measure(profile,install,name,first,updated):
    opts=profile/'opts.json'
    result=profile/(name+'.json')
    opts.write_text(json.dumps(prep.make_options(install)))
    game=dict(profile_env(profile),TWILIGHT_ENTRY_OPTIONS=str(opts),TWILIGHT_ENTRY_RESULT=str(result),
          TWILIGHT_FULLSTARTUP_CONDITION='first' if first else 'next',TWILIGHT_BAKE_DISK_REQUIRED='1',
          TWILIGHT_FULLSTARTUP_MOVEMENT_PROBE='1',TWILIGHT_FULLSTARTUP_BAG_PROBE='1',
          TWILIGHT_EXPECT_STARTUP_OTA_SHA=digest if updated else '',TWILIGHT_EXPECT_STARTUP_SOURCE=src,
          MEASURE_LENGTH=str(pin1['archive_bytes']),MEASURE_HASH=pin1['archive_sha256'])
    out,wall=prep.run_game(engine,old,probe,install,profile,game,1200)
    data=json.loads(result.read_bytes())
    obs=json.loads(next(x[len('CHECK_PRODUCTS '):] for x in out.splitlines() if x.startswith('CHECK_PRODUCTS ')))
    assert data['ok'] and data['startup_source_key']==src and obs['aden'] and data['bag_probe']['original_inventory_route']
    assert obs['first_trial_archive_allowed']
    logs=list((profile/'data').rglob('boot_progress.log'))
    assert len(logs)==1
    hits,duplicates,models=Counter(),set(),{}
    for line in logs[0].read_text().splitlines():
        r=dict(pair.split('=',1) for pair in line.split() if '=' in pair)
        k=r.get('stage')
        if r.get('ev')=='cache':
            hits[r.get('result')]+=1
            if k in REQUIRED:models.setdefault(k,('seed' if r.get('seed')=='true' else 'device') if r.get('result')=='hit' else r.get('reason'))
        if k in REQUIRED and r.get('ev')=='io' and r.get('op') in ('write','commit') and r.get('reason')=='ok':duplicates.add(k)
    move=data['phases_us']['first_movement_engine_us']/1000
    save=Path(obs.pop('save'))
    datafile=ota.sha256(save)
    assert save.is_relative_to(profile) and move>0
    note('world',name,move,wall,obs,dict(hits),models,sorted(duplicates))
    if updated:
        assert all(models.get(k) in ['seed','device'] for k in REQUIRED) and not duplicates
        if first:assert set(models.values())=={'seed'}
    return save,datafile,{k:obs[k] for k in ('equipment','weights','bindings','boxes','inventory')}
def test_case(name,existing):
    profile=work/name
    env1=profile_env(profile)
    install=profile/'install'
    prep.stage_selection(source,install)
    if existing:
        save,before,prior=measure(profile,install,'original',True,False)
    staged=ota.run_startup_tool(engine,old,'stage_startup_ota',[local_feed,candidate],profile,env1,350)
    assert 'STARTUP_OTA_STAGED '+digest+'\n' in staged
    result=profile/'chooser.json'
    settings=dict(env1,TWILIGHT_PREPARED_ARCHIVES=json.dumps([str(bundle/'twilight523-startup-01.zip')]),
                  TWILIGHT_PREPARED_SOURCE_KEY=src,TWILIGHT_ENTRY_RESULT=str(result))
    out,wall=prep.run_game(engine,old,chooser,install,profile,settings,650)
    receipt=json.loads(result.read_bytes())
    assert receipt['ok'] and receipt['archives']==1 and set(receipt['models'])==set(rows)
    assert prep.installed_selection(source)==prep.installed_selection(install)
    if existing:assert ota.sha256(save)==before
    note('chooser',name,receipt['elapsed_ms'],len(receipt['models']),'previous save retained' if existing else 'empty profile')
    a,b,c=measure(profile,install,name+'-first',not existing,True)
    if existing:assert save==a and c==prior
    x,y,z=measure(profile,install,name+'-again',False,True)
    assert x==a and c==z
    return c
assert test_case('fresh',False)==test_case('existing',True)
note('verified existing APK chooser, original bag, saves, Aden and mandatory 9/9',ota.sha256(ticket))
(tmp/'accepted-id').write_bytes(subprocess.check_output(['git','hash-object',ticket]))

# Only return the reviewed metadata which differs from what's already tracked.
prior=json.loads((root/replay.TICKET).read_bytes())
assert checked['pin']==prior['pin'] and checked['producer_import']==prior['producer_import']
assert checked['reference']['compat_key']==prior['reference']['compat_key']
def changes(old,new,path):
    if new==old:return
    if type(old)==type(new)==dict:
        assert set(old)==set(new)
        for k in sorted(new):changes(old[k],new[k],path+[k])
    else:
        assert path[0] in ('proof','reference','runtime_sha256','source_tree_sha256','verified_pck_sha256')
        assert path[0]!='proof' or path[-1] in ['key','previous_key','build_sha256']
        if path[0]!='reference':assert re.fullmatch('[0-9a-f]{64}',new)
        note('FIELD',json.dumps([path,new],separators=(',',':')))
changes(prior,checked,[])
note('VERIFIED_HASH',ota.sha256(ticket),subprocess.check_output(['git','hash-object',ticket],text=True).strip())
