import subprocess, os, sys, json, hashlib, traceback, shutil
from pathlib import Path
from replay_523 import stage, engine, stages, work, temp, pack, pinned, launch, cli
pinned['base']='778d0369ef36cea22129429c117dacc3117c1a4d'
pinned['ticket']='a5006d1e50730011a0143b1f669c74cfad3d78dc'
pinned['body']='a7d67fe16a6359ecf9ec496020e91649c5650254'
sys.path[:0] = [str(Path('tools/boot').resolve()),str(Path('tools/android').resolve())]
import startup_ota, prepare_private_startup as prep, published_startup as pub, replay_published_startup as replay
plain=work/'published.pck'
apk=temp/'1783.apk'
subprocess.run(['unzip','-q',apk,'assets/*','-d',work],check=True)
subprocess.run([engine,'--headless','--path','.', '--script','tools/android/pack_shell.gd','--',work/'assets',plain],check=True)
ticket=replay.ticket_from(Path.cwd())
pins=ticket['pin']
assert pins['release_tag']=='startup-523.1779'
raw=pub.read_apk_receipt(apk,'04ec5d96947dc9bd65992658e034bceb9f12951aee915add9f6c5931592c2606',startup_ota.read_pack(plain))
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
assert hashlib.sha256((out/'twilight523-startup-01.zip').read_bytes()).hexdigest()=='87904f8ab193e4dc18254f09894644d41f866fb0f67eae55da329e211105430d'
normal=work/'installed'
prep.stage_selection(pack,normal)
env=os.environ.copy()
env0=dict(env,XDG_DATA_HOME=str(work/'prepare'),TWILIGHT_ENTRY_RESULT=str(work/'report.json'),TWILIGHT_PREPARED_ARCHIVES=json.dumps([str(f) for f in out.glob("twilight523-startup-*.zip")]),TWILIGHT_PREPARED_SOURCE_KEY=pins['source'])
prep.run_game(engine,candidate,root/'tools/boot/verify_private_startup_install.gd',normal,work,env0,600)
assert len(json.loads((work/'report.json').read_bytes())['models'])==445
print("PAIR_JOB preserved selection",prep.installed_selection(pack)==prep.installed_selection(normal),flush=True)
assert prep.installed_selection(pack)==prep.installed_selection(normal)
profile=work/'route'
opts=work/'route.json'
opts.write_text(json.dumps(prep.make_options(normal)))
ok=True
for condition in ['first','next']:
    result=work/(condition+'-main.json')
    game=dict(env,XDG_DATA_HOME=str(profile/'data'),XDG_CACHE_HOME=str(profile/'cache'),XDG_CONFIG_HOME=str(profile/'cfg'),TWILIGHT_ENTRY_OPTIONS=str(opts),TWILIGHT_ENTRY_RESULT=str(result), TWILIGHT_FULLSTARTUP_CONDITION=condition,TWILIGHT_BAKE_DISK_REQUIRED='1',TWILIGHT_FULLSTARTUP_MOVEMENT_PROBE='1',TWILIGHT_FULLSTARTUP_BAG_PROBE='1',TWILIGHT_EXPECT_STARTUP_SOURCE=pins['source'])
    messages,wall=prep.run_game(engine,candidate,root/'tools/boot/benchmark_full_startup.gd',normal,work,game,1200)
    data=json.loads(result.read_bytes())
    assert data['ok'] and data['startup_source_key']==pins['source'] and data['bag_probe']['original_inventory_route']
    hits={}
    commits=[]
    logs=list(profile.rglob('boot_progress.log'))
    assert len(logs)==1
    for line in logs[0].read_text().splitlines():
        r=dict(pair.split('=',1) for pair in line.split() if '=' in pair)
        k=r.get('stage')
        if k not in REQUIRED:continue
        if r.get('ev')=='cache':hits.setdefault(k,('seed' if r.get('seed')=='true' else 'device') if r.get('result')=='hit' else r.get('reason'))
        if r.get('ev')=='io' and r.get('op') in ('write','commit') and r.get('reason')=='ok':commits.append(k)
    move=data['phases_us']['first_movement_engine_us']/1000
    print('PAIR_JOB live route',condition,move,wall,hits,commits,flush=True)
    ok=ok and move>0 and len(hits)==9 and set(hits.values())=={'seed'} and not commits
assert ok
