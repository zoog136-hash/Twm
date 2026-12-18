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
stone='a25ccaaa7bfbb14981e89d45a1b43c6bf8da5898'
stonefiles=['scripts/domination/domination_stone_dismantle.gd','scripts/ui/original_ui/source_main_domination_stone_window.gd','tools/ui/build_client523_main_ui_pack.py','tests/domination_dismantle_main_test.gd']
run('git','fetch','--depth=1','--no-tags','--filter=blob:none','origin',stone)
run('git','checkout',stone,'--',*stonefiles)
assert set(subprocess.check_output(['git','diff','--cached','--name-only'],text=True).splitlines())==set(stonefiles+[policy])
run('git','-c','user.name=Private check','-c','user.email=local@invalid','commit','-m','Local 1787 plus reviewed World Tree and two original UI scenes',env=dict(os.environ,GIT_COMMITTER_DATE='2026-12-18T00:00:00Z',GIT_AUTHOR_DATE='2026-12-18T00:00:00Z'))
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
def prepare_ui(pack,temp,src):
    installed=pack/'ui'/'original_ui.json'
    assert hashlib.sha256(installed.read_bytes()).hexdigest()=='5cfa18bb592e9aeacbf1a2ea2a6a79e706c006c4b6318a9b10cf38da980b5be2'
    old=json.loads(installed.read_bytes())
    entries=temp/'entries.txt'
    entries.write_text('\n'.join(old['entries'])+'\n')
    private=temp/'extended'
    subprocess.run([sys.executable,'-c',"import json, sys\nfrom pathlib import Path\nfrom tempfile import TemporaryDirectory\nsys.path.insert(0, \"tools/ui\")\nfrom build_client523_main_ui_pack import build\nindex, installed, output = map(Path, sys.argv[1:])\nold = json.loads(installed.read_bytes())\nwith TemporaryDirectory() as entries_only:\n    receipt = build(index, output, repo=Path(entries_only), extra_members=old[\"entries\"])\nassert receipt[\"blockers\"] == 0\nnew = json.loads((output / \"original_ui.json\").read_bytes())\nfor key in (\"files\", \"atlases\"):\n    assert all(new[key].get(k) == v for k, v in old[key].items())\nextra = {\"UI/DominationStone/DominationStone_\" + k + \".csb\"\n         for k in (\"Tab_Dismantle\", \"DismantleBox\")}\nfor key in (\"scenes\", \"files\"):\n    assert set(new[key]) == set(old[key]) | extra",temp/'restored.json',installed,private],check=True,cwd=src)
    new=json.loads((private/'original_ui.json').read_bytes())
    sig=hashlib.sha256((private/'original_ui.json').read_bytes()).hexdigest()
    print('PLAY BUILD',sig,[(k,len(old[k]),len(new[k]),len(set(old[k])-set(new[k]))) for k in ['scenes','files','atlases']],flush=True)
    print('PLAY added',sorted(set(new['files'])-set(old['files']))[:10],flush=True)
    for k in ['files','atlases']:
        assert all(new[k].get(name)==v for name,v in old[k].items())
    assert not set(old['scenes'])-set(new['scenes'])
    assert all('UI/DominationStone/'+name+'.csb' in new['scenes'] for name in ['DominationStone_Tab_Dismantle','DominationStone_DismantleBox'])
    assert sig=='ed429324835cd50ba73261440d69a60061d872ee98440b0cddec6ca61fa53005'
    return private,sig
folder,ui_hash=prepare_ui(source,tmp,root)
desc=json.loads((source/'source523_pack.json').read_bytes())
prev_addons=json.loads((source/'source523_addons.json').read_bytes())
previous_ui=publish.section_of(desc,prev_addons,'ui')
ui_entry=dict(previous_ui,root='ui',manifest='ui/original_ui.json',manifest_sha256=ui_hash)
ui_entry.pop('pack_id',None)
newroot='ui_dm_523'
section=work/'scene-input.zip'
with zipfile.ZipFile(section,'x',allowZip64=False) as z:
    z.writestr('source523/source523_addon.json',ota.encode({'sections':{'ui':ui_entry}}))
    for path in sorted(folder.rglob('*')):
        if path.is_file():
            assert not path.is_symlink()
            z.write(path,'source523/ui/'+path.relative_to(folder).as_posix())
base_args=[]
for i in range(1,7):base_args.extend(['--base-zip',tmp/('input-'+str(i)+'.zip')])
def assemble(out,extra):
    run('python3','tools/pack/make_addon_pack.py',*base_args,'--section-from-zip','ui='+newroot+'='+str(section),*extra,'--output',out)
    report=json.loads((out/'addon_pack_report.json').read_bytes())
    assert report['requires_pack_id']==desc['pack_id'] and report['same_as_base']==0 and report['sections']==['ui']
    note('v2',report)
    return report
preview=work/'ui-only'
manifest=assemble(preview,[])
clean=work/'clean'
prep.stage_selection(source,clean)
(clean/'startup_bakes').rename(work/'previous-bakes')
assert not (clean/newroot).exists()
shutil.copytree(folder,clean/newroot)
with zipfile.ZipFile(preview/manifest['parts'][0]['file']) as z:
    entry=json.loads(z.read('source523/source523_addon.json'))['sections']['ui']
assert entry['manifest_sha256']==ui_hash and entry['root']==newroot
addons=dict(prev_addons,ui=dict(entry,pack_id=desc['pack_id']))
(clean/'source523_addons.json').write_bytes(ota.encode(addons))
old_src=src
src=publish.startup_source_key(desc,addons)
assert src!=old_src and src in publish.selection_bindings(clean).values()
note('fingerprints',old_src,src,ui_hash)
independent=work/'independent'
independent.mkdir()
args=argparse.Namespace(godot=engine,previous_pack=old,candidate_pack=candidate,source523_pack=clean,timeout=1550)
cache,eng,first=ota.compile_startup_cache(args,new,src,independent,prepare_all=True)

scope=prep.preparation_scope(prep.make_options(clean),ui_hash,True)
fresh=reuse.read_verified_cache(cache,required=scope)
note('v2 independent',len(fresh),first,'scope',len(scope))
private=work/'v2-seed'
summary=bake.build_release(cache,private,src,required=scope,compact_godot=engine,timeout=1000)
note('private v2 seed',summary)
newpin=private/'source523_seed.json'
parts=json.loads(newpin.read_bytes())['archives']
approved=reuse.approved_indexes(newpin.read_bytes(),src)
indexmap={}
extra=[]
files={}
for pos,part in enumerate(parts,1):
    arc=private/f'twilight523-startup-{pos:02d}.zip'
    digest,subset=reuse.read_pinned_archive(arc,part)
    assert digest in approved and files.keys().isdisjoint(subset)
    indexmap[digest]=subset
    files.update(subset)
    extra.extend(['--startup-zip',arc])
