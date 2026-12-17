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
commit="45634a7639d3c73abcea4bb9a49dc2b0d307f8a8"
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
old,signer,oldpin=shell(tmp/'TWILIGHT.apk')
assert ota.pack_build(ota.read_pack(old))==ota.pack_build(pub) and json.loads(oldpin)==dict(json.loads(pin.read_bytes()),release_tag='startup-523.1779')
checked=replay.ticket_from(root)
rows=next(iter(checked['proof']['sources'][src].values()))
assert len(rows)==445 and REQUIRED<=rows.keys() and checked['pin']==json.loads(oldpin)
note('official',official['commit'],official['pck_sha256'],len(rows))
import build_startup_bakes as bake
import build_startup_bake_reuse as reuse
import argparse, shutil, hashlib
prior_pin, indexes=publish.published_archives(pin.read_bytes(),bundle,'startup-523.1779')
assert json.loads(prior_pin)==json.loads(oldpin)
prior_index,previous_files=next(iter(indexes.items()))
assert len(indexes)==1 and len(previous_files)==445
assert all(meta['key']==rows[k]['previous_key'] and meta['sha256']==rows[k]['sha256'] for k,meta in previous_files.items())
patch="9e1bb5f5fa205c3f196efe3093414604a0cd9b44"
policy='scripts/shop/market_removal_policy523.gd'
run("git","fetch","--depth=1","--no-tags","--filter=blob:none","origin",patch)
run("git","checkout",patch,"--",policy)
assert subprocess.check_output(['git','hash-object',policy],text=True).strip()=='b8a0178fa8845590fa5121e6fb498bf28ef951a8'
assert subprocess.check_output(['git','diff','--cached','--name-only'],text=True).splitlines()==[policy]
run('git','-c','user.name=Private check','-c','user.email=local@invalid','commit','-m','Local 1787 plus reviewed World Tree policy',env=dict(os.environ,GIT_COMMITTER_DATE='2026-12-18T00:00:00Z',GIT_AUTHOR_DATE='2026-12-18T00:00:00Z'))
commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
note('local-only',commit,subprocess.check_output(['git','rev-parse','HEAD^{tree}'],text=True).strip())
assert replay.prepare(root,checked)=='ordinary'
(root/replay.PRODUCER_IMPORT).write_bytes(pub.metadata[replay.PRODUCER_IMPORT])
run(engine,'--headless','--editor','--path',root,'--import')
translations=['data/lineagem_base508/monster_full/monster_missing_members.'+ext+'.translation' for ext in ('bytes','name','crc32')]
run('git','restore','--worktree','--',*translations)
stamp(1788)
candidate=work/'local-only.pck'
ota.export_godot(root,engine,candidate,ordinary=True)
new=ota.read_pack(candidate,capture=replay.capture)
assert ota.is_plain_seed(new) and replay.apk_line(root,candidate)=='same'
assert ota.pack_build(new)['compat_key']==official['compat_key'] and ota.pack_build(new)['commit']==commit
note('same apk',pub.metadata[ota.PIN]==new.metadata[ota.PIN], 'producer import equal',pub.metadata[replay.PRODUCER_IMPORT]==new.metadata[replay.PRODUCER_IMPORT])
clean=work/'clean'
prep.stage_selection(source,clean)
(clean/'startup_bakes').rename(work/'prior-index')
assert prep.installed_selection(source)==prep.installed_selection(clean)
independent=work/'independent'
independent.mkdir()
args=argparse.Namespace(godot=engine,previous_pack=old,candidate_pack=candidate,source523_pack=clean,timeout=1550)
cache,eng,first=ota.compile_startup_cache(args,new,src,independent,prepare_all=True)
fresh=reuse.read_verified_cache(cache,only=set(previous_files),required=REQUIRED)
assert fresh.keys()==previous_files.keys(), sorted(set(previous_files)-fresh.keys())
expected={'equipment_rules','equipment_rules_catalog_records','world_initial_item_weights'}
changed={k for k in fresh if fresh[k]['sha256']!=previous_files[k]['sha256'] or fresh[k]['bytes']!=previous_files[k]['bytes']}
keys={k for k in fresh if fresh[k]['key']!=previous_files[k]['key']}
note('independent',len(fresh),first,'changed',len(changed),sorted(changed)[:40],'keys',len(keys),sorted(keys)[:40])
assert changed & REQUIRED==expected
assert len(changed)<40 and changed<=keys
delta_dir=work/'delta'
delta_dir.mkdir()
delta_entries=bake.collect(cache,only=changed)
delta=delta_dir/'ticket-changes.zip'
dp=bake.write_archive(delta,delta_entries)
bake.check_crc(delta)
di,den=reuse.read_pinned_archive(delta,dp)
assert den=={k:fresh[k] for k in changed}
note('delta zip',dp)
manifest=ota.encode(dict(input_sha256=ota.sha256(bundle/'twilight523-startup-01.zip'),changes=dp,keys={k:fresh[k]['key'] for k in sorted(keys-changed)}))
note('reconstruction metadata',len(manifest),ota.digest(manifest))
def unpack_exact(archive,pinrow,target):
    _,metas=reuse.read_pinned_archive(archive,pinrow)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        members=set(z.namelist())
        assert len(members)==len(z.infolist())
        members.remove(bake.INDEX)
        for name,row in metas.items():
            assert re.fullmatch('[a-zA-Z_0-9]+',name)
            out=target/(name+'.bin')
            with out.open('xb') as stream:
                for n in range((row.get('stored_bytes',row['bytes'])+bake.CHUNK-1)//bake.CHUNK):
                    part='data/'+name+'/'+str(n)
                    members.remove(part)
                    stream.write(z.read(part))
            assert ota.sha256(out)==row.get('stored_sha256',row['sha256']) and out.stat().st_size==row.get('stored_bytes',row['bytes'])
    assert not members
    return metas
original=work/'original'
original.mkdir()
prev=unpack_exact(bundle/'twilight523-startup-01.zip',json.loads(oldpin)['archives'][0],original)
again=unpack_exact(delta,dp,delta_dir)
combined={}
for k in sorted(previous_files):
    if k in again:
        row,path=again[k],delta_dir/(k+'.bin')
    else:
        row,path=prev[k].copy(),original/(k+'.bin')
        row['key']=json.loads(manifest)['keys'].get(k,row['key'])
    assert all(row[x]==fresh[k][x] for x in ['key','bytes','sha256'])
    combined[k]=(row,path)
private=work/'reconstructed'
private.mkdir()
parts=bake.write_shards(private,combined)
assert len(parts)==1
archive=private/'twilight523-startup-01.zip'
newpin=private/'source523_seed.json'
newpin.write_bytes(ota.encode(dict(schema=bake.BUILD_SCHEMA,source=src,archives=parts)))
approved=reuse.approved_indexes(newpin.read_bytes(),src)
actual,files=reuse.read_pinned_archive(archive,parts[0])
assert approved=={actual} and actual!=prior_index and set(files)==set(previous_files)
attest=publish.selection_proof({actual:files},fresh)
assert set(attest[actual])==set(files)
note('reconstructed',len(files),parts[0],ota.sha256(newpin),'raw same',sum('encoding' not in x for x in files.values()))
candidate=work/'candidate-private.pck'
ota.export_godot(root,engine,candidate,ordinary=True,seed_pin=newpin)
updated=ota.read_pack(candidate)
assert updated.metadata[ota.SEED]==newpin.read_bytes()
assert ota.same_except_cache_order(updated,{**new.members,ota.SEED:(len(newpin.read_bytes()),ota.sha256(newpin))},new)
assert ota.pack_build(updated)['compat_key']==official['compat_key']
# The published branch keeps accepted entries under _installed_reuse.
chooser=work/'verify_choice.gd'
installer=(root/'tools/boot/verify_private_startup_install.gd').read_text()
assert installer.count('STARTUP._prepared_files.keys()')==1
chooser.write_text(installer.replace('STARTUP.select(pack.root, "", source)','STARTUP.select(pack.root, "", source, true)').replace('STARTUP._prepared_files.keys()','STARTUP._installed_reuse.keys()'))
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
    values={}
    for k in sorted(REQUIRED):
        if models.get(k)=='seed':
            values[k]=(rows[k]['key'],rows[k]['sha256'])
        else:
            meta=logs[0].parent/'current523_bake'/(k+'.json')
            if not meta.exists():continue
            raw=json.loads(meta.read_bytes())
            binary=meta.parent/raw.get('file',k+'.bin')
            assert raw['sha256']==ota.sha256(binary)
            values[k]=(raw['key'],raw['sha256'])
    note("key comparison",name,len(values),[k for k in REQUIRED if values.get(k,('', ''))[0]!=rows[k]['key']], "digest changes",[k for k in REQUIRED if values.get(k,('', ''))[1]!=rows[k]['sha256']])
    assert not duplicates and len(values)==9 and all(v=='seed' for v in models.values()),(duplicates,models)
    return save,datafile,{k:obs[k] for k in ('equipment','weights','bindings','boxes','inventory')},values
profile=work/'existing'
env1=profile_env(profile)
install=profile/'install'
prep.stage_selection(source,install)
result=profile/'chooser.json'
def choose(script,zipfile,mode):
    settings=dict(env1,TWILIGHT_PREPARED_ARCHIVES=json.dumps([str(zipfile)]),
              TWILIGHT_PREPARED_SOURCE_KEY=src,TWILIGHT_ENTRY_RESULT=str(result),PRIVATE_CHECK_MODE=mode)
    result.unlink(missing_ok=True)
    out,wall=prep.run_game(engine,old,script,install,profile,settings,650)
    if mode in ('cancel','reject'):
        assert 'PRESERVED '+mode in out and not result.exists()
        return
    receipt=json.loads(result.read_bytes())
    assert receipt['ok'] and receipt['archives']==1 and set(receipt['models'])==set(rows)
    assert prep.installed_selection(source)==prep.installed_selection(install)
    note('chooser',mode,len(receipt['models']),receipt['elapsed_ms'])
choose(chooser,bundle/'twilight523-startup-01.zip','before')
save,before,prior,oldmodels=measure(profile,install,'official',True,False)
assert len(oldmodels)==9
def snapshot():
    assert prep.installed_selection(source)==prep.installed_selection(install)
    assert reuse.installed_index(install,prior_index)==previous_files
    return {p.name:ota.sha256(p) for p in (install/'startup_bakes'/prior_index).iterdir() if p.is_file()}
baseline=snapshot()
staged=ota.run_startup_tool(engine,old,'stage_startup_ota',[local_feed,candidate],profile,env1,350)
assert 'STARTUP_OTA_STAGED '+digest+'\n' in staged
assert ota.sha256(save)==before
note('staging preserved profile save',digest)
pin1=parts[0]
verify=work/'check_install.gd'
verify.write_text(installer.replace('\tpack._picker.files_selected.emit', '''
	if OS.get_environment("PRIVATE_CHECK_MODE")=="cancel":
		pack._later.pressed.emit()
		if pack.installer_open():_fail("unexpected installer");return
		print("PRESERVED cancel")
		quit(0)
		return
	pack._picker.files_selected.emit''').replace('\tif pack._later.visible:', '''
	if OS.get_environment("PRIVATE_CHECK_MODE")=="reject":
		if not pack._later.visible or not ("SHA-256" in pack._status.text):
			_fail("unexpected rejection "+pack._status.text.left(150))
			return
		pack._later.pressed.emit()
		print("PRESERVED reject")
		quit(0)
		return
	if pack._later.visible:'''))
corrupt=work/'bad'/'twilight523-startup-01.zip'
corrupt.parent.mkdir()
shutil.copyfile(archive,corrupt)
with corrupt.open('r+b') as stream:
    stream.seek(1500)
    n=stream.read(1)[0]
    stream.seek(1500)
    stream.write(bytes([n^1]))
for mode,z in [('cancel',archive),('reject',corrupt),('after',archive)]:
    choose(verify,z,mode)
    assert baseline==snapshot() and ota.sha256(save)==before
    assert (install/'startup_bakes'/actual).exists()==(mode=='after')
    note('preserved',mode, len(baseline))
a,b,c,newmodels=measure(profile,install,'upgrade',False,True)
x,y,z,repeat=measure(profile,install,'restart',False,True)
assert a==x==save and c==z and repeat==newmodels and len(newmodels)==9
assert newmodels=={k:(fresh[k]['key'],fresh[k]['sha256']) for k in REQUIRED}
note('verified 9/9',before==b,sorted(k for k in prior if c[k]!=prior[k]))
