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
def combine(src):
    base='b1d084aedf3944037bc7b2179fec0a58b9d53a64'
    refs={"1864":"ffcce20b0589c142fe12be08386d2a9eadeb389c","1865":"b9fef9cb4e79a74cb78c2466490d79c667a268b3","1866":"940414f450dbd65954a5a91fa118683463cfe408","1867":"ce772e9ca581da25bad75fb6ea6cc99d02e998fc"}
    wanted={"1864":{"scripts/skills/skill_service.gd":"127c33b99f4b3dc9ee12d66eae6d0fbf02d89290","scripts/ui/original_ui/source_main_skill_detail.gd":"4d1c02be9d9a87d6f8df63b0ccffb15cbf60682d","scripts/ui/original_ui/source_main_skill_window.gd":"7a72fe40516e85fc31d4b7cec61f88208207701c","scripts/ui/renewal_skills.gd":"0427b6f6f57472ee7f8792fc0a82c4c543b34c2f","scripts/world.gd":"f78c4224a78b1377573db938802cb29c786eb58f","tests/village_support_main_test.gd":"5191751e059e47c4e42a8cda5fa31c479fb91f16"},"1865":{"scripts/loot/box_open_quantity.gd":"90438dd189def10d1b438469c86840a59cf9d498","scripts/loot/carried_weight523.gd":"363827923bead33f3de4f5c549439b376374e03b","scripts/shop/shop_box_quantity.gd":"f243d61250e826d86cd60e6f35e97643d02527ef","tests/bag_box_quantity_main_test.gd":"d9b7d17471404421d277d1fc27849afbe4ebf9b3","tests/shop_bag_openings_main_test.gd":"c041ac6bdb4f4c80b349459cc41b800c8a73b7c0","tests/shop_original_rules523_main_test.gd":"9f3278e201d0b274117b2ef2e529c68f01cef55d","tests/source523_cash_box_open_test.gd":"8c42c396026a6fcdd5829a0602efab31666f5e9e"},"1866":{"scripts/animation/original_source_preview.gd":"ca9c4249a2324b67dbf6f98df27f18dfcc2ff59b","scripts/monster.gd":"799a34d12a94aebd5910300b2050fb3c4057ed7c","scripts/monsters/current523_source_bank_view.gd":"c5e1d4b68a8f8cdfe034231045487c78cd6e8808","tests/monster_ground_main_test.gd":"1a92bad45385023aba3cfaa48625e25861a091c2","tests/town_npc_far_tap_main_test.gd":"b2ff281f180fdcb1e85c75c6ecca7681a8019dcc"},"1867":{"scripts/maps/current523_aden_source_field.gd":"78d2a32a546867a5b3b93a83906a151dc7a6f13e","tests/aden_bonfire_main_test.gd":"c78ad2f6ad013089718d1b305ef0ab60d7f1d284"}}
    def git(*a):
        return subprocess.check_output(["git",*a],cwd=src,text=True).strip()
    assert git("rev-parse","HEAD")==base
    used=set()
    for (n,ref),cnt in zip(refs.items(),(6,7,5,2)):
        git("fetch","--no-tags","--depth=1","--filter=blob:none","origin",ref)
        files=git("diff","--name-only",base,ref).splitlines()
        assert set(files)==set(wanted[n]) and len(files)==cnt and used.isdisjoint(files) and all(x.startswith(("tests/","scripts/")) and x.endswith(".gd") for x in files), (n,files)
        git('restore','--source='+ref,'--staged','--worktree','--',*files)
        for f in files: assert git("rev-parse",":"+f)==wanted[n][f]
        used.update(files)
    assert len(used)==20 and set(git('diff','--cached','--name-only',base).splitlines())==used
    print("PAIR_JOB COMBINED",git('write-tree'),len(used),flush=True)

root=work/'isolated'
run("git","worktree","add","--detach",root,commit)
combine(root)
os.chdir(root)
tree=subprocess.check_output(['git','write-tree'],text=True).strip()
note("combined tree",tree)
commit=subprocess.check_output(["git","-c","user.name=Isolated replay","-c","user.email=local@localhost","commit-tree",tree,"-p",commit,"-m","Temporary offline combined build"],text=True).strip()
run("git","switch","--detach",commit)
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
		"identity":str(world.character_display_name).sha256_text(),
		"gold":world.gold,
		"quickslots":JSON.stringify(world.quickslots,"",true,true).sha256_text(),
		"equipment_slots":JSON.stringify(world.equipped_items,"",true,true).sha256_text(),
		"inventory_data":JSON.stringify(world.inventory,"",true,true).sha256_text(),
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
    note('direct cold builds',name,sorted(duplicates))
    return save,datafile,{k:obs[k] for k in ('equipment','weights','bindings','boxes','inventory','identity','gold','quickslots','equipment_slots','inventory_data')},values
def isolated(name):
    profile=work/name
    env1=profile_env(profile)
    install=profile/'install'
    prep.stage_selection(source,install)
    if (install/'startup_bakes').exists():(install/'startup_bakes').rename(profile/'excluded-cache')
    assert prep.installed_selection(source)==prep.installed_selection(install)
    return profile,install,env1
def stage_local(profile,env1):
    staged=ota.run_startup_tool(engine,old,'stage_startup_ota',[local_feed,candidate],profile,env1,350)
    assert 'STARTUP_OTA_STAGED '+digest+'\n' in staged
profile,install,env1=isolated('reference')
save,before,prior,oldmodels=measure(profile,install,'official-cold',True,False)
assert len(oldmodels)==9
a,b,v,wm=measure(profile,install,'official-warm',False,False)
note('baseline save',a==save,b==before,[k for k in prior if prior[k]!=v[k]])
stage_local(profile,env1)
assert b==ota.sha256(save)
x,y,z,repeat=measure(profile,install,'upgrade',False,True)
note('transition save',x==a,y==b,[k for k in v if v[k]!=z[k]])
j,e,t,rt=measure(profile,install,'restart',False,True)
note('restart save',j==x,e==y,[k for k in t if t[k]!=z[k]])
fresh,clean,env2=isolated('independent')
stage_local(fresh,env2)
q,u,d,newmodels=measure(fresh,clean,'ordinary-cold',True,True)
note('direct comparison',sorted(k for k in REQUIRED if oldmodels.get(k)!=newmodels.get(k)),[k for k in d if d[k]!=prior[k]])
assert oldmodels==wm==repeat==rt==newmodels and x==a==save==j and t==z==v