proof=publish.selection_proof(indexmap,fresh)
assert set(files)==set(fresh)==set().union(*[set(v) for v in proof.values()])
out=work/'v2'
report=assemble(out,extra)
assert set(report['startup'])==approved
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
            target_index=next(i for i,m in indexmap.items() if k in m) if updated else prior_index
            installed=reuse.installed_index(install,target_index)
            target=installed[k]
            assert target== (files[k] if updated else previous_files[k])
            data=install/'startup_bakes'/target_index/(k+'.bin')
            assert ota.sha256(data)==target.get("stored_sha256",target['sha256'])
            values[k]=(target['key'],target['sha256'])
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
new_src=src
src=old_src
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
from pathlib import Path
import os, subprocess, json, hashlib, shutil
cases={}
for case_kind,case,txt in [('base','first',"extends \"res://tests/original_production_lookup_main_test.gd\"\nconst TOP_MENU = preload(\"res://scripts/ui/original_ui/source_main_menu_bindings.gd\")\nconst LINKS = preload(\"res://scripts/acquisition523/item_acquisition523.gd\")\nconst TICKET = 361032\nconst RECIPES = [251312,251322]\n\nfunc result_marker() -> String:return \"WORLD_TREE_CRAFT_RESULT\"\nfunc pack_part_ran(source: String) -> bool:return not source.is_empty()\nfunc pack_part() -> String:return \"original ticket detail to verified 523 production and reload\"\n\nfunc fallback() -> void:\n\tvar policy: Script=preload(\"res://scripts/shop/market_removal_policy523.gd\")\n\tck(not policy.exempt(361052) and not policy.exempt(361142),\"no exemption without the sold ticket\")\n\tck(not OS.get_cmdline_user_args().has(\"--require-ticket-ui\"),\"ticket audit needs original tables and UI\")\n\tck(LINKS.connected_crafts(TICKET,{}).is_empty(),\"no fabricated recipes without mounted definitions\")\n\nfunc exact(_archive: String) -> void:\n\tfor i in 120:\n\t\tif h.original_main_ui_controller!=null and w.loading_readiness().get(\"ready\",false):break\n\t\tawait process_frame\n\tcontroller=h.original_main_ui_controller\n\tif not ck(is_instance_valid(controller),\"original Main HUD\"):return\n\tw.level=90\n\tw.gold=100000000\n\tw._clear_monsters()\n\tw._clear_drops()\n\tif not ck(_seed(TICKET,3) and _stock(TICKET)==3,\"three owned tickets\"):return\n\tck(w._save_game(true)==OK,\"save on 1787\")\n\tprint(\"PLAY_1787_TICKETS \",_stock(TICKET),\" \",w.gold)\n"),('trial','produce',"extends \"res://tests/original_production_lookup_main_test.gd\"\nconst TOP_MENU = preload(\"res://scripts/ui/original_ui/source_main_menu_bindings.gd\")\nconst LINKS = preload(\"res://scripts/acquisition523/item_acquisition523.gd\")\nconst TICKET = 361032\nconst RECIPES = [251312,251322]\n\nfunc result_marker() -> String:return \"WORLD_TREE_CRAFT_RESULT\"\nfunc pack_part_ran(source: String) -> bool:return not source.is_empty()\nfunc pack_part() -> String:return \"original ticket detail to verified 523 production and reload\"\n\nfunc fallback() -> void:\n\tvar policy: Script=preload(\"res://scripts/shop/market_removal_policy523.gd\")\n\tck(not policy.exempt(361052) and not policy.exempt(361142),\"no exemption without the sold ticket\")\n\tck(not OS.get_cmdline_user_args().has(\"--require-ticket-ui\"),\"ticket audit needs original tables and UI\")\n\tck(LINKS.connected_crafts(TICKET,{}).is_empty(),\"no fabricated recipes without mounted definitions\")\n\nfunc exact(_archive: String) -> void:\n\tfor i in 120:\n\t\tif h.original_main_ui_controller!=null and w.loading_readiness().get(\"ready\",false):break\n\t\tawait process_frame\n\tcontroller=h.original_main_ui_controller\n\tif not ck(is_instance_valid(controller),\"original Main HUD\"):return\n\tw.level=90\n\tw.gold=100000000\n\tw._clear_monsters()\n\tw._clear_drops()\n\tvar policy: Script=preload(\"res://scripts/shop/market_removal_policy523.gd\")\n\tvar runtime: Script=preload(\"res://scripts/loot/retired_runtime_items523.gd\")\n\tfor box: int in [361052,361142]:\n\t\tvar choices: Array=policy._direct_contents(box)\n\t\tck(choices.size()==(12 if box==361052 else 3),\"original direct choice count\")\n\t\tfor option: int in choices:\n\t\t\tck(not policy.box_row_removed(option) and not runtime.item(option),\"deliverable original ticket choice \"+str(option))\n\tvar links:=LINKS.connected_crafts(TICKET,w.crafting.recipes,true)\n\tvar expected: Array=[]\n\tfor id: int in RECIPES:\n\t\texpected.append(\"patch523:%d\"%id)\n\t# The popup also lists the recipe producing this ticket. Check both\n\t# directions against the actual rows before touching either spending row.\n\tvar found: Array=[]\n\tvar supplies: Array=[]\n\tfor link: Dictionary in links:\n\t\tvar original: Dictionary=w.patch523_equipment.recipe_evidence(int(link.craft_id))\n\t\tvar spends: bool=original.inputs.any(func(v: Dictionary)->bool:return v.ItemClassID==TICKET)\n\t\tvar gives: bool=original.outputs.any(func(v: Dictionary)->bool:return v.ItemClassID==TICKET)\n\t\tif not ck(spends!=gives,\"unambiguous ticket direction \"+str(link.recipe_id)):return\n\t\tif spends:found.append(link.recipe_id)\n\t\telse:supplies.append(link.recipe_id)\n\tif not ck(supplies==[\"patch523:262174\"],\"retain original ticket acquisition route \"+str(supplies)):return\n\tfound.sort()\n\texpected.sort()\n\tif not ck(found==expected,\"only exact admitted original recipes on this profile\"):return\n\tw._load_game(true)\n\tawait frames()\n\tif not ck(_stock(TICKET)==3,\"existing 1787 tickets\"):return\n\tfor i in 3:\n\t\tawait _one_craft(\"patch523:251322\")\n\t\tif not failures.is_empty():return\n\tck(_stock(TICKET)==0 and _stock(361142)==3,\"three physical boxes\")\n\tprint(\"PLAY_EXACT \",_stock(TICKET),\" \",_stock(361142),\" \",w.gold)\n\nfunc _real_button(scene: Node, method: String, bindings: Array) -> Control:\n\tfor node: Node in scene.find_children(\"*\",\"Node2D\",true,false):\n\t\tif not node.has_meta(\"source_button\"):continue\n\t\tvar button: Node=node.get_meta(\"source_button\")\n\t\tvar action: Callable=button._activation\n\t\tif action.is_valid() and action.get_method()==method and action.get_bound_arguments()==bindings and button._input_available() and button._input_area.is_visible_in_tree():return area(node)\n\treturn null\n\nfunc _one_craft(id: String) -> void:\n\tvar recipe: Dictionary=w.crafting.recipes[id]\n\tvar output: int=int(recipe.result.source_id)\n\tvar original: Dictionary=w.patch523_equipment.recipe_evidence(int(recipe.source_craft_id))\n\tif not ck(original.inputs.size()==1 and original.outputs.size()==1 and original.views.size()==1,\"one authored contract\"):return\n\tvar input: Dictionary=original.inputs[0]\n\tvar product: Dictionary=original.outputs[0]\n\tif not ck(input.ItemClassID==TICKET and input.Amount==1 and product.ItemClassID==output and product.Amount==1 and product.Probability==1000000 and original.views[0].ServerLimitSetID==732,\"KR1 ticket and payout\"):return\n\tif not ck(output=={251312:361052,251322:361142}[int(recipe.source_craft_id)],\"unchanged recipe/output correspondence\"):return\n\tvar stock:=_stock(TICKET)\n\tvar outcome:=_stock(output)\n\tvar cost: int=preload(\"res://scripts/crafting/patch523_rules.gd\").recipe_cost(recipe,1)\n\tvar before_gold: int=w.gold\n\tvar path: String=w.save_path()\n\tvar held: String=\"\"\n\tfor uid: String in w.item_instances:\n\t\tif int(w.item_instances[uid].get(\"record\",{}).get(\"source_item_class_id\",0))==TICKET:\n\t\t\theld=w.item_instances[uid].name+\"@@@\"+uid\n\t\t\tbreak\n\tif not ck(not held.is_empty(),\"ticket receipt, not its supply box\"):return\n\tw._set_item_locked(held,true)\n\tck(not w._craft_quote(id,1).get(\"ok\",false),\"a locked ticket cannot pay\")\n\tw._set_item_locked(held,false)\n\tw.deferred_save.cancel()\n\tw._update_hud()\n\th.refresh_inventory(w.inventory)\n\tawait frames()\n\tif not h.original_inventory_is_open():\n\t\tif not await tap(area(controller._menu_scene.source_nodes.get(TOP_MENU.INVENTORY)),\"HUD inventory\"):return\n\t\tawait frames()\n\tif not ck(h.original_inventory_is_open(),\"inventory opened\"):return\n\tview=controller._inventory_view\n\th.original_inventory_scroll_by(4096.0)\n\tfor attempt: int in 6:\n\t\tvar slot: Control=view._hits.get(held,{}).get(\"control\")\n\t\tif is_instance_valid(slot) and view._inside_scroll_view(slot.get_global_transform_with_canvas()*(slot.size*0.5)):break\n\t\th.original_inventory_scroll_by(-164.0)\n\t\tawait frames()\n\th.pointer_transfer.reset_tap_history()\n\tbag.disarm_item_action()\n\tif not await select_reference(held) or not await tap(view._detail_area,\"ticket details\"):return\n\tif not ck(controller.item_tooltip_is_open(),\"ticket tooltip\"):return\n\tif not await tap(popup_button(controller.item_tooltip(),\"BasicInfo/Button\"),\"native crafting entry\"):return\n\tawait frames()\n\tif not ck(controller.acquisition_is_open(),\"recipe list from this ingredient\"):return\n\tvar popup: RefCounted=controller._acquisition_popup\n\tif not await tap(_real_button(popup._scene,\"_open_craft\",[id]),\"matching result in the native recipe list\"):return\n\tawait frames()\n\tif not ck(controller.production_window_is_open(),\"craft UI\"):return\n\tproduction=controller.production_window()\n\tif not ck(production.selected()==id and production.last_result.get(\"quote_ok\",false),\"original recipe and payable stock: \"+str(production.last_result.get(\"quote_reason\",\"\"))):return\n\tvar checkpoint:=hash_file()\n\tif not await _craft_confirm(false,true):return\n\tck(_stock(TICKET)==stock and _stock(output)==outcome and w.gold==before_gold and hash_file()==checkpoint,\"cancel preserves inventory and save\")\n\tif not await _craft_confirm(true):return\n\tck(_stock(TICKET)==stock and _stock(output)==outcome and w.gold==before_gold and hash_file()==checkpoint,\"refused save preserves inventory\")\n\tif not await _craft_confirm(false):return\n\tck(_stock(TICKET)==stock-1 and _stock(output)==outcome+1 and w.gold==before_gold-cost and hash_file()!=checkpoint,\"one ticket for one selection box\")\n\tfor frame in 600:\n\t\tif not production.progress_active():break\n\t\tawait create_timer(0.02).timeout\n\tif not ck(controller.feature_window_is_open(\"craft_result\"),\"original result appears\"):return\n\tvar result: RefCounted=controller.feature_window(\"craft_result\")\n\tif not await tap(_real_button(result._scene,\"_close_requested\",[]),\"accept result\"):return\n\tif not await tap(_button(\"Nd_TopMenu/Btn_Close\"),\"return from production\"):return\n\tw._load_game(true)\n\tawait frames()\n\tck(w.save_path()==path and _stock(TICKET)==stock-1 and _stock(output)==outcome+1 and w.gold==before_gold-cost,\"reload uses the exact same stock\")\n\tprint(\"SHOP_LIST_BENCH \",JSON.stringify({\"scope\":\"craft.ticket_trade\",\"recipe\":id,\"output\":output,\"spent\":stock-_stock(TICKET),\"given\":_stock(output)-outcome,\"failures\":failures.size()}))\n\nfunc run() -> void:\n\t# Pack launch: the pinned tables archive the autoload selected, so this\n\t# suite and its subclasses run their exact() part (pack_part_ran is true).\n\tvar source: String=PACK.definitions(\"TWILIGHT_INVENTORY_CONTROLS_DEFINITIONS\")\n\troot.size=Vector2i(2048,919)\n\tif ck(not OS.get_environment(\"OWNED_SHA\").is_empty() and FileAccess.get_sha256(\"user://twilight_v20_save.json\")==OS.get_environment(\"OWNED_SHA\") and ProjectSettings.globalize_path(\"user://twilight_v20_save.json\").begins_with(OS.get_environment(\"OWNED_PROFILE\")+\"/\"),\"isolated Main user directory\"):\n\t\tw=load(\"res://Main.tscn\").instantiate()\n\t\troot.add_child(w);current_scene=w;w.set_process(false);w.save_timer=-100000\n\t\tck(QA.enter_game(w),\"actual Main enters\")\n\t\tawait frames()\n\t\tw.field_population.set_process(false);w.player.set_physics_process(false)\n\t\th=w.hud;bag=h.lineage_inventory_ui\n\t\tif source.is_empty():await fallback()\n\t\telse:await exact(source)\n\t\tif is_instance_valid(w):w.queue_free()\n\t\tawait frames()\n\tprint(result_marker(),\" \",JSON.stringify(PRESENCE.partial({\"checks\":checks,\"failures\":failures,\"original_checked\":not source.is_empty() or installed_exact}, pack_part_ran(source), pack_part(), pack_part_other())))\n\tquit(0 if failures.is_empty() else 1)\n\n"),('trial','select_box',"extends \"res://tests/bag_box_quantity_main_test.gd\"\n## Re-enter on the same isolated profile created by the two real recipes.\nfunc run() -> void:\n\troot.size=Vector2i(2048,919)\n\tworld=load(\"res://Main.tscn\").instantiate()\n\troot.add_child(world)\n\tcurrent_scene=world\n\tworld.set_process(false)\n\tworld.save_timer=-100000\n\tck(QA.enter_game(world),\"enter existing player\")\n\tfor frame in 120:\n\t\tif _controller()!=null and world.loading_readiness().get(\"ready\",false):break\n\t\tawait process_frame\n\tworld.field_population.set_process(false)\n\tworld.player.set_physics_process(false)\n\tworld._clear_monsters()\n\treload_inventory()\n\tawait process_frame\n\tck(_amount(361032)==0,\"tickets spent\")\n\tfor id: int in [361142]:\n\t\tawait verify_box(id)\n\tworld.queue_free()\n\tawait process_frame\n\tprint(\"BRIDGE_RESULT \",JSON.stringify({\"checks\":checks,\"failures\":failures.size()}))\n\tquit(0 if failures.is_empty() else 1)\n\nfunc verify_box(id: int) -> void:\n\tvar before: String=_save_hash()\n\tprint(\"BRIDGE_STOCK \",id,\" \",_amount(id),\" \",_proof(id).get(\"remaining\",0))\n\tif not ck(_amount(id)==3 and _proof(id).get(\"remaining\",0)==3,\"two physical crafted boxes after reload\"):return\n\tvar policy:=preload(\"res://scripts/shop/market_removal_policy523.gd\")\n\tvar held: Dictionary=STACK.proof(world,_proof(id).uid)\n\tvar rec: Dictionary=USE_RULE.action_record(world,held.record)\n\tvar spec: Dictionary=STACK.NATIVE_FIELDS.full(rec).get(\"source_use_spec\",{})\n\tvar pending: Dictionary=STACK.selection_pending(world,_proof(id).uid,held,rec,spec)\n\tprint(\"BRIDGE_PLAN \",id,\" \",spec.get(\"kind\",\"none\"),\" \",spec.get(\"activation_status\",\"none\"),\" \",pending.get(\"reason\",\"\"),\" \",spec.get(\"rewards\",[]).size(),\" \",pending.get(\"choices\",[]).size())\n\tfor rid: int in policy._direct_contents(id):\n\t\tvar cid:=int(STACK.PERIOD.canonical(rid))\n\t\tprint(\"BRIDGE_SOURCE \",id,\" \",rid,\" canonical=\",cid,\" blocked=\",STACK.RETIRED_ITEMS.item(rid),\"/\",STACK.RETIRED_ITEMS.item(cid),\" kept=\",policy.kept_now(rid),\" def=\",not world.source_item_definition(cid).is_empty())\n\tif not await open_bag_button():return\n\tfor confirm: bool in [false,true]:\n\t\tawait _bag_action(id)\n\t\tvar chooser: RefCounted=_model()\n\t\tprint(\"BRIDGE_TAP \",id,\" \",_notice().get(\"text\",\"\"),\" \",chooser!=null and chooser.is_open())\n\t\tif not ck(chooser!=null and chooser.is_open() and chooser._rows.size()==3,\"multiple choices\"):return\n\t\tvar row: Dictionary=chooser._rows[int(OS.get_environment(\"PICK\"))]\n\t\tvar reward:=int(row.item_class_id)\n\t\tvar stock:=_amount(reward)\n\t\tvar n:=int(row.get(\"amount\",1))*3\n\t\tprint(\"BRIDGE_CHOICES \",id,\" rows=\",chooser._rows.size(),\" first=\",reward,\" expected=\",n)\n\t\tif not _pick(int(row.entity_id)):return\n\t\tawait _press(\"Btn_OK\")\n\t\tfor i in 4:await process_frame\n\t\tvar popup: RefCounted=_controller().drop_confirm_popup()\n\t\tif not ck(not chooser.is_open() and popup!=null and popup.is_open() and popup.count()==1,\"quantity after single choice\"):return\n\t\tawait key(popup,\"Btn_No_3\")\n\t\tck(popup.count()==3 and _amount(id)==3 and _amount(reward)==stock,\"no early consumption\")\n\t\tawait key(popup,\"Btn_Select\" if confirm else \"Btn_Cancel\")\n\t\tawait process_frame\n\t\tif not confirm:\n\t\t\tck(before==_save_hash() and _amount(id)==3 and _amount(reward)==stock,\"cancel unchanged\")\n\t\t\tcontinue\n\t\tfor j: int in 10:await process_frame\n\t\tprint(\"BRIDGE_PAID \",id,\" \",_notice().get(\"text\",\"\"),\" \",_amount(id),\" \",_amount(reward)-stock)\n\t\tck(_amount(id)==0 and _amount(reward)==stock+n,\"one choice pays both boxes\")\n\t\treload_inventory()\n\t\tawait process_frame\n\t\tprint(\"BRIDGE_AFTER \",id,\" remaining=\",_amount(id),\" granted=\",_amount(reward)-stock)\n\t\tck(_amount(id)==0 and _amount(reward)==stock+n,\"chosen reward after another reload\")\n\t\tfor uid: String in world.item_instances:\n\t\t\tvar entry: Dictionary=world.item_instances[uid]\n\t\t\tif int(entry.get(\"record\",{}).get(\"source_item_class_id\",0))!=reward:continue\n\t\t\tvar writer:=FileAccess.open(\"user://selected-physical.json\",FileAccess.WRITE)\n\t\t\twriter.store_string(JSON.stringify([reward,entry.name]))\n\t\t\twriter.close()\n\t\t\tprint(\"PLAY_SELECTED \",reward,\" \",world.inventory.get(entry.name,0))\n\t\t\treturn\n\t\tck(false,\"exact physical receipt required\")\n"),('trial','open_reward',"extends \"res://tests/card_gacha_pack_flip_test.gd\"\n## Installed UI52, blank profile. Reuse the real pack, slot and reel helpers.\n## --retry-pack tests one more pack after the first grant. Add --native-retry\n## for three in a physical stack or --block-retry for a failed atomic writer.\n## --only=마법인형 (also 변신 / 성물 / 스킬) isolates each deck. --quick taps\n## Open All twice during the reel. --detail uses the item tooltip button.\nvar fusion_requests:=0\nvar releases:=0\nconst SUPPLY=preload(\"res://scripts/loot/patch523_item_inventory.gd\")\nvar physical: bool=\"--native-retry\" in OS.get_cmdline_user_args()\n\nfunc run() -> void:\n\tif OS.get_environment(\"XDG_DATA_HOME\").is_empty():\n\t\tquit(2)\n\t\treturn\n\troot.size=Vector2i(1280,720) if \"--standard\" in OS.get_cmdline_user_args() else Vector2i(2048,919)\n\tvar world: Node=load(\"res://Main.tscn\").instantiate()\n\troot.add_child(world)\n\tcurrent_scene=world\n\tworld.set_process(false)\n\tworld.save_timer=-100000\n\tcheck(QA.enter_game(world),\"Main entry\")\n\tworld.player.set_physics_process(false)\n\tworld.field_population.set_process(false)\n\tworld._clear_monsters()\n\tawait frames(20)\n\tworld.hud.card_fusion_requested.connect(func(_category,_grade,_count):fusion_requests+=1)\n\tworld._load_game(true)\n\tawait frames()\n\tvar chosen: Array=JSON.parse_string(FileAccess.get_file_as_string(\"user://selected-physical.json\"))\n\tvar rid:=int(chosen[0])\n\tvar key: String=chosen[1]\n\tvar cat: String=[\"변신\",\"마법인형\",\"성물\"][int(OS.get_environment(\"PICK\"))]\n\tvar checkpoint: String=\"user://selected-grants.sha\"\n\tif FileAccess.file_exists(checkpoint):\n\t\tcheck(world.inventory.get(key,0)==0 and not world.source_save_blocked,\"exhausted on new process\")\n\t\tcheck(JSON.stringify(grants(world,cat),\"\",true,true).sha256_text()==FileAccess.get_file_as_string(checkpoint),\"same registered draw on reboot\")\n\t\tprint(\"PLAY_REBOOT \",rid,\" \",cat,\" \",failures.size())\n\telse:\n\t\tif check(world.inventory.get(key,0)==3,\"three exact packs\"):\n\t\t\tawait exercise(world,key,cat)\n\t\t\tvar receipt:=FileAccess.open(checkpoint,FileAccess.WRITE)\n\t\t\treceipt.store_string(JSON.stringify(grants(world,cat),\"\",true,true).sha256_text())\n\t\t\treceipt.close()\n\tworld.queue_free()\n\tawait frames()\n\tprint(\"GACHA_SHORTCUT_RESULT \",JSON.stringify({\"checks\":checks,\"failures\":failures,\"releases\":releases,\"fusion_requests\":fusion_requests,\"categories\":evidence}))\n\tquit(0 if failures.is_empty() else 1)\n\nfunc issue(world: Node, item_id: int, amount: int) -> bool:\n\tvar grant: Dictionary=SUPPLY.stage(world,[{\"item_class_id\":item_id,\"amount\":amount,\"bless_raw\":1,\"enchant\":0}],{\"kind\":\"isolated_fixture\"})\n\tif not grant.get(\"ok\",false):return false\n\tworld.inventory=grant.overrides.inventory\n\tworld.item_instances=grant.overrides.item_instances\n\treturn true\n\n# The normal loader reconciles old cash keys to physical packs of the same\n# ItemClass. Check both keys after reload and do not count translated names.\nfunc stock(world: Node, key: String, item_id: int) -> int:\n\tvar native: String=CASH.shared_draw_pack(world,item_id).get(\"name\",\"\")\n\treturn int(world.inventory.get(key,0))+(int(world.inventory.get(native,0)) if native!=key else 0)\n\nfunc exercise(world: Node, key: String, category: String) -> void:\n\tvar hud: Node=world.hud\n\tvar controller: Node=hud.original_main_ui_controller\n\tif not physical and category!=WINDOW.SKILL_CATEGORY:world.inventory[key]=2\n\tvar id:=int(world._find_catalog_item_record(key).source_item_class_id)\n\tworld._update_hud()\n\thud.refresh_inventory(world.inventory)\n\tif not hud.original_inventory_is_open():\n\t\tvar menu: Node=controller._menu_scene.source_nodes[preload(\"res://scripts/ui/original_ui/source_main_menu_bindings.gd\").INVENTORY]\n\t\tvar owner: Control=menu.get_meta(\"source_button\")._input_area\n\t\tawait tap(owner.get_global_transform_with_canvas()*(owner.size*0.5))\n\t\tif not check(hud.original_inventory_is_open(),\"inventory top button\"):return\n\tawait frames(20)\n\tvar point:=await slot_point(hud,reference_of(world,key))\n\tif not check(point.is_finite(),\"bag slot \"+category):return\n\tvar diamond:=int(world.inventory.get(\"다이아\",0))\n\tvar old_results:=grants(world,category)\n\tvar before_setup := reveal_calls(\"card.ticket_reveal_setup\")\n\tvar before_skill := reveal_calls(\"card.skill_reveal_setup\")\n\tprint(\"BAG_START \",category,\" \",id,\" \",world.inventory.get(key,0))\n\tawait tap(point)\n\tif \"--detail\" in OS.get_cmdline_user_args():\n\t\tvar area: Control=controller._inventory_view._detail_area\n\t\tif not check(is_instance_valid(area),\"real detail area\"):return\n\t\tawait tap(area.get_global_transform_with_canvas()*(area.size*0.5))\n\t\tvar tip: RefCounted=controller.item_tooltip()\n\t\tif not check(tip!=null and tip.is_open(),\"actual tooltip\"):return\n\t\tvar found: Dictionary=preload(\"res://scripts/ui/original_ui/source_main_named_tree.gd\").locate(tip._scene,tip._out,\"Repair_On/Button\")\n\t\tif not check(found.ok,\"use input\"):return\n\t\tvar control: Control=found.player.source_nodes[found.offset].get_meta(\"source_button\")._input_area\n\t\tvar use:=control.get_global_transform_with_canvas()*(control.size*.5)\n\t\tif not check(use.is_finite(),\"사용\"):return\n\t\tawait tap(use)\n\telse:await tap(point)\n\tawait frames(20)\n\tvar window: RefCounted=controller.feature_window(\"card_gacha_result\")\n\tif not check(window!=null and window.is_open() and window.category==category,\"real bag result \"+category+\" \"+str(hud.original_main_ui_status.get(\"card_gacha_result_window\",{}))):return\n\tif physical and category==WINDOW.SKILL_CATEGORY:check(reveal_calls(\"card.skill_reveal_setup\")==before_skill+1,\"one common skill presentation\")\n\tif physical:check(reveal_calls(\"card.ticket_reveal_setup\")==before_setup+1,\"ticket samples include the skill deck once\")\n\tprint(\"BAG_DEBIT \",category,\" \",world.inventory.get(key,0))\n\tcheck(world.inventory.get(key,0)==(2 if physical else 1),\"exactly one pack debited\")\n\tif physical:check(hud.lineage_inventory_ui.inventory==world.inventory,\"first draw published the committed inventory\")\n\tvar guard: Node=hud.card_reveal_stage\n\tvar before:=releases\n\tguard.tree_exited.connect(func():releases+=1)\n\tcheck(not window_point(window,WINDOW.FUSION_BUTTON).is_finite(),\"no jump before opening\")\n\tif \"--retry-pack\" in OS.get_cmdline_user_args():\n\t\tcheck(not window_point(window,WINDOW.RETRY_BUTTON).is_finite() and not window._retry(guard.get_instance_id()).get(\"ok\",false),\"sealed draw cannot retry\")\n\tvar open_point:=window_point(window,\"Nd_ButtonSet/Btn_Open\")\n\tif not check(open_point.is_finite(),\"open all\"):return\n\tawait tap(open_point)\n\tif \"--quick\" in OS.get_cmdline_user_args() and not window._pending_faces.is_empty():\n\t\tprint(\"PRE_CLOSE \",window._pending_faces.size(),\" \",window.page_open())\n\t\tawait tap(open_point)\n\t\tprint(\"POST_CLOSE \",window.is_open())\n\t\tif not check(window.is_open(),\"keep draw during pending faces\"):return\n\tif not check(await settled(window),\"settled faces\"):return\n\tawait frames(6)\n\tif \"--retry-pack\" in OS.get_cmdline_user_args():\n\t\tvar again:=window_point(window,WINDOW.RETRY_BUTTON)\n\t\tif not check(again.is_finite() and root.get_visible_rect().has_point(again),\"original reuse button \"+category+\" \"+str(window._retry_key)):return\n\t\tif physical:\n\t\t\tvar label:=node_of(window,WINDOW.RETRY_BUTTON+\"/Normal/Label\")\n\t\t\tcheck(label!=null and label.is_visible_in_tree() and str(label.get_meta(\"source_text\").original_options.text)==\"다음 팩\",\"distinct physical retry label\")\n\t\t\tvar first: String=window._retry_key\n\t\t\tprint(\"BAG_AGAIN \",category,\" \",again)\n\t\t\tvar old: Callable=node_of(window,WINDOW.RETRY_BUTTON).get_meta(\"source_button\")._activation\n\t\t\tcheck(first.begins_with(key+\"@@@\") and window._retry_item_id==id,\"physical pack UID and class\")\n\t\t\tvar prior:=FileAccess.get_sha256(world.save_path())\n\t\t\tvar initial:=grants(world,category)\n\t\t\tcheck(initial!=old_results,\"first draw registered\")\n\t\t\tawait tap(again)\n\t\t\tawait tap(again)\n\t\t\tcheck(hud.lineage_inventory_ui.inventory==world.inventory,\"retry published one remaining pack\")\n\t\t\tcheck(reveal_calls(\"card.ticket_reveal_setup\")==before_setup+2,\"only the successful retry records a new presentation\")\n\t\t\tcheck(not old.call().get(\"ok\",false) and world.inventory.get(key,0)==1 and FileAccess.get_sha256(world.save_path())!=prior and releases==before+1,\"rapid second touch does not debit third pack\")\n\t\t\tcheck(initial!=grants(world,category),\"next draw registered\")\n\t\t\tprint(\"BAG_SECOND \",category,\" \",world.inventory.get(key,0))\n\t\t\tguard=hud.card_reveal_stage\n\t\t\tbefore=releases\n\t\t\tguard.tree_exited.connect(func():releases+=1)\n\t\t\tif not window.page_open():await tap(window_point(window,\"Nd_ButtonSet/Btn_Open\"))\n\t\t\tif not check(await settled(window) and window._retry_key==first and window._retry_item_id==id,\"same stack reaches third use\"):return\n\t\t\tawait frames(6)\n\t\t\tagain=window_point(window,WINDOW.RETRY_BUTTON)\n\t\tvar count:=node_of(window,WINDOW.RETRY_BUTTON+\"/Normal/Label_Num\")\n\t\tcheck(count!=null and count.is_visible_in_tree() and str(count.get_meta(\"source_text\").original_options.text).ends_with(\"1개\"),\"one remaining\")\n\t\tvar retry: Callable=node_of(window,WINDOW.RETRY_BUTTON).get_meta(\"source_button\")._activation\n\t\tvar first_save:=FileAccess.get_sha256(world.save_path())\n\t\tvar records:=grants(world,category)\n\t\tvar slot: String=window._retry_key\n\t\tif category==WINDOW.SKILL_CATEGORY:\n\t\t\tcheck(slot.begins_with(key+\"@@@\") and not window_point(window,WINDOW.FUSION_BUTTON).is_finite(),\"physical stack and no regular fusion\")\n\t\t\t# Simulate a stale result for the namesake, non-droppable pack.\n\t\t\tcheck(CASH.label(354052)==CASH.label(id) and id==176972,\"same title, distinct original IDs\")\n\t\t\twindow._retry_item_id=354052\n\t\t\tawait tap(again)\n\t\t\twindow._retry_item_id=id\n\t\t\tcheck(hud.card_reveal_stage==guard and first_save==FileAccess.get_sha256(world.save_path()) and world.inventory.get(key,0)==1,\"wrong captured item ID refused\")\n\t\t\tvar uid:=slot.get_slice(\"@@@\",1)\n\t\t\tvar entry: Dictionary=world.item_instances[uid]\n\t\t\tworld.item_instances.erase(uid)\n\t\t\tawait tap(again)\n\t\t\tworld.item_instances[uid]=entry\n\t\t\tcheck(hud.card_reveal_stage==guard and first_save==FileAccess.get_sha256(world.save_path()) and world.inventory.get(key,0)==1,\"missing UID cannot use the aggregate balance\")\n\t\tworld.ui_preferences.item_locks[slot]=true\n\t\tawait tap(again)\n\t\tcheck(window.is_open() and world.inventory.get(key,0)==1 and records==grants(world,category) and first_save==FileAccess.get_sha256(world.save_path()),\"changed lock prevents debit\")\n\t\tworld.ui_preferences.item_locks.erase(slot)\n\t\tif \"--block-retry\" in OS.get_cmdline_user_args():\n\t\t\thud._clear_message()\n\t\t\tvar temp: String=world.save_path()+\".tmp\"\n\t\t\tvar shop: Dictionary=world.source_shop.export_state()\n\t\t\tvar shown: Array=window.results.duplicate(true)\n\t\t\tif not check(DirAccess.make_dir_absolute(temp)==OK,\"block isolated writer\"):return\n\t\t\tawait tap(again)\n\t\t\tDirAccess.remove_absolute(temp)\n\t\t\tcheck(window.is_open() and hud.card_reveal_stage==guard and window.page_open() and shown==window.results and releases==before,\"failed write keeps first reveal\")\n\t\t\tcheck(world.inventory.get(key,0)==1 and records==grants(world,category) and first_save==FileAccess.get_sha256(world.save_path()) and shop==world.source_shop.export_state(),\"failed write preserves grants, stream and balance\")\n\t\t\tcheck(not hud.message_label.text.is_empty(),\"refusal is visible\")\n\t\t\tif category==WINDOW.SKILL_CATEGORY:\n\t\t\t\tcheck(world.source_shop.save_blocked,\"ambiguous ticket write still requires reload\")\n\t\t\t\tawait tap(again)\n\t\t\t\tcheck(world.inventory.get(key,0)==1 and world.source_shop.export_state()==shop and hud.card_reveal_stage==guard,\"ticket safety lock retained\")\n\t\t\tawait tap(window_point(window,\"Nd_TopMenu/Btn_Close\"))\n\t\t\tawait frames(4)\n\t\t\tcheck(releases==before+1 and not hud.is_card_reveal_busy() and not retry.call().get(\"ok\",false),\"dismiss after failure releases once\")\n\t\t\tworld._load_game(true)\n\t\t\tcheck(not world.source_save_blocked and not world.source_shop.save_blocked and stock(world,key,id)==1 and records==grants(world,category),\"reload keeps first grant and unused second pack \"+category+\" stock \"+str(stock(world,key,id)))\n\t\t\tevidence[category]=window.results.size()\n\t\t\treturn\n\t\tawait tap(again)\n\t\tawait frames(12)\n\t\tif not check(window.is_open() and window.category==category and world.inventory.get(key,0)==0 and releases==before+1 and not window.page_open(),\"one additional pack and fresh guard\"):return\n\t\tvar saved:=FileAccess.get_sha256(world.save_path())\n\t\tcheck(not saved.is_empty() and first_save!=saved and records!=grants(world,category),\"second draw saved before reveal\")\n\t\tif physical:check(hud.lineage_inventory_ui.inventory==world.inventory,\"last draw published the exhausted stack\")\n\t\tcheck(not retry.call().get(\"ok\",false) and saved==FileAccess.get_sha256(world.save_path()),\"stale callback cannot debit twice\")\n\t\tawait tap(window_point(window,\"Nd_ButtonSet/Btn_Open\"))\n\t\tif not check(await settled(window),\"retry face reveal\"):return\n\t\tvar disabled:=node_of(window,WINDOW.RETRY_BUTTON+\"/Disabled/Label_Num\")\n\t\tcheck(disabled!=null and disabled.is_visible_in_tree() and str(disabled.get_meta(\"source_text\").original_options.text).ends_with(\"0개\"),\"zero remaining\")\n\t\tvar empty:=window_point(window,WINDOW.RETRY_BUTTON)\n\t\tif empty.is_finite():await tap(empty)\n\t\tcheck(saved==FileAccess.get_sha256(world.save_path()) and world.inventory.get(key,0)==0 and window.is_open(),\"exhausted cannot debit or close\")\n\t\tawait tap(window_point(window,\"Nd_TopMenu/Btn_Close\"))\n\t\tawait frames(4)\n\t\tcheck(not window.is_open() and not hud.is_card_reveal_busy(),\"close releases the second guard\")\n\t\tvar after:=grants(world,category)\n\t\tprint(\"BAG_LAST \",category,\" \",world.inventory.get(key,0),\" diamonds \",int(world.inventory.get(\"다이아\",0))-diamond)\n\t\tcheck(after!=old_results and int(world.inventory.get(\"다이아\",0))==diamond,\"new grants without diamond cost\")\n\t\tworld._load_game(true)\n\t\tcheck(not world.source_save_blocked and stock(world,key,id)==0 and grants(world,category)==after,\"reload preserves both grants and debits\")\n\t\tevidence[category]=window.results.size()\n\t\treturn\n\tvar dest:=window_point(window,WINDOW.FUSION_BUTTON)\n\tif not check(dest.is_finite() and root.get_visible_rect().has_point(dest),\"on-screen fusion button \"+category):return\n\tvar icon:=node_of(window,WINDOW.FUSION_BUTTON+\"/Icon\")\n\tvar label:=node_of(window,WINDOW.FUSION_BUTTON+\"/Label\")\n\tcheck(is_instance_valid(icon) and icon.is_visible_in_tree() and is_instance_valid(label) and label.is_visible_in_tree(),\"original icon and label\")\n\tvar old_action: Callable=node_of(window,WINDOW.FUSION_BUTTON).get_meta(\"source_button\")._activation\n\tvar inventory: Dictionary=world.inventory.duplicate(true)\n\tvar balance: int=world.gold\n\tvar cards: Dictionary=hud.card_collection_state.duplicate(true)\n\tvar digest:=FileAccess.get_sha256(world.save_path())\n\tawait tap(dest)\n\tvar fusion: RefCounted=controller.feature_window(\"card_fusion\")\n\tif not check(fusion!=null and fusion.is_open() and fusion.category==category and hud.active_section==\"card_fusion\",\"correct native fusion screen \"+category):return\n\tvar mounted: int=fusion._scene.get_instance_id()\n\tcheck(not old_action.call().get(\"ok\",false),\"stale duplicate action rejected\")\n\tawait frames(12)\n\tcheck(not window.is_open() and not hud.is_card_reveal_busy() and releases==before+1,\"one guard released\")\n\tcheck(fusion._scene.get_instance_id()==mounted and fusion._registered.is_empty() and fusion_requests==0,\"no second navigation or fusion\")\n\tcheck(inventory==world.inventory and balance==world.gold and cards==hud.card_collection_state and digest!=\"\" and digest==FileAccess.get_sha256(world.save_path()),\"no re-draw, debit, reward or save\")\n\tevidence[category]=window.results.size()\n\nfunc grants(world: Node, category: String) -> Dictionary:\n\tif category==WINDOW.SKILL_CATEGORY:return world.skill_cards523.state.get(\"owned\",{}).duplicate(true)\n\treturn world.card_draw_fusion.export_state().duplicate(true)\n\nfunc settled(window: RefCounted) -> bool:\n\tif window.category!=WINDOW.SKILL_CATEGORY:\n\t\treturn await wait_for_faces(window,window.last_result.filled.set,window.last_result.filled.shown)\n\tvar timeout:=create_timer(10.0)\n\twhile window.is_open() and timeout.time_left>0.0:\n\t\tif window.page_open() and window._pending_faces.is_empty():\n\t\t\tfor pair: Array in window.page_cells():\n\t\t\t\tvar cell: String=\"%s/Card_%02d\"%[window.last_result.filled.set,pair[1]]\n\t\t\t\tvar player: Node2D=GRADE_FX.project(window,window._scene,window._out,cell)\n\t\t\t\tvar face: Node2D=player.find_child(\"SkillCardResultFace\",true,false) if player!=null else null\n\t\t\t\tif face==null or not face.is_visible_in_tree():return false\n\t\t\treturn true\n\t\tawait process_frame\n\treturn false\n\n## --retry-pack --native-retry --quick --detail --ticket-choices\n## Use actual inventory receipts, including the two canonical period aliases.\nfunc ticket_choices(world: Node) -> void:\n\tif not check(physical and \"--retry-pack\" in OS.get_cmdline_user_args(),\"requires physical retry mode\"): return\n\tfor pair: Array in [[361152,\"변신\"],[361162,\"마법인형\"],[361172,\"성물\"],[181043,\"변신\"],[181063,\"마법인형\"]]:\n\t\tvar id: int=pair[0]\n\t\tvar previous: Dictionary=world.item_instances.duplicate()\n\t\tif not check(issue(world,id,3),\"grant top-grade pack \"+str(id)): continue\n\t\tvar added: Array=[]\n\t\tfor uid: String in world.item_instances:\n\t\t\tif not previous.has(uid): added.append(uid)\n\t\tif not check(added.size()==1,\"one physical receipt \"+str(id)): continue\n\t\tvar key: String=world.item_instances[added[0]].name\n\t\tawait exercise(world,key,pair[1])\n\t\tcheck(world.inventory.get(key,0)==0,\"exhausted on reload \"+str(id))\n\t\tworld.hud._close_workspace()\n\t\tawait frames()\n")]:
    cases[case]=txt
