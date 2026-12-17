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
commit="b1d084aedf3944037bc7b2179fec0a58b9d53a64"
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
previous=tmp/'twilight-update-1785.pck'
feed=tmp/'update.json'
official=ota.official_identity(feed,previous)
assert official['commit']=='b1d084aedf3944037bc7b2179fec0a58b9d53a64' and official['version_code']==1785 and official['pck_sha256']=='86e5e15bc478632fc94a144a0275db0963a46ceb90f39e3a503cf4423ee8c5fc'
pub=ota.read_pack(previous,capture=replay.capture)
src=json.loads(pin.read_bytes())['source']
assert set(publish.selection_bindings(source).values())=={src}
old,signer,oldpin=shell(tmp/'TWILIGHT.apk')
assert ota.pack_build(ota.read_pack(old))==ota.pack_build(pub) and json.loads(oldpin)==dict(json.loads(pin.read_bytes()),release_tag='startup-523.1779')
checked=replay.ticket_from(root)
rows=next(iter(checked['proof']['sources'][src].values()))
assert len(rows)==445 and REQUIRED<=rows.keys() and checked['pin']==json.loads(oldpin)
note('official',official['commit'],official['pck_sha256'],len(rows))
commit="9e1bb5f5fa205c3f196efe3093414604a0cd9b44"
root=work/'isolated'
run("git","fetch","--depth=1","--no-tags","--filter=blob:none","origin",commit)
run("git","worktree","add","--detach",root,commit)
os.chdir(root)
assert subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()==commit
note("isolated ticket",commit)
note('seal status',replay.seal_state(root))
assert replay.prepare(root,checked)=='ordinary'
run(engine,'--headless','--editor','--path',root,'--import')
translations=['data/lineagem_base508/monster_full/monster_missing_members.'+ext+'.translation' for ext in ('bytes','name','crc32')]
run('git','restore','--worktree','--',*translations)
stamp(1786)
candidate=work/'local-only.pck'
ota.export_godot(root,engine,candidate,ordinary=True)
new=ota.read_pack(candidate,capture=replay.capture)
assert ota.is_plain_seed(new) and replay.apk_line(root,candidate)=='same'
assert ota.pack_build(new)['compat_key']==official['compat_key'] and ota.pack_build(new)['commit']==commit
note('same apk',pub.metadata[ota.PIN]==new.metadata[ota.PIN], 'producer import equal',pub.metadata[replay.PRODUCER_IMPORT]==new.metadata[replay.PRODUCER_IMPORT])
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
    if not updated:assert obs['first_trial_archive_allowed']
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
    return save,datafile,{k:obs[k] for k in ('equipment','weights','bindings','boxes','inventory')},values
profile=work/'existing'
env1=profile_env(profile)
install=profile/'install'
prep.stage_selection(source,install)
result=profile/'chooser.json'
settings=dict(env1,TWILIGHT_PREPARED_ARCHIVES=json.dumps([str(bundle/'twilight523-startup-01.zip')]),
              TWILIGHT_PREPARED_SOURCE_KEY=src,TWILIGHT_ENTRY_RESULT=str(result))
out,wall=prep.run_game(engine,old,chooser,install,profile,settings,650)
receipt=json.loads(result.read_bytes())
assert receipt['ok'] and receipt['archives']==1 and set(receipt['models'])==set(rows)
assert prep.installed_selection(source)==prep.installed_selection(install)

note('approved chooser',len(receipt['models']))
save,before,prior,oldmodels=measure(profile,install,'official',True,False)
assert len(oldmodels)==9
staged=ota.run_startup_tool(engine,old,'stage_startup_ota',[local_feed,candidate],profile,env1,350)
assert 'STARTUP_OTA_STAGED '+digest+'\n' in staged
assert ota.sha256(save)==before
note('staging preserved profile save',digest)
a,b,c,newmodels=measure(profile,install,'upgrade',False,True)
note('retention','same path',a==save,'same bytes',before==b,'same content',prior==c)
x,y,z,repeat=measure(profile,install,'restart',False,True)
assert a==x==save and c==z and repeat==newmodels and len(newmodels)==9
note('differences',sorted(k for k in prior if c[k]!=prior[k]))
note('required refresh',sorted(k for k in REQUIRED if newmodels[k]!=oldmodels[k]))
note('new payloads',sorted(k for k in REQUIRED if newmodels[k][1]!=oldmodels[k][1]))
note("finish",len(repeat),len([k for k in REQUIRED if oldmodels[k]==newmodels.get(k)]))
