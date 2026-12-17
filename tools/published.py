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
commit='311d3bb9b9b77a108b2c6a90d3db546206572b0a'
assert subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()==commit
def note(*v):
    print('REVIEW',*v,flush=True)
def run(*args,**kw):
    subprocess.run(args,timeout=1800,check=True,**kw)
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
previous=tmp/'twilight-update-1779.pck'
feed=tmp/'public-feed.json'
official=ota.official_identity(feed,previous)
assert official['commit']==commit and official['version_code']==1779 and official['pck_sha256']=='7a8f1dd85c7e14f5aaba563dd37d83bf61077bda440e9df93fface6d1f35290a'
pub=ota.read_pack(previous,capture=replay.capture)
src=json.loads(pin.read_bytes())['source']
assert set(publish.selection_bindings(source).values())=={src}
clean=work/'clean'
prep.stage_selection(source,clean)
(clean/'startup_bakes').rename(work/'prior-index')
assert prep.installed_selection(source)==prep.installed_selection(clean)

old,signer,oldpin=shell(tmp/'1779.apk')
assert ota.pack_build(ota.read_pack(old))==ota.pack_build(pub) and not json.loads(oldpin)
candidate=tmp/'published.pck'
published_feed=tmp/'published.json'
actual=ota.official_identity(published_feed,candidate)
assert actual['version_code']>1779 and actual['compat_key']==official['compat_key']
changes=subprocess.check_output(['git','diff','--name-only',commit,actual['commit']],text=True).splitlines()
assert changes==[replay.TICKET]
updated=tmp/'update-tree'
run('git','worktree','add','--detach',updated,actual['commit'])
checked=replay.ticket_from(updated)
assert checked['pin']==dict(json.loads(pin.read_bytes()),release_tag='startup-523.1779')
rows=next(iter(checked['proof']['sources'][src].values()))
assert REQUIRED<=rows.keys()
replay.verify_publication(updated,candidate,published_feed,actual['commit'],'https://github.com/zoog136-hash/-/releases/download/playtest-latest',[tmp/'published.apk'])
apk_shell,cert,embedded=shell(tmp/'published.apk')
assert cert==signer and json.loads(embedded)==checked["pin"]
note('actual public',actual,ota.sha256(tmp/'published.apk'),'validated rows',len(rows))
for name in sorted(REQUIRED):
    row=rows[name]
    note('required key and digest',name,row['previous_key'],row['key'],row['sha256'],row['bytes'])
# Prove chooser installation against the signed shipping APK as a mounted OTA.
# The published branch keeps accepted entries under _installed_reuse.
chooser=work/'verify_choice.gd'
installer=(root/'tools/boot/verify_private_startup_install.gd').read_text()
assert installer.count('STARTUP._prepared_files.keys()')==1
chooser.write_text(installer.replace('STARTUP._prepared_files.keys()','STARTUP._installed_reuse.keys()'))
pin1=checked['pin']['archives'][0]
digest=ota.sha256(candidate)
local_feed=published_feed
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
def measure(profile,install,name,first,updated,installed=True):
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
    assert obs['first_trial_archive_allowed']==updated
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
    if updated and installed:
        assert all(models.get(k) in ['seed','device'] for k in REQUIRED) and not duplicates
        if first:assert set(models.values())=={'seed'}
    return save,datafile,{k:obs[k] for k in ('equipment','weights','bindings','boxes','inventory')}

def negative(profile,install,save,before,prior):
    def check():
        assert ota.sha256(save)==before and prep.installed_selection(source)==prep.installed_selection(install)
        assert not (install/'startup_bakes'/pin1['index_sha256']/'startup_bakes.json').exists()
    import shutil
    archive=bundle/'twilight523-startup-01.zip'
    bad=profile/'damaged.zip'
    shutil.copyfile(archive,bad)
    with bad.open("r+b") as f:
        f.seek(200000)
        v=f.read(1)
        f.seek(200000)
        f.write(bytes([v[0]^1]))
    for mode,path in [('damaged',bad),('interrupt',archive)]:
        check()
        negative_probe=work/(mode+'.gd')
        lines=installer.split('\twhile pack._choose.disabled:')[0]
        if mode=='damaged':
            lines+="""
	while pack._choose.disabled:
		await process_frame
	if not pack._status.text.contains("archive_sha_mismatch"):
		_fail("missing hash failure")
		return
	pack._later.pressed.emit()
	await process_frame
	print("REJECTED_HASH")
	quit()
"""
        else:
            lines+="""
	while pack._choose.disabled:
		await process_frame
		if pack._startup_install != null and pack._startup_install._file_index > 0:
			print("STOP_DURING_INSTALL")
			quit()
			return
	_fail("no installation in progress")
"""
        negative_probe.write_text(lines)
        env2=dict(profile_env(profile),TWILIGHT_PREPARED_ARCHIVES=json.dumps([str(path)]),TWILIGHT_PREPARED_SOURCE_KEY=src)
        out,wall=prep.run_game(engine,old,negative_probe,install,profile,env2,350)
        assert ('REJECTED_HASH' if mode=='damaged' else 'STOP_DURING_INSTALL') in out
        check()
        if mode=='interrupt':
            assert any((install/'startup_bakes'/pin1['index_sha256']).glob("*.bin"))
        note('negative',mode,'unpublished partial index, descriptors and save preserved',wall)
        a,b,c=measure(profile,install,mode+'-fallback',False,True,False)
        assert a==save and c==prior
        before=b
    return before

def test_case(name,existing):
    profile=work/name
    env1=profile_env(profile)
    install=profile/'install'
    prep.stage_selection(source,install)
    if existing:
        save,before,prior=measure(profile,install,'original',True,False)
    if name!='builtin':
        staged=ota.run_startup_tool(engine,old,'stage_startup_ota',[local_feed,candidate],profile,env1,350)
        assert 'STARTUP_OTA_STAGED '+digest+'\n' in staged
    if existing:before=negative(profile,install,save,before,prior)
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
def builtin_test():
    global old,chooser,digest
    old=apk_shell
    digest=''
    chooser=work/'builtin_chooser.gd'
    chooser.write_text(installer.replace('STARTUP.select(pack.root, "", source)','STARTUP.select(pack.root, "", source, true)').replace('STARTUP._prepared_files.keys()','STARTUP._installed_reuse.keys()'))
    return test_case('builtin',False)
checks={}
errors=[]
for label,callback in [('fresh',lambda:test_case('fresh',False)),('existing',lambda:test_case('existing',True)),('builtin',builtin_test)]:
    try:
        checks[label]=callback()
    except Exception:
        import traceback
        traceback.print_exc()
        errors.append(label)
assert not errors,errors
assert checks['fresh']==checks['existing']==checks['builtin']
note('verified existing APK chooser, original bag, saves, Aden and mandatory 9/9')