dest=work/'harness'
dest.mkdir()
bridge=dest/'driver.gd'
bridge.write_text("""extends SceneTree
var active_suite:Variant
func _initialize()->void:
    start.call_deferred()
func start()->void:
    var check_update:=OS.get_environment("REQUIRE_UPDATE")
    if not check_update.is_empty() and root.get_node("Updater").active.get("sha256")!=check_update:
        printerr("WRONG_ACTIVATION")
        quit(1)
        return
    var suite:Script=load(OS.get_environment("CASE_SCRIPT"))
    if suite==null or not suite.can_instantiate():
        printerr("NO_HARNESS")
        quit(1)
        return
    active_suite=suite.new()
    active_suite._initialize()
""")
base_class="""extends RefCounted
var loop_main: SceneTree=Engine.get_main_loop() as SceneTree
var root: Window=loop_main.root
var process_frame:Signal=loop_main.process_frame
var current_scene:Node:
\tget:return loop_main.current_scene
\tset(v):loop_main.current_scene=v
func create_timer(t: float)->SceneTreeTimer:return loop_main.create_timer(t)
func quit(code: int=0)->void:loop_main.quit(code)
"""
for f in ["tests/original_production_lookup_main_test.gd","tests/bag_box_quantity_main_test.gd","tests/card_gacha_pack_flip_test.gd","tests/source_inventory_controls_main_test.gd","tests/box_open_name_main_test.gd","tests/qa_class_selection.gd","tests/pack_presence.gd","tests/pack_profile.gd","tests/native_complex_card_boxes_main_test.gd","tests/native_exact_card_choice_main_test.gd","tests/helpers/card_gain.gd"]:
    cases[f[6:-3]]=(root/f).read_text()
cases['stone']=(root/'tests/domination_dismantle_main_test.gd').read_text()
for case,txt in cases.items():
    p=dest/(case+'.gd')
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(txt.replace('res://tests/',str(dest)+'/').replace('extends SceneTree',base_class))
def play(case,profile,who,expect,extra=None):
    extra=extra or []
    env=dict(profile_env(profile),REQUIRE_UPDATE=who,CASE_SCRIPT=str(dest/(case+'.gd')))
    if case=='stone':env['TWILIGHT_DISPOSABLE_DOMINATION_TEST']='1'
    cmd=[engine,'--headless','--fixed-fps','60','--main-pack',old,'--script',bridge,'--','--source523-pack='+str(install),'--pack='+str(install/(newroot if who else 'ui'))]+extra
    pr=subprocess.run(cmd,cwd=profile,env=env,capture_output=True,timeout=540,text=True)
    lines=(pr.stdout+'\n'+pr.stderr).splitlines()
    bad=[x[:180] for x in lines if x.startswith(('SCRIPT ERROR:','ERROR:','NO_HARNESS','WRONG_ACTIVATION')) or 'Parse Error:' in x or '_FAIL ' in x]
    marks=[x[:320] for x in lines if x.startswith((expect,"PLAY_","BRIDGE_","SHOP_LIST_BENCH ")) and 'skip_reason' not in x]
    note('play',case,pr.returncode,marks[:7],bad[:7])
    assert pr.returncode==0 and not bad and any(x.startswith(expect) for x in marks)
isolated=work/'old-save'
old_env=profile_env(isolated)
ticket_save=None
try:
    play('first',isolated,'','WORLD_TREE_CRAFT_RESULT',['--require-ticket-ui'])
    saved_list=list((isolated/'data').rglob('twilight_v20_save.json'))
    assert len(saved_list)==1 and saved_list[0].resolve().is_relative_to(isolated)
    ticket_save=saved_list[0]
    ticket_before=ota.sha256(ticket_save)
    note('ticket stock ready',ticket_save.name)
except (AssertionError,subprocess.TimeoutExpired) as e:
    note('cannot start interactive harness',type(e).__name__)
    ticket_save=None
save,before,prior,oldmodels=measure(profile,install,'official',True,False)
assert len(oldmodels)==9
src=new_src
pin1=parts[0]
def stage_profile(folder):
    ev=profile_env(folder)
    staged=ota.run_startup_tool(engine,old,'stage_startup_ota',[local_feed,candidate],folder,ev,350)
    assert 'STARTUP_OTA_STAGED '+digest+'\n' in staged
paths=[str(out/x['file']) for x in report['parts']]
assert not (install/newroot).exists()
assert all(not (install/'startup_bakes'/x).exists() for x in approved)
old_index_before=ota.sha256(install/'source523_addons.json')
old_base_before=ota.sha256(install/'source523_pack.json')
old_seed_before={p.name:ota.sha256(p) for p in (install/'startup_bakes'/prior_index).iterdir() if p.is_file()}
install_addon=work/'choose_v2.gd'
install_addon.write_text("""extends SceneTree
func _initialize()->void:replay.call_deferred()
func replay()->void:
    var pack: Node=root.get_node("Source523Pack")
    var interrupted:bool=OS.get_environment("STOP_EARLY")=="1"
    if root.get_node("Updater").active.get("sha256")!=OS.get_environment("EXPECTED_OTA") or not pack.configured or pack.startup_source_key!=OS.get_environment("OLD_SOURCE"):
        printerr("V2_BAD_SELECTION")
        quit(1)
        return
    pack.root=pack._base
    if not pack.open_addon_installer():
        quit(2)
        return
    var start:=Time.get_ticks_msec()
    var paths: Array=JSON.parse_string(OS.get_environment("V2_FILES"))
    pack._picker.files_selected.emit(PackedStringArray(paths))
    while pack._choose.disabled:
        await process_frame
        if interrupted and pack._mounted and not pack._addon.is_empty() and pack._cursor>0 and pack._cursor<pack._index.members.size():
            print("V2_INTERRUPTED ",pack._cursor,"/",pack._index.members.size())
            quit(0)
            return
    print("V2_EXIT ",pack._status.text.left(115)," ",Time.get_ticks_msec()-start)
    if interrupted or pack._later.visible:
        quit(3)
        return
    quit(0)
""")
stage_profile(profile)
assert ota.sha256(save)==before
if ticket_save:stage_profile(isolated)
for interrupt in (True,False):
    ev=dict(env1,EXPECTED_OTA=digest,V2_FILES=json.dumps(paths),STOP_EARLY=str(int(interrupt)),OLD_SOURCE=old_src)
    try:raw,wall=prep.run_game(engine,old,install_addon,install,profile,ev,1200)
    except Exception:
        note('v2 error',[line[:180] for line in (profile/'choose_v2.log').read_text().splitlines() if line.startswith(('V2_','SCRIPT ERROR:','ERROR:'))][:6])
        raise
    note('picker',interrupt,[line[:180] for line in raw.splitlines() if line.startswith('V2_')],wall)
    assert ota.sha256(save)==before and ota.sha256(install/'source523_pack.json')==old_base_before
    assert {p.name:ota.sha256(p) for p in (install/'startup_bakes'/prior_index).iterdir() if p.is_file()}==old_seed_before
    assert ota.sha256(install/'ui'/'original_ui.json')==previous_ui['manifest_sha256']
    active=json.loads((install/'source523_addons.json').read_bytes())
    if interrupt:
        assert ota.sha256(install/'source523_addons.json')==old_index_before
        assert publish.startup_source_key(desc,active)==old_src and 'V2_INTERRUPTED' in raw
    else:
        assert publish.startup_source_key(desc,active)==src and active['ui']==addons['ui']
        assert approved<=set(active['startup']) and ota.sha256(install/newroot/'original_ui.json')==ui_hash
        assert publish.section_of(desc,active,'world_map')==publish.section_of(desc,prev_addons,'world_map')
        for i,subset in indexmap.items():
            assert reuse.installed_index(install,i)==subset
        note('complete',len(files),'save and original indexes retained')
a,b,c,newmodels=measure(profile,install,'upgrade',False,True)
x,y,z,repeat=measure(profile,install,'restart',False,True)
assert a==x==save and c==z and repeat==newmodels and len(newmodels)==9
assert newmodels=={k:(fresh[k]['key'],fresh[k]['sha256']) for k in REQUIRED}
note('verified combined 9/9',before==b,sorted(k for k in prior if c[k]!=prior[k]))
stone_path=work/'dismantle'
stage_profile(stone_path)
play('stone',stone_path,digest,'DOMINATION_DISMANTLE_RESULT',['--from-map'])
assert ticket_save is not None and ota.sha256(ticket_save)==ticket_before
os.environ.update(OWNED_SHA=ticket_before,OWNED_PROFILE=str(isolated/'data'))
play('produce',isolated,digest,'WORLD_TREE_CRAFT_RESULT',['--require-ticket-ui'])
for i in range(3):
    branch=work/('path'+str(i))
    os.environ['PICK']=str(i)
    shutil.copytree(isolated,branch)
    play('select_box',branch,digest,'BRIDGE_RESULT')
    for repeat_index in range(2):
        play('open_reward',branch,digest,'GACHA_SHORTCUT_RESULT',['--native-retry','--retry-pack','--quick','--detail'])
note('passed 1787 to private packs and reboot for all 3 paths')
